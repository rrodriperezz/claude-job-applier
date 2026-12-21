#!/usr/bin/env python3
"""Checks the job boards of a list of companies and prints the openings for your role.

Queries the public APIs of Greenhouse, Ashby, Lever and Workable, keeps the
titles that match `filters.role_regex` of your settings, drops locations that
do not match `filters.open_location_regex`, and hides what is already in
me/seen.jsonl. It applies to nothing: the output is the candidate list for a
"find jobs and apply" session (see APPLYING.md).

    python jobs/boards/watch.py              # new openings (not seen) at every company
    python jobs/boards/watch.py --days 14    # only published or updated in the last 14 days
    python jobs/boards/watch.py --all        # include the ones already seen
    python jobs/boards/watch.py --probe      # report which slugs do not answer

Companies come from companies.json and from the agencies.json entries with a
verified slug. Standard library only.
"""

import argparse
import json
import re
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "generator"))

import paths  # noqa: E402

FILTERS = paths.load_settings()["filters"]
ROLE = re.compile(FILTERS["role_regex"], re.I)
NOT_ROLE = re.compile(FILTERS["exclude_role_regex"], re.I)
OPEN = re.compile(FILTERS["open_location_regex"], re.I)

HEADERS = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}


def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=20) as r:
        return json.load(r)


def greenhouse(slug):
    for j in fetch(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs")["jobs"]:
        yield dict(id=f"gh-{slug}-{j['id']}", title=j["title"],
                   place=(j.get("location") or {}).get("name", ""),
                   date=j.get("updated_at", "")[:10], url=j["absolute_url"])


def ashby(slug):
    for j in fetch(f"https://api.ashbyhq.com/posting-api/job-board/{urllib.parse.quote(slug)}")["jobs"]:
        others = [s.get("location", "") for s in j.get("secondaryLocations") or []]
        place = " / ".join([j.get("location", "")] + others)
        yield dict(id=f"ashby-{slug}-{j['id'][:8]}", title=j["title"], place=place,
                   date=(j.get("publishedAt") or "")[:10], url=j["jobUrl"])


def lever(slug):
    for j in fetch(f"https://api.lever.co/v0/postings/{slug}?mode=json"):
        cat = j.get("categories") or {}
        place = " / ".join(cat.get("allLocations") or [cat.get("location", "")])
        day = datetime.fromtimestamp(j["createdAt"] / 1000, timezone.utc).date().isoformat()
        yield dict(id=f"lever-{slug}-{j['id'][:8]}", title=j["text"], place=place,
                   date=day, url=j["hostedUrl"])


def workable(slug):
    # API v3 answers 429 without a browser; the widget does not. It repeats the job once per country.
    jobs = {}
    for j in fetch(f"https://apply.workable.com/api/v1/widget/accounts/{slug}")["jobs"]:
        p = jobs.setdefault(j["shortcode"], dict(
            id=f"workable-{slug}-{j['shortcode']}", title=j["title"], place="",
            date=j.get("published_on") or "",
            url=f"https://apply.workable.com/{slug}/j/{j['shortcode']}/"))
        if j.get("country") and j["country"] not in p["place"]:
            p["place"] += (" / " if p["place"] else "") + j["country"]
    yield from jobs.values()


READERS = {"greenhouse": greenhouse, "ashby": ashby, "lever": lever, "workable": workable}


def companies():
    found = json.loads((HERE / "companies.json").read_text(encoding="utf-8"))
    agencies = HERE / "agencies.json"
    if agencies.exists():
        for a in json.loads(agencies.read_text(encoding="utf-8")):
            if a.get("slug_verified") and a.get("ats") in READERS:
                found.append({"name": a["name"], "ats": a["ats"], "slug": a["slug"]})
    unique = {(c["ats"], c["slug"]): c for c in found}
    return list(unique.values())


def read(c):
    try:
        return c, list(READERS[c["ats"]](c["slug"])), None
    except Exception as err:  # one board down does not stop the rest
        return c, [], f"{type(err).__name__}: {err}"


def main():
    # Postings carry any character; a Windows console in cp1252 would crash on them.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--probe", action="store_true")
    args = ap.parse_args()

    log = paths.seen_log()
    seen = set()
    if log.exists():
        seen = {json.loads(l)["id"] for l in log.open(encoding="utf-8") if l.strip()}
    # Jobs applied to through LinkedIn are logged with the LinkedIn id: the board
    # id is also searched in the notes and in the docstrings of the CV modules.
    record = (log.read_text(encoding="utf-8") if log.exists() else "") + "".join(
        f.read_text(encoding="utf-8") for f in (paths.ME / "cvs").glob("cv_*.py"))
    since = None
    if args.days:
        since = (datetime.now(timezone.utc) - timedelta(days=args.days)).date().isoformat()

    with ThreadPoolExecutor(16) as pool:
        results = list(pool.map(read, companies()))

    if args.probe:
        for c, jobs, err in results:
            print(f"{'FAIL' if err else 'ok  '} {c['ats']:<10} {c['slug']:<28} "
                  f"{err or str(len(jobs)) + ' jobs'}")
        return

    rows, failures = [], []
    for c, jobs, err in results:
        if err:
            failures.append(c["slug"])
        for j in jobs:
            if not ROLE.search(j["title"]) or NOT_ROLE.search(j["title"]):
                continue
            place = j["place"].strip()
            if place and not OPEN.search(place):
                continue
            if since and j["date"] and j["date"] < since:
                continue
            if not args.all and (j["id"] in seen or j["id"].rsplit("-", 1)[1] in record):
                continue
            rows.append((j["date"], c["name"], j))

    for day, name, j in sorted(rows, key=lambda r: r[0], reverse=True):
        print(f"{day or '?':<10}  {name[:18]:<18}  {j['title'][:48]:<48}  "
              f"{(j['place'] or '?')[:30]}\n            {j['id']}  {j['url']}")
    print(f"\n{len(rows)} jobs; {len(results)} boards"
          + (f"; no answer from: {', '.join(failures)}" if failures else ""), file=sys.stderr)


if __name__ == "__main__":
    main()
