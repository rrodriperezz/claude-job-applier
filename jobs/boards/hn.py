#!/usr/bin/env python3
"""Filters the monthly "Ask HN: Who is hiring?" thread on Hacker News.

Takes the latest thread (posted by the whoishiring account on the first
weekday of the month), keeps the comments that match `filters.role_regex` of
your settings and accept remote work from your region, and prints company,
emails and links. The region comes from `filters.open_location_regex` (open to
you) and `filters.closed_regions` ("remote, US only" is closed to someone
outside the US). What is already in me/seen.jsonl (id hn-<comment>) is not
repeated.

    python jobs/boards/hn.py              # this month's thread
    python jobs/boards/hn.py --all        # include the ones already seen
    python jobs/boards/hn.py --month 2026-10

Standard library only; uses the public Algolia API for HN.
"""

import argparse
import html
import json
import re
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "generator"))

import paths  # noqa: E402

API = "https://hn.algolia.com/api/v1"

# Used when settings.json has no filters.closed_regions.
CLOSED_REGIONS = ["us", "usa", "u.s.", "united states", "canada", "north america",
                  "eu", "europe", "uk"]


def region_filters(filters):
    """(open to you, restricted to a region you are not in, names one of those regions)."""
    closed = filters.get("closed_regions", CLOSED_REGIONS)
    # Lookarounds instead of \b, which fails next to the final dot of "U.S.".
    regions = r"(?<!\w)(" + "|".join(map(re.escape, closed)) + r")(?!\w)" if closed else r"(?!)"
    return (
        re.compile(filters["open_location_regex"] + r"|anywhere|worldwide|any time ?zone|"
                   r"fully remote", re.I),
        re.compile(rf"remote(ly)?[^.\n]{{0,25}}{regions}[ -]?only|{regions}[ -]based only|"
                   rf"must (be|reside|live)( based)? in (the )?{regions}", re.I),
        re.compile(regions, re.I),
    )


FILTERS = paths.load_settings()["filters"]
ROLE = re.compile(FILTERS["role_regex"], re.I)
REMOTE = re.compile(r"remote", re.I)
OPEN, ONLY, ELSEWHERE = region_filters(FILTERS)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def thread(month):
    data = fetch(f"{API}/search_by_date?tags=story,author_whoishiring&query=hiring&hitsPerPage=12")
    for h in data["hits"]:
        if "who is hiring" in h["title"].lower() and (not month or h["created_at"].startswith(month)):
            return h["objectID"], h["title"]
    raise SystemExit("thread not found")


def text_of(c):
    t = re.sub(r"<p>", "\n", c.get("text") or "")
    t = re.sub(r'<a href="([^"]+)"[^>]*>[^<]*</a>', r"\1", t)
    return html.unescape(re.sub(r"<[^>]+>", "", t))


def main():
    # Postings carry any character; a Windows console in cp1252 would crash on them.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--month")
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()

    log = paths.seen_log()
    seen = set()
    if log.exists():
        seen = {json.loads(l)["id"] for l in log.open(encoding="utf-8") if l.strip()}

    thread_id, title = thread(args.month)
    comments = fetch(f"{API}/items/{thread_id}")["children"]
    n = 0
    for c in comments:
        t = text_of(c)
        cid = f"hn-{c['id']}"
        if not t or not ROLE.search(t) or not REMOTE.search(t) or ONLY.search(t):
            continue
        if not OPEN.search(t) and ELSEWHERE.search(t.split("\n")[0]):
            continue
        if not args.all and cid in seen:
            continue
        n += 1
        head = t.strip().split("\n")[0][:160]
        emails = sorted(set(re.findall(r"[\w.+-]+(?:@| ?\[at\] ?)[\w-]+(?:(?:\.| ?\[dot\] ?)[\w-]+)+", t)))
        links = sorted(set(re.findall(r"https?://[^\s)]+", t)))[:3]
        flag = "open" if OPEN.search(t) else "remote?"
        print(f"{cid}  [{flag}]  {head}\n    email: {', '.join(emails) or '-'}  "
              f"links: {' '.join(links) or '-'}\n")
    print(f"{n} matching comments in «{title}» (of {len(comments)})")


if __name__ == "__main__":
    main()
