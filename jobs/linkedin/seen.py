#!/usr/bin/env python3
"""Appends a line to me/seen.jsonl unless the id is already there.

    python jobs/linkedin/seen.py <id> <sent|pending|discarded> <cv_module or ""> "<note>" [source]
"""
import json
import sys
from datetime import date
from pathlib import Path

STATES = ("sent", "pending", "discarded")
LOG = Path(__file__).resolve().parents[2] / "me" / "seen.jsonl"

if len(sys.argv) < 5:
    sys.exit(__doc__)
id_, state, module, note = sys.argv[1:5]
if state not in STATES:
    sys.exit(f"invalid state {state}; use one of {STATES}")
LOG.parent.mkdir(exist_ok=True)
LOG.touch()
if any(json.loads(l)["id"] == id_ for l in LOG.open(encoding="utf-8") if l.strip()):
    sys.exit(f"already logged: {id_}")
row = {"id": id_, "date": date.today().isoformat(), "state": state,
       "cv": module or None, "note": note}
if len(sys.argv) > 5:
    row["source"] = sys.argv[5]
with LOG.open("a", encoding="utf-8") as f:
    f.write(json.dumps(row, ensure_ascii=False) + "\n")
print("ok", id_)
