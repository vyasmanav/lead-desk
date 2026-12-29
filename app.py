"""Local operator console and webhook. Bind to loopback for synthetic demo use."""

import html
import json
import os
import uuid
import time
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit
from desk import db, MODE
from recovery import receive

DB = os.getenv("LEAD_DB", "leads.sqlite")


def esc(value):
    return html.escape("" if value is None else str(value))


def accept_handover(c, lead_id, outcome):
    if outcome not in ("Hot", "Warm", "Cold"):
        raise ValueError("Invalid label")
    with c:
        updated = c.execute(
            "UPDATE leads SET owner='sales reviewer',updated=? WHERE id=? AND status='review' AND owner='sales'",
            (time.time(), lead_id),
        )
        if not updated.rowcount:
            return False
        c.execute("INSERT INTO reviews VALUES(?,?,?)", (lead_id, outcome, time.time()))
        c.execute(
            "INSERT INTO history(lead,event,detail,at) VALUES(?,?,?,?)",
            (
                lead_id,
                "human-review",
                json.dumps({"accepted": True, "outcome": outcome}),
                time.time(),
            ),
        )
        return True


def dashboard(c, lead_id=None):
    rows = list(c.execute("SELECT * FROM leads ORDER BY updated DESC"))
    tiles = "".join(
        f"<div><span>{label}</span><b>{value}</b></div>"
        for label, value in [
            ("Enquiries", len(rows)),
            ("Hot leads", sum(r["score"] == "Hot" for r in rows)),
            ("Human review", sum(r["status"] == "review" for r in rows)),
            ("Booked", sum(r["status"] == "booked" for r in rows)),
        ]
    )
    table = "".join(
        f'<tr><td><a href="/?lead={r["id"]}">#{r["id"]}</a></td><td>{esc(r["source"])}</td><td>{esc(r["score"])}</td><td>{esc(r["status"])}</td><td>{esc(r["owner"])}</td></tr>'
        for r in rows
    )
    detail = ""
    if lead_id:
        lead = c.execute("SELECT * FROM leads WHERE id=?", (lead_id,)).fetchone()
        if lead:
            messages = "".join(
                "<li>" + esc(row[0]) + "</li>"
                for row in c.execute(
                    "SELECT body FROM messages WHERE lead=? ORDER BY id", (lead_id,)
                )
            )
            history = "".join(
                "<li><strong>" + esc(row[0]) + "</strong> " + esc(row[1]) + "</li>"
                for row in c.execute(
                    "SELECT event,detail FROM history WHERE lead=? ORDER BY id",
                    (lead_id,),
                )
            )
            detail = f"<section><h2>Lead #{lead['id']}</h2><p>{esc(lead['reason'])} · Confidence {esc(lead['confidence'])}</p><h3>Qualification</h3><pre>{esc(json.dumps(json.loads(lead['fields']), indent=2))}</pre><h3>Simulated outbox</h3><ol>{messages or '<li>No messages</li>'}</ol><details><summary>Activity history</summary><ol>{history}</ol></details></section>"
            if lead["status"] == "review" and lead["owner"] == "sales":
                detail += f'<section><h2>Sales handover</h2><form method="post" action="/review"><input type="hidden" name="lead" value="{lead["id"]}"><label>Reviewer qualification <select name="outcome"><option>Hot</option><option>Warm</option><option>Cold</option></select></label><button>Accept handover</button></form></section>'
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Lead Desk</title>
<style>*{{box-sizing:border-box}}body{{margin:0;background:#f3f5ef;color:#193c36;font:16px/1.5 system-ui}}main{{max-width:1050px;margin:auto;padding:32px 20px}}header{{display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid #b8c9b9}}h1{{font:600 46px Georgia}}h2{{margin-top:0;font:600 29px Georgia}}.metrics{{display:grid;grid-template-columns:repeat(4,1fr);margin:24px 0;gap:10px}}.metrics div,section{{background:white;padding:20px;border:1px solid #c5d1c8;border-radius:8px}}b{{display:block;font-size:30px}}section{{margin:18px 0}}label{{display:block;margin:12px 0}}select,input,textarea,button{{font:inherit;padding:9px;border:1px solid #9eb1a6;border-radius:4px}}textarea,input{{width:100%}}button{{background:#195643;color:white;cursor:pointer}}table{{border-collapse:collapse;width:100%}}td,th{{padding:8px;text-align:left;border-bottom:1px solid #d8dfd8}}a{{color:#17654c}}pre,li{{white-space:pre-wrap;overflow-wrap:anywhere}}@media(max-width:620px){{.metrics{{grid-template-columns:1fr 1fr}}section{{overflow-x:auto}}}}</style>
<main><header><h1>Lead Desk</h1><span>Model · {esc(MODE)}</span></header><div class="metrics">{tiles}</div><section><h2>Intake</h2><form method="post" action="/intake"><label>Channel <select name="source"><option>website</option><option>instagram</option></select></label><label>Synthetic email<input type="email" name="email" placeholder="buyer@example.test"></label><label>Enquiry or reply<textarea required rows="3" name="message"></textarea></label><button>Process enquiry</button></form></section><section><h2>Lead queue</h2><table><tr><th>Lead</th><th>Source</th><th>Score</th><th>Status</th><th>Owner</th></tr>{table}</table></section>{detail}</main></html>"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        route = urlsplit(self.path)
        if route.path != "/":
            self.send_error(404)
            return
        try:
            c = db(DB)
        except sqlite3.Error:
            self.send_error(503, "CRM temporarily unavailable")
            return
        try:
            body = dashboard(c, parse_qs(route.query).get("lead", [None])[0]).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(body)
        finally:
            c.close()

    def do_POST(self):
        if self.path not in ("/webhook", "/intake", "/review"):
            self.send_error(404)
            return
        c = None
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 65536:
                raise ValueError()
            raw = self.rfile.read(size)
            if self.path == "/review":
                c = db(DB)
                form = parse_qs(raw.decode())
                lead = int(form["lead"][0])
                if not accept_handover(c, lead, form["outcome"][0]):
                    self.send_error(409, "Handover already handled")
                    return
                self.send_response(303)
                self.send_header("Location", "/?lead=" + str(lead))
                self.end_headers()
                return
            if self.path == "/intake":
                form = parse_qs(raw.decode())
                src = form["source"][0]
                event = {
                    "source": src,
                    "event_id": uuid.uuid4().hex,
                    "payload": {
                        "email": form.get("email", [""])[0],
                        ("message" if src == "website" else "text"): form["message"][0],
                    },
                }
            else:
                event = json.loads(raw)
                if not isinstance(event, dict) or not isinstance(
                    event.get("payload"), dict
                ):
                    raise ValueError()
                event.pop("fault", None)
            lead = receive(DB, event)
            if lead is None:
                self.send_error(422, "Event queued")
                return
            if self.path == "/intake":
                self.send_response(303)
                self.send_header("Location", "/?lead=" + str(lead))
                self.end_headers()
            else:
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"lead": lead}).encode())
        except (KeyError, ValueError, TypeError):
            self.send_error(400, "Invalid event")
        finally:
            if c is not None:
                c.close()

    def log_message(self, *args):
        pass


class ConsoleServer(ThreadingHTTPServer):
    last_sweep = 0.0

    def service_actions(self):
        import time
        from sweep import sweep

        if time.monotonic() - self.last_sweep >= 60:
            self.last_sweep = time.monotonic()
            try:
                c = db(DB)
                try:
                    sweep(c)
                finally:
                    c.close()
            except sqlite3.Error:
                # Intake remains available through the independent recovery queue.
                return


if __name__ == "__main__":
    port = int(os.getenv("PORT", "8765"))
    print(f"Lead Desk: http://127.0.0.1:{port}", flush=True)
    ConsoleServer(("127.0.0.1", port), Handler).serve_forever()
