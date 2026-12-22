#!/usr/bin/env python3
"""LinkedIn contacts to write to by hand.

Posts whose way to apply is a direct message or a comment: that is not
automated (risk of an account restriction), so they are stored here with a
suggested message and you write to them whenever you want.

    python jobs/linkedin/contacts.py pending            # what is left to write
    python jobs/linkedin/contacts.py add file.json      # add one or more (list of objects)
    python jobs/linkedin/contacts.py mark <id> written  # or: discarded, replied
    python jobs/linkedin/contacts.py show <id>          # full card with the suggested message

Standard library only. The database lives in me/contacts.db, outside git.
"""

import json
import sqlite3
import sys
from datetime import date
from pathlib import Path

DB = Path(__file__).resolve().parents[2] / "me" / "contacts.db"
STATES = ("pending", "written", "replied", "discarded")
REQUIRED = ("id", "author", "post_url", "channel")

SCHEMA = """
CREATE TABLE IF NOT EXISTS contact (
    id          TEXT PRIMARY KEY,   -- post id (post-<n> or group-<g>-<n>)
    date        TEXT NOT NULL,      -- when it was found
    author      TEXT NOT NULL,
    profile_url TEXT,               -- profile or page of who posted
    post_url    TEXT NOT NULL,
    role        TEXT,
    company     TEXT,
    place       TEXT,               -- remote LATAM, a city, etc.
    channel     TEXT NOT NULL,      -- dm | comment
    text        TEXT,               -- the post, trimmed
    message     TEXT,               -- suggested message to send
    state       TEXT NOT NULL DEFAULT 'pending',
    note        TEXT
);
"""
FIELDS = ("id", "date", "author", "profile_url", "post_url", "role", "company", "place",
          "channel", "text", "message", "state", "note")


def connect():
    DB.parent.mkdir(exist_ok=True)
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    return con


def add(path):
    rows = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(rows, dict):
        rows = [rows]
    # INSERT OR IGNORE would drop an incomplete row and count it as a duplicate.
    for r in rows:
        missing = [f for f in REQUIRED if not r.get(f)]
        if missing:
            sys.exit(f"nothing added: {r.get('id') or r} has no {', '.join(missing)}")
    con = connect()
    new = 0
    for r in rows:
        r.setdefault("date", date.today().isoformat())
        r.setdefault("state", "pending")
        cur = con.execute(
            f"INSERT OR IGNORE INTO contact ({', '.join(FIELDS)}) "
            f"VALUES ({', '.join(':' + f for f in FIELDS)})",
            {f: r.get(f) for f in FIELDS},
        )
        new += cur.rowcount
    con.commit()
    print(f"{new} new, {len(rows) - new} already there")


def pending():
    con = connect()
    rows = con.execute(
        "SELECT id, date, author, role, company, place, channel FROM contact"
        " WHERE state = 'pending' ORDER BY date DESC").fetchall()
    for r in rows:
        print(f"{r['id']}  {r['date']}  {r['channel']:<8}  {r['role'] or '-'} · "
              f"{r['company'] or '-'} · {r['place'] or '-'}  ({r['author']})")
    print(f"{len(rows)} pending")


def show(id_):
    r = connect().execute("SELECT * FROM contact WHERE id = ?", (id_,)).fetchone()
    if not r:
        sys.exit(f"no such id: {id_}")
    for k in r.keys():
        print(f"{k}: {r[k]}")


def mark(id_, state):
    if state not in STATES:
        sys.exit(f"invalid state; use one of {STATES}")
    con = connect()
    n = con.execute("UPDATE contact SET state = ? WHERE id = ?", (state, id_)).rowcount
    con.commit()
    if not n:
        sys.exit(f"no such id: {id_}")
    print("ok")


if __name__ == "__main__":
    # Posts are full of emoji, and a Windows console in cp1252 would crash on them.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args = sys.argv[1:]
    if args[:1] == ["add"] and len(args) == 2:
        add(args[1])
    elif args[:1] == ["pending"]:
        pending()
    elif args[:1] == ["show"] and len(args) == 2:
        show(args[1])
    elif args[:1] == ["mark"] and len(args) == 3:
        mark(args[1], args[2])
    else:
        sys.exit(__doc__)
