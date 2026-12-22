# -*- coding: utf-8 -*-
"""
Analyzes a job posting against your inventory and drafts a tailored CV.

    python generator/analyze.py examples/postings/acme_sre.txt               # report + CV module + PDF
    python generator/analyze.py examples/postings/acme_sre.txt --report-only
    python generator/analyze.py --batch path/to/postings/                    # rank a folder

The posting is a .txt whose FIRST LINE is the job title: the role fit is
judged on that line alone.

Content always comes from the inventory (me/inventory.py, or the example one):
a script has nowhere else to take it from. Whatever the posting asks for and is
not there shows up as a gap and stays out of the CV; nothing is invented.

That is a limit of this generator, not a content rule: a CV written by hand can
use anything real, recorded or not. See CLAUDE.md.

The generated module is written to me/cvs/ and OVERWRITES a module with the
same name: use --slug to pick another one.
"""

import argparse
import glob
import html
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import paths  # noqa: E402

inv = paths.load_inventory()


# ---------------------------------------------------------------- helpers
def normalize(text):
    """Lowercase, no accents, whitespace collapsed."""
    t = unicodedata.normalize("NFKD", text.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", t)


def _position(text, aliases):
    """First position where any alias appears, or None."""
    best = None
    for a in aliases:
        pattern = re.escape(a.strip())
        # Short words need word boundaries so they do not match inside another word.
        if len(a.strip()) <= 4 and a.strip().isalnum():
            pattern = r"\b" + pattern + r"\b"
        m = re.search(pattern, text)
        if m and (best is None or m.start() < best):
            best = m.start()
    return best


def is_english(text):
    """Rough heuristic: count of distinctly English words."""
    marks = ["the ", " and ", "with ", "you ", "we ", "experience with",
             "required", "skills", "team", "our "]
    return sum(text.count(m) for m in marks) >= 4


# ---------------------------------------------------------------- analysis
def analyze(posting):
    t = normalize(posting)

    # Technologies asked for that the candidate has, in order of appearance.
    found = []
    for key, (level, label, aliases) in inv.TECHNOLOGIES.items():
        pos = _position(t, aliases)
        if pos is not None:
            found.append((pos, key, level, label))
    found.sort()

    gaps = [name for name, aliases in inv.MISSING.items()
            if _position(t, aliases) is not None]
    limited = [name for name, aliases in inv.LIMITED.items()
               if _position(t, aliases) is not None]

    blockers = [label for label, aliases in inv.LOCATION_BLOCKERS
                if _position(t, aliases) is not None]

    # Years asked: patterns like "5 years", "8-10 years", "3+ years".
    asked = 0
    for m in re.finditer(r"(\d{1,2})\s*(?:[-–—+]|\s+to\s+)?\s*(\d{1,2})?\s*"
                         r"(?:years|anos)", t):
        asked = max(asked, int(m.group(1)))

    # Role fit: the title decides. A Data Engineer posting that mentions AWS and
    # Python shares technologies but is not the same job. The title comes from
    # the raw text, because normalize() collapses line breaks.
    title = normalize(posting.strip().splitlines()[0]) if posting.strip() else ""
    if _position(title, inv.OWN_ROLES) is not None:
        role, role_note = 1.0, None
    elif _position(title, inv.OTHER_ROLES) is not None:
        role, role_note = 0.35, "the title is a different role"
    else:
        role, role_note = 0.7, None

    notes = [role_note] if role_note else []

    # The job's country does not block, but outside remote/LATAM it usually
    # means local work authorization.
    remote = _position(t, inv.GOOD_LOCATIONS) is not None
    for country, aliases in inv.FAR_COUNTRIES.items():
        if _position(t, aliases) is not None and not remote:
            notes.append(f"job based in {country}: may require local work authorization")
            break

    if asked > inv.MAX_YEARS_TO_APPLY:
        blockers.append(f"asks for {asked} years; you have {inv.YEARS_IN_ROLE}")
    elif asked > inv.YEARS_IN_ROLE:
        notes.append(f"asks for {asked} years and you have {inv.YEARS_IN_ROLE} "
                     "(close enough to apply)")

    if _position(t, inv.ENGLISH_BLOCKERS) is not None:
        blockers.append(f"asks for native or C2 English (you have {inv.ENGLISH_LEVEL})")
    elif _position(t, inv.ENGLISH_WARNINGS) is not None:
        notes.append(f"asks for C1 English and you have {inv.ENGLISH_LEVEL}: "
                     "the interview may be in English")

    # Score = share of the asked stack you cover × how much of your stack shows
    # up × role fit, minus blockers and weak areas.
    asked_count = len(found) + len(gaps)
    coverage = len(found) / asked_count if asked_count else 0
    relevance = min(1.0, len(found) / 6)
    score = 10 * coverage * relevance * role
    score = max(0, score - 1.5 * len(blockers) - 0.3 * len(limited))

    return {
        "found": found,
        "gaps": gaps,
        "limited": limited,
        "blockers": blockers,
        "notes": notes,
        "score": round(score, 1),
        "english": is_english(t),
    }


def report(name, a):
    lang = "" if a["english"] else " [posting not in English]"
    print(f"\n=== {name}{lang}")
    print(f"Score: {a['score']}/10")
    if a["blockers"]:
        print("  HARD FILTERS (no CV fixes these):")
        for b in a["blockers"]:
            print(f"    - {b}")
    for n in a["notes"]:
        print(f"  Note: {n}")
    print(f"  Covers ({len(a['found'])}): " + ", ".join(k for _, k, _, _ in a["found"]))
    if a["gaps"]:
        print(f"  Missing: {', '.join(a['gaps'])}")
    if a["limited"]:
        print(f"  Limited experience: {', '.join(a['limited'])}")


# ---------------------------------------------------------------- generation
def pick_bullets(job, keys, minimum=4, maximum=6):
    """Ranks the job's bullets by how many of the posting's technologies they touch."""
    weights = {k: len(keys) - i for i, k in enumerate(keys)}
    scored = []
    for i, b in enumerate(job["bullets"]):
        weight = sum(weights.get(tech, 0) for tech in b["tech"])
        scored.append((-weight, i, b))        # i keeps the original order on ties
    scored.sort()
    chosen = [b for _, _, b in scored[:maximum]]
    # If almost nothing matched, fall back to the first bullets of the bank.
    if len([b for b in chosen if any(t in keys for t in b["tech"])]) < minimum:
        chosen = job["bullets"][:maximum]
    # Back to the bank's order: it reads more naturally.
    order = {id(b): i for i, b in enumerate(job["bullets"])}
    chosen.sort(key=lambda b: order[id(b)])
    return [b["text"] for b in chosen]


def write_module(slug, headline, a, max_skills=9):
    keys = [k for _, k, _, _ in a["found"]]
    skills = [(label, level) for _, _, level, label in a["found"][:max_skills]]
    # If the posting mentions little, top up with the usual strengths.
    for key in inv.DEFAULT_SKILLS:
        if len(skills) >= 6:
            break
        if key not in keys:
            level, label = inv.TECHNOLOGIES[key][:2]
            skills.append((label, level))
            keys.append(key)

    experience = [{
        "title": j["title"],
        "company": j["company"],
        "location": j.get("location", ""),
        "dates": j["dates"],
        "bullets": pick_bullets(j, keys),
    } for j in inv.JOBS]

    contact = [inv.EMAIL, inv.PHONE, inv.LINKEDIN, inv.LOCATION]
    out_dir = paths.ME / "cvs"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"cv_{slug}.py"
    file_base = inv.NAME.replace(" ", "")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("# -*- coding: utf-8 -*-\n")
        fh.write('"""\nGENERATED by analyze.py — review before sending.\n\n')
        fh.write(f"Score: {a['score']}/10\n")
        if a["blockers"]:
            fh.write("HARD FILTERS: " + "; ".join(a["blockers"]) + "\n")
        if a["gaps"]:
            fh.write("Missing (left out of the CV): " + ", ".join(a["gaps"]) + "\n")
        fh.write('"""\n\n')
        fh.write(f'OUTPUT_FILE = "{file_base}CV-{slug}.pdf"\n')
        fh.write(f'OUTPUT_FILE_ATS = "{file_base}-CV-{slug}.pdf"\n')
        fh.write(f"NAME = {inv.NAME!r}\n")
        fh.write(f"HEADLINE = {headline!r}\n")
        fh.write(f"CONTACT = {contact!r}\n")
        fh.write(f"SUMMARY = {inv.SUMMARY!r}\n")
        fh.write(f"SKILLS = {skills!r}\n")
        fh.write(f"LANGUAGES = {inv.LANGUAGES!r}\n")
        fh.write(f"ACTIVITIES = {inv.ACTIVITIES!r}\n")
        fh.write(f"EXPERIENCE = {experience!r}\n")
        fh.write(f"EDUCATION = {inv.EDUCATION!r}\n")
    return path


# ---------------------------------------------------------------- CLI
def main():
    # As in build_cv.py: a console that cannot print a name must not stop the run.
    sys.stdout.reconfigure(errors="replace")
    p = argparse.ArgumentParser(description="Analyze job postings and draft CVs.")
    p.add_argument("posting", nargs="?", help=".txt file with the posting text")
    p.add_argument("--batch", help="folder with several .txt: prints a ranking")
    p.add_argument("--slug", help="short name for the CV module (default: the file name)")
    p.add_argument("--headline", help="CV headline (default: the posting title)")
    p.add_argument("--report-only", action="store_true")
    args = p.parse_args()

    if args.posting and not os.path.isfile(args.posting):
        p.error(f"no such file: {args.posting}")
    if args.posting and not args.report_only:
        paths.use_venv()

    if paths.using_examples():
        print("(using the example profile in examples/: run the onboarding to use yours)")

    if args.batch:
        rows = []
        for path in sorted(glob.glob(os.path.join(args.batch, "*.txt"))):
            with open(path, encoding="utf-8-sig") as fh:
                a = analyze(fh.read())
            rows.append((a["score"], os.path.basename(path), a))
        rows.sort(reverse=True)
        print(f"\n{len(rows)} postings, best first:\n")
        for score, name, a in rows:
            flag = "  BLOCKED" if a["blockers"] else ""
            print(f"{score:>4}/10  {name:<40}{flag}")
        print("\nDetail of the ones not blocked:")
        for _, name, a in rows:
            if not a["blockers"]:
                report(name, a)
        return

    if not args.posting:
        p.error("pass a posting file or use --batch")

    # utf-8-sig: Notepad and PowerShell start the file with an invisible mark.
    with open(args.posting, encoding="utf-8-sig") as fh:
        text = fh.read()
    if not text.strip():
        p.error(f"{args.posting} is empty: paste the posting there, title on the first line")
    a = analyze(text)
    slug = args.slug or os.path.splitext(os.path.basename(args.posting))[0]
    # It becomes a module name, which cannot hold dots or spaces.
    slug = re.sub(r"\W+", "_", slug).strip("_")
    report(slug, a)
    if args.report_only:
        return

    headline = args.headline or text.strip().splitlines()[0].strip()
    # The CV text goes through a markup parser: "R&D" has to be "R&amp;D".
    headline = html.escape(html.unescape(headline), quote=False)
    path = write_module(slug, headline, a)
    print(f"\nCV module written: {path}")

    import importlib

    import build_cv
    paths.enable_data_imports()
    out, pages = build_cv.build_ats(importlib.import_module(f"cv_{slug}"))
    print(f"PDF written: {out} ({pages} page{'s' if pages > 1 else ''})")
    print("\nReview the PDF before sending it. The generator picks, it does not "
          "invent,\nbut the final call is yours.")


if __name__ == "__main__":
    main()
