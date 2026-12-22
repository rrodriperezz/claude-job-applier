# -*- coding: utf-8 -*-
"""
Starts your profile: creates me/ with the search filters of your field and region.

    python generator/init_profile.py --field backend --region latam --place Colombia
    python generator/init_profile.py --list

Writes me/settings.json (filters filled in, personal fields blank) and an empty
me/seen.jsonl. Files that already exist are left alone. The rest of the profile
comes from the onboarding (ONBOARDING.md); check_setup.py says what is missing.
Standard library only.
"""

import argparse
import json
import os
import re
import sys
import unicodedata
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import paths  # noqa: E402


def load_presets():
    return json.loads((paths.EXAMPLES / "presets.json").read_text(encoding="utf-8"))


def _spellings(place):
    """Lowercase place with and without accents: postings write both."""
    plain = unicodedata.normalize("NFKD", place.lower())
    return {place.lower(), "".join(c for c in plain if not unicodedata.combining(c))}


def _place_regex(places):
    """Whole words only: "Lima" is not in Limassol, nor "US" in Australia."""
    words = set()
    for p in places:
        if p.isupper() and len(p) <= 3:
            # Keeps its capitals: the "us" of "join us" is not a country.
            words.add(f"(?-i:{re.escape(p)})")
        else:
            words |= {re.escape(s) for s in _spellings(p)}
    return rf"(?<!\w)({'|'.join(sorted(words))})(?!\w)"


def build_settings(field, region, places=()):
    """Settings for a field and region of presets.json, with the personal fields blank."""
    presets = load_presets()
    f, r = presets["fields"][field], presets["regions"][region]
    s = json.loads((paths.EXAMPLES / "settings.json").read_text(encoding="utf-8"))
    del s["_example"]
    here = {s for p in places for s in _spellings(p)}

    s["candidate"] = dict.fromkeys(s["candidate"], "")
    s["cv_upload_filename"] = ""
    s["auto_submit"] = None
    s["targets"] = {"roles": f["roles"], "work_modes": "", "skip": ""}
    s["salary"] = {k: (v if k == "published_range" else "") for k, v in s["salary"].items()}
    s["form_defaults"].update(
        country_if_missing="The closest option to the candidate's country",
        availability="", us_eastern_overlap="")
    keywords = urllib.parse.quote(" OR ".join(f["roles"]))
    s["linkedin"]["jobs_search_url"] = (
        f"https://www.linkedin.com/jobs/search-results/?keywords={keywords}&f_TPR=r86400")
    s["linkedin"]["post_searches"] = [f"{q} {r['search_word']}" for q in f["searches"]]
    s["filters"] = {
        "role_regex": f["role_regex"],
        "exclude_role_regex": f["exclude_role_regex"],
        "open_location_regex": "|".join(([_place_regex(places)] if places else [])
                                        + [r["open_location_regex"]]),
        "closed_regions": [c for c in r["closed_regions"] if c not in here],
    }
    return s


def main():
    presets = load_presets()
    ap = argparse.ArgumentParser(
        description="Create me/ with the search filters of your field and region.")
    ap.add_argument("--field", choices=list(presets["fields"]))
    ap.add_argument("--region", choices=list(presets["regions"]), default="latam",
                    help="where the jobs have to be open to (default: latam)")
    ap.add_argument("--place", action="append", default=[],
                    help="a country or city you can work from; repeat it for several")
    ap.add_argument("--list", action="store_true", help="show the fields and regions")
    args = ap.parse_args()
    # A place name the console cannot encode must not stop the setup.
    sys.stdout.reconfigure(errors="replace")

    if args.list or not args.field:
        print("Fields (--field):")
        for name, f in presets["fields"].items():
            print(f"  {name:<10} {', '.join(f['roles'])}")
        print("Regions (--region): " + ", ".join(presets["regions"]))
        print("Another field? Pick the closest one and edit me/settings.json.")
        return 0 if args.list else 2

    (paths.ME / "cvs").mkdir(parents=True, exist_ok=True)
    paths.seen_log().touch()
    target = paths.ME / "settings.json"
    if target.exists():
        print("me/settings.json already exists: left as it is")
    else:
        text = json.dumps(build_settings(args.field, args.region, args.place),
                          ensure_ascii=False, indent=2)
        target.write_text(text + "\n", encoding="utf-8")
        print("me/settings.json written: "
              + ", ".join([args.field, args.region, *args.place]))
    f = presets["fields"][args.field]
    print("Role lists for me/inventory.py:")
    print(f"  OWN_ROLES = {f['own_roles']!r}")
    print(f"  OTHER_ROLES = {f['other_roles']!r}")
    print("Next: python generator/check_setup.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
