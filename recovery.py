"""Preserve synthetic intake on a separate filesystem queue when CRM writes fail."""

import argparse
import hashlib
import json
import os
import sqlite3
import tempfile
import time
from pathlib import Path

from desk import db, process


def queue_dir(database):
    return Path(
        os.getenv("LEAD_RECOVERY_DIR", str(Path(database).parent / "pending-events"))
    )


def preserve(database, event):
    target = queue_dir(database)
    target.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(event, ensure_ascii=False, sort_keys=True)
    name = hashlib.sha256(serialized.encode()).hexdigest() + ".json"
    with tempfile.NamedTemporaryFile(
        dir=target, mode="w", encoding="utf8", delete=False
    ) as temp:
        temp.write(serialized)
        temp.flush()
        os.fsync(temp.fileno())
    os.replace(temp.name, target / name)


def receive(database, event):
    for attempt in range(3):
        try:
            c = db(database)
            try:
                lid = process(c, event)
            finally:
                c.close()
            if lid is None:
                preserve(database, event)
            return lid
        except sqlite3.Error:
            time.sleep(0.05 * (attempt + 1))
    preserve(database, event)
    return None


def retry(database):
    restored = 0
    for path in sorted(queue_dir(database).glob("*.json")):
        try:
            event = json.loads(path.read_text(encoding="utf8"))
        except FileNotFoundError:
            continue
        if receive(database, event) is not None:
            path.unlink(missing_ok=True)
            restored += 1
    return restored


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default=os.getenv("LEAD_DB", "leads.sqlite"))
    args = parser.parse_args()
    print("Recovered events:", retry(args.db))
