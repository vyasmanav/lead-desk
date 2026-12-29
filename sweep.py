"""Apply the 24-hour no-reply rule; safe to invoke repeatedly."""

import json
import os
import time
from desk import db, process


def sweep(c, at=None):
    now = time.time() if at is None else at
    count = 0
    for row in c.execute(
        "SELECT id,source,contact,updated FROM leads WHERE status='followed' AND updated<=?",
        (now - 86400,),
    ).fetchall():
        identities = dict(k.split(":", 1) for k in json.loads(row["contact"]))
        if not identities:
            continue
        event = {
            "source": row["source"],
            "kind": "no_reply",
            "event_id": f"timeout-{row['id']}-{int(row['updated'])}",
            "payload": {
                **identities,
                ("message" if row["source"] == "website" else "text"): "",
            },
        }
        count += process(c, event) is not None
    return count


if __name__ == "__main__":
    c = db(os.getenv("LEAD_DB", "leads.sqlite"))
    print("Timeouts processed:", sweep(c))
