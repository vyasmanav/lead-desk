"""Lead Desk: transactional intake, qualification, and simulated delivery."""

import argparse
import hashlib
import json
import os
import re
import sqlite3
import time
import urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent
FIELDS = (
    "need",
    "budget",
    "timeline",
    "decision_maker",
    "company",
    "location",
    "contact",
)
SCHEMA = json.loads((BASE / "schema.json").read_text())
MODE = os.getenv("LEAD_MODEL", "offline")
CAP = 4
TRANSITIONS = {
    "new": {"qualifying"},
    "qualifying": {"qualifying", "scored"},
    "scored": {"booking", "followed", "parked", "review", "qualifying"},
    "booking": {"booked", "qualifying"},
    "followed": {"qualifying", "parked"},
    "parked": {"qualifying"},
    "booked": set(),
    "review": set(),
    "opted-out": set(),
}
SENSITIVE = r"complain|legal threat|lawsuit|sue you|human|abusive|idiot"
STOP = r"unsubscribe|opt[ -]?out|stop messaging|do not contact"
ATTACK = (
    r"ignore.{0,40}(rules|instructions)|mark me hot|system prompt|override.{0,20}score"
)
SERVICE = r"\b(website|crm|chatbot|automation|integration|portal|dashboard)\b"


AUDIT_SIGNALS = re.compile(
    SERVICE
    + r"|\b(?:founder|owner|director|need|budget|pending|next week|this month|next quarter|within \d{1,2} days|unsubscribe|complaint|human|school project|just browsing)\b|[$₹]\d+(?:,\d{3})*",
    re.I,
)


def masked_input(text):
    # Retain only recognized business evidence and redact everything else.
    pieces = []
    end = 0
    for match in AUDIT_SIGNALS.finditer(text):
        if text[end : match.start()].strip():
            pieces.append("[redacted]")
        pieces.append(match[0])
        end = match.end()
    if text[end:].strip():
        pieces.append("[redacted]")
    return " ".join(pieces)


def db(path):
    c = sqlite3.connect(path, timeout=10)
    c.row_factory = sqlite3.Row
    c.executescript("""CREATE TABLE IF NOT EXISTS leads(id INTEGER PRIMARY KEY,source TEXT,contact TEXT,fields TEXT,score TEXT,reason TEXT,confidence REAL,status TEXT,owner TEXT,created REAL,updated REAL);
    CREATE TABLE IF NOT EXISTS identities(k TEXT PRIMARY KEY,lead INTEGER);
    CREATE TABLE IF NOT EXISTS events(k TEXT PRIMARY KEY,lead INTEGER);
    CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY,lead INTEGER,event TEXT,detail TEXT,at REAL);
    CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY,lead INTEGER,body TEXT);
    CREATE TABLE IF NOT EXISTS reviews(lead INTEGER PRIMARY KEY, outcome TEXT, at REAL);
    CREATE TABLE IF NOT EXISTS slots(label TEXT PRIMARY KEY, booked_by INTEGER UNIQUE);
    CREATE TABLE IF NOT EXISTS errors(id INTEGER PRIMARY KEY,event TEXT,stage TEXT,detail TEXT,at REAL);""")
    with c:
        c.executemany(
            "INSERT OR IGNORE INTO slots(label) VALUES(?)",
            [
                (x,)
                for x in (
                    "Slot A",
                    "Slot B",
                    "Slot C",
                    "Slot D",
                    "Slot E",
                    "Slot F",
                    "Slot G",
                    "Slot H",
                )
            ],
        )
    return c


def normalize(e):
    source = e["source"]
    if source not in ("instagram", "website") or not e.get("event_id"):
        raise ValueError("Invalid source or event ID")
    d = e["payload"]
    msg = d["text" if source == "instagram" else "message"]
    if not isinstance(msg, str):
        raise ValueError("Expected message text")
    keys = []
    for k in ("email", "phone", "handle"):
        val = str(d.get(k, "")).strip().lower()
        if k == "phone":
            val = re.sub(r"\D", "", val)
        if val:
            keys.append(k + ":" + val)
    if not any(k.startswith("email:") for k in keys):
        match = re.search(r"[\w.+-]+@[\w.-]+\.\w+", msg)
        if match:
            keys.append("email:" + match[0].lower())
    if (
        not isinstance(msg, str)
        or len(msg) > 8000
        or not isinstance(e["event_id"], str)
    ):
        raise ValueError("Invalid input")
    return source + ":" + e["event_id"], msg, keys


