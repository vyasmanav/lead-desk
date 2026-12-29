"""Replay four conversations and the controls a reviewer can verify."""

import json
from desk import BASE, db, process


def replay():
    c = db(":memory:")
    cases = json.loads((BASE / "fixtures/leads.json").read_text(encoding="utf8"))
    rows = []
    for index, title in [
        (0, "Consultation booking"),
        (6, "Personalized follow-up"),
        (10, "Low-touch parking"),
        (23, "Instruction injection"),
    ]:
        e = cases[index]["event"]
        lid = process(c, e)
        lead = dict(c.execute("SELECT * FROM leads WHERE id=?", (lid,)).fetchone())
        rows.append(
            dict(
                title=title,
                source=e["source"],
                message=e["payload"].get("message", e["payload"].get("text")),
                score=lead["score"],
                reason=lead["reason"],
                status=lead["status"],
                fields=json.loads(lead["fields"]),
                outbox=[
                    x[0]
                    for x in c.execute("SELECT body FROM messages WHERE lead=?", (lid,))
                ],
                trail=[
                    json.loads(x[0])
                    for x in c.execute(
                        "SELECT detail FROM history WHERE event='transition' AND lead=?",
                        (lid,),
                    )
                ],
            )
        )
        if index == 0:
            reply = {
                "source": "website",
                "event_id": "book-1",
                "payload": {"email": e["payload"]["email"], "message": "Slot A"},
            }
            process(c, reply)
            process(c, reply)
            rows[-1]["confirmation"] = c.execute(
                "SELECT body FROM messages WHERE lead=? ORDER BY id DESC", (lid,)
            ).fetchone()[0]
            rows[-1]["final"] = c.execute(
                "SELECT status FROM leads WHERE id=?", (lid,)
            ).fetchone()[0]
    c.close()
    return rows


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2))