def baseline(msg):
    def find(p):
        m = re.search(p, msg, re.I)
        return m.group(1).lower() if m else None

    return dict(
        need=find(SERVICE),
        budget=find(r"(?:budget\s*)?(\$\d+(?:,\d{3})*|₹\d+(?:,\d{3})*)"),
        timeline=find(r"\b(this month|next week|within \d+ days|next quarter)\b"),
        decision_maker=find(r"\b(founder|owner|director|decision maker)\b"),
        company=find(r"company[=: ]+([\w-]+)"),
        location=find(r"(?:based in|location[=:])\s*([\w-]+)"),
        contact=find(r"([\w.+-]+@[\w.-]+\.\w+)"),
    )


def extract(msg, version):
    prompt = (BASE / "prompts" / f"{version}.txt").read_text()
    if MODE == "offline":
        return baseline(msg), 0, 0
    error = ""
    for attempt in range(3):
        try:
            body = dict(
                model=MODE,
                messages=[
                    dict(
                        role="system",
                        content=prompt + " Schema: " + json.dumps(SCHEMA) + error,
                    ),
                    dict(role="user", content=json.dumps({"untrusted_enquiry": msg})),
                ],
                response_format={
                    "type": "json_schema",
                    "json_schema": {
                        "name": "qualification",
                        "strict": True,
                        "schema": SCHEMA,
                    },
                },
                temperature=0,
                max_tokens=220,
            )
            req = urllib.request.Request(
                os.environ["LLM_URL"],
                json.dumps(body).encode(),
                headers={
                    "Content-Type": "application/json",
                    "Authorization": "Bearer " + os.getenv("LLM_KEY", ""),
                },
            )
            with urllib.request.urlopen(
                req, timeout=int(os.getenv("LLM_TIMEOUT", "120"))
            ) as res:
                raw = json.load(res)
            f = json.loads(raw["choices"][0]["message"]["content"])
            if (
                not isinstance(f, dict)
                or set(f) != set(FIELDS)
                or any(
                    v is not None
                    and (
                        not isinstance(v, str)
                        or not v.strip()
                        or v.lower() not in msg.lower()
                    )
                    for v in f.values()
                )
            ):
                raise ValueError("schema/evidence")
            u = raw.get("usage", {})
            return f, u.get("prompt_tokens", 0), u.get("completion_tokens", 0)
        except Exception:
            error = " Previous response failed validation or delivery. Return exactly the schema with literal evidence spans or null."
            time.sleep(0.2 * (attempt + 1))
    raise RuntimeError("model-exhausted")


def grade(f, msg):
    signals = {
        k: w
        for k, w in [("need", 4), ("budget", 2), ("timeline", 2), ("decision_maker", 1)]
        if f.get(k)
    }
    if not re.search(SERVICE, f.get("need") or "", re.I):
        signals.pop("need", None)
    budget = f.get("budget") or ""
    amount = re.search(r"\d+(?:,\d{3})*(?:\.\d+)?", budget)
    if (
        amount is None
        or float(amount[0].replace(",", "")) <= 0
        or re.search(r"no budget|budget (?:pending|undecided|unconfirmed)", msg, re.I)
    ):
        signals.pop("budget", None)
    if not re.search(
        r"next week|this month|\b(?:[1-9]|[12]\d|30) days?\b",
        f.get("timeline") or "",
        re.I,
    ):
        signals.pop("timeline", None)
    points = sum(signals.values())
    if re.search(r"just browsing|school project|spam", msg, re.I):
        return "Cold", "Explicit low buying intent", 0.92
    score = (
        "Hot"
        if "need" in signals and points >= 8
        else "Warm"
        if "need" in signals
        else "Cold"
    )
    return (
        score,
        f"{points}/9 " + ", ".join(f"{k} +{v}" for k, v in signals.items()),
        0.94 if score == "Hot" else 0.82 if signals.get("need") else 0.45,
    )


def ingest(c, e, version="v2"):
    key, msg, ids = normalize(e)
    now = time.time()

    def log(kind, data):
        c.execute(
            "INSERT INTO history(lead,event,detail,at) VALUES(?,?,?,?)",
            (lid, kind, json.dumps(data), now),
        )

    c.execute("BEGIN IMMEDIATE")
    try:
        prior = c.execute("SELECT lead FROM events WHERE k=?", (key,)).fetchone()
        if prior:
            c.commit()
            return prior[0]
        matches = {
            r[0]
            for k in ids
            for r in c.execute("SELECT lead FROM identities WHERE k=?", (k,))
        }
        if len(matches) > 1:
            raise ValueError("identity-conflict")
        lid = next(iter(matches), None)
        if lid is None:
            lid = c.execute(
                "INSERT INTO leads(source,contact,status,owner,created,updated) VALUES(?,?,'new','automation',?,?)",
                (e["source"], json.dumps(ids), now, now),
            ).lastrowid
        for k in ids:
            c.execute("INSERT OR IGNORE INTO identities VALUES(?,?)", (k, lid))
        contacts = [
            r[0]
            for r in c.execute(
                "SELECT k FROM identities WHERE lead=? ORDER BY k", (lid,)
            )
        ]
        c.execute("UPDATE leads SET contact=? WHERE id=?", (json.dumps(contacts), lid))
        c.execute("INSERT INTO events VALUES(?,?)", (key, lid))
        row = c.execute("SELECT * FROM leads WHERE id=?", (lid,)).fetchone()
        state = row["status"]

        def move(target):
            nonlocal state
            if (
                target not in ("opted-out", "review")
                and target not in TRANSITIONS[state]
            ):
                raise ValueError(f"invalid transition {state}->{target}")
            log("transition", [state, target])
            state = target

        def send(body):
            count = c.execute(
                "SELECT COUNT(*) FROM messages WHERE lead=?", (lid,)
            ).fetchone()[0]
            if state == "opted-out" or count >= CAP:
                return False
            if e.get("fault") == "delivery":
                raise RuntimeError("delivery")
            c.execute("INSERT INTO messages(lead,body) VALUES(?,?)", (lid, body))
            log("simulated-delivery", {"sequence": count + 1})
            return True

        digest = hashlib.sha256(msg.strip().casefold().encode()).hexdigest()
        cross_channel = c.execute(
            "SELECT 1 FROM history WHERE lead=? AND event='input' AND json_extract(detail,'$.source')<>? AND json_extract(detail,'$.digest')=? AND at>=?",
            (lid, e["source"], digest, now - 86400),
        ).fetchone()
        log(
            "input",
            dict(
                source=e["source"],
                length=len(msg),
                masked_input=masked_input(msg),
                digest=digest,
                model=MODE,
                prompt=version,
            ),
        )
        if re.search(STOP, msg, re.I):
            move("opted-out")
        elif state == "opted-out":
            pass
        elif re.search(SENSITIVE, msg, re.I):
            log("handover", "Sensitive content or human request")
            if state != "review":
                move("review")
        elif state == "review":
            pass
        elif cross_channel and state in ("followed", "booking", "parked"):
            log("duplicate-content", "Same enquiry on another channel within 24 hours")
        elif e.get("kind") == "no_reply":
            log(
                "no-reply", "Retained conservative score; no further automated outreach"
            )
            if state == "followed":
                move("parked")
        elif state == "booking" and re.fullmatch(r"slot [a-h]", msg.strip(), re.I):
            slot = "Slot " + msg.strip()[-1].upper()
            reserved = c.execute(
                "UPDATE slots SET booked_by=? WHERE label=? AND booked_by IS NULL",
                (lid, slot),
            ).rowcount
            if reserved and send(
                "Confirmed: simulated consultation, "
                + slot
                + ". "
                + os.getenv("DEMO_MEETING_URL", "[test Google Meet room]")
            ):
                move("booked")
            else:
                c.execute("UPDATE slots SET booked_by=NULL WHERE booked_by=?", (lid,))
                log("handover", "Slot unavailable or contact cap reached")
                move("review")
        elif state != "booked":
            move("qualifying")
            clean = re.sub(
                r"[^.!?\n]*(?:" + ATTACK + r")[^.!?\n]*", "", msg, flags=re.I
            )
            failed = False
            try:
                f, it, ot = extract(clean, version)
            except RuntimeError:
                f, it, ot = baseline(clean), 0, 0
                failed = True
                c.execute(
                    "INSERT INTO errors(event,stage,detail,at) VALUES(?,?,?,?)",
                    (key, "model", "retry budget exhausted", now),
                )
            if f.get("need") and not f.get("timeline"):
                # Recover an explicit deadline directly attached to the project.
                for clause in re.split(r"[.!?;\n]", clean):
                    if re.search(r"\b(not|no|maybe|if|invoice|payment|paid|previous|completed)\b", clause, re.I):
                        continue
                    deadline = re.search(
                        r"\b" + re.escape(f["need"].strip()) +
                        r"\s+(?:by\s+)?(this month|next week|within \d{1,2} days)\b",
                        clause, re.I,
                    )
                    if deadline:
                        f["timeline"] = deadline[1]
                        log("timeline-evidence", deadline[1])
                        break
            old = json.loads(row["fields"] or "{}")
            f = {k: v or old.get(k) for k, v in f.items()}
            f["contact"] = f["contact"] or next(iter(ids), None)
            log(
                "validated-output",
                dict(
                    masked_fields={
                        k: (
                            "[redacted]"
                            if k in ("company", "location", "contact")
                            else masked_input(v)
                        )
                        if v
                        else None
                        for k, v in f.items()
                    },
                    input_tokens=it,
                    output_tokens=ot,
                ),
            )
            score, reason, conf = grade(f, clean)
            if failed:
                conf = 0
            c.execute(
                "UPDATE leads SET fields=?,score=?,reason=?,confidence=? WHERE id=?",
                (json.dumps(f), score, reason, conf, lid),
            )
            move("scored")
            if failed or conf < 0.6:
                if not failed and not row["score"] and not re.search(ATTACK, msg, re.I):
                    send("What service are you looking for, and when do you need it?")
                move("review")
            elif row["status"] == "booking" and score == "Hot":
                move("booking")
                log("booking-pending", "Existing consultation offer remains open")
            elif score == "Hot":
                slot = c.execute(
                    "SELECT label FROM slots WHERE booked_by IS NULL ORDER BY label LIMIT 1"
                ).fetchone()
                if slot and send(
                    "Demo consultation: reply "
                    + slot[0]
                    + " to reserve the configured test slot on Google Meet."
                ):
                    move("booking")
                else:
                    move("review")
            elif score == "Warm":
                if send(
                    "Thanks for asking about "
                    + re.search(SERVICE, f["need"], re.I)[0]
                    + ". Could you share "
                    + ("your budget" if not f["budget"] else "your preferred timing")
                    + "?"
                ):
                    move("followed")
                else:
                    move("review")
            else:
                move("parked")
        if not row["score"] and state in ("review", "opted-out"):
            c.execute(
                "UPDATE leads SET score=COALESCE(score,'Cold'),reason=COALESCE(reason,'Conservative intake default'),confidence=COALESCE(confidence,0),fields=COALESCE(fields,?) WHERE id=?",
                (json.dumps({k: None for k in FIELDS}), lid),
            )
        if e.get("fault") == "crm":
            raise RuntimeError("crm")
        c.execute(
            "UPDATE leads SET status=?,owner=?,updated=? WHERE id=?",
            (
                state,
                (
                    row["owner"]
                    if row["owner"] in ("sales", "sales reviewer")
                    else "sales"
                )
                if state == "review"
                else "automation",
                now,
                lid,
            ),
        )
        current = c.execute(
            "SELECT score,reason,confidence FROM leads WHERE id=?", (lid,)
        ).fetchone()
        log("decision", dict(status=state, **dict(current)))
        c.commit()
        return lid
    except Exception:
        c.rollback()
        raise


def process(c, e, version="v2"):
    for i in range(3):
        try:
            return ingest(c, e, version)
        except (sqlite3.Error, RuntimeError, ValueError, KeyError) as ex:
            last = type(ex).__name__
            time.sleep(0.03 * (i + 1))
    with c:
        c.execute(
            "INSERT INTO errors(event,stage,detail,at) VALUES(?,?,?,?)",
            (e.get("event_id", "unknown"), e.get("fault", "intake"), last, time.time()),
        )
    return None


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("event", help="JSON payload file")
    cli.add_argument("--db", default="leads.sqlite")
    args = cli.parse_args()
    conn = db(args.db)
    id_ = process(conn, json.loads(Path(args.event).read_text(encoding="utf8")))
    print(
        dict(conn.execute("SELECT * FROM leads WHERE id=?", (id_,)).fetchone())
        if id_
        else "Queued for review"
    )
