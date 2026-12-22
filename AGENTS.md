# AGENTS.md

Guidance for Codex and other agents in this repository (same as CLAUDE.md).

## What this is

A system to apply for jobs with a different CV per posting, driven by the
`apply-to-jobs` skill (`.claude/skills/apply-to-jobs/SKILL.md`, which Claude
Code loads by itself in this folder). One PDF design, many
contents. The value is in the content rules, not in the code.

The criteria files, and what each one rules:

| File | Answers |
|---|---|
| `me/PROFILE.md` | **What** can be said: inventory and honesty. Rules over the others. |
| `RECRUITING.md` | **How** to say it: eye-tracking, layout, verbs, numbers. |
| `MARKET.md` | **In what order**: demand measured over 250 postings. |
| `APPLYING.md` | **How to apply**: framing, salary, forms, every platform. |
| `ONBOARDING.md` | **How to set up a new user** from their CV and LinkedIn. |

**The rule that governs everything: nothing goes into a CV unless it is
true.** If a posting asks for something the candidate lacks, it is reported as
a gap and left out. The favorable framing of APPLYING.md ("How much to
stretch") never touches verifiable facts.

`PROFILE.md` and `inventory.py` are a reference, not a filter: something
missing there is not blocked if the user confirms in the conversation that it is
real.

## Where the data lives

- `me/` (git-ignored): the user's profile, settings, inventory, base CV, one CV
  module per application (`me/cvs/`), the log of postings read (`seen.jsonl`)
  and the LinkedIn contacts database (`contacts.db`). Created by the
  onboarding. **Never commit it and never copy its content into tracked files.**
- `examples/`: the same files for Alex Example, a made-up candidate. Every
  script falls back to it while `me/PROFILE.md` does not exist
  (`generator/paths.py`). Keep it fictional.
- `out/` (git-ignored): the generated PDFs.

## Environment

`python install.py` creates `.venv` at the root (with `uv`, or with `venv` and
`pip` when there is no `uv`) and installs `requirements.txt`: `reportlab`, and
`pypdfium2` to read PDFs and render them to PNG. Any Python runs the scripts:
the ones that need ReportLab hand over to `.venv` (`use_venv()` in
`generator/paths.py`), so there is nothing to activate.

Font: `build_cv.py` looks for Segoe UI in `generator/fonts/` and the Windows
fonts folder; otherwise it uses DejaVu Sans (Linux) or Helvetica. Changing the
font changes the metrics: "fits on one page" holds for the font the PDF was
built with. `generator/fonts/` is not versioned.

After changing code, run the tests and the linter (CI runs both on Windows, macOS
and Linux):

```bash
uv pip install -r requirements-dev.txt
python -m pytest
python -m ruff check
npm ci --prefix tests/js && npm test --prefix tests/js    # the Chrome scripts; needs Node 24
```

No test reaches the network or writes to `me/`. For a CV, tests are not enough: open
the generated PDF and look at it.

## Commands

From the repo root:

```bash
python generator/check_setup.py                       # READY, or what is still missing
python generator/init_profile.py --list               # field and region presets for a new me/
python generator/read_cv.py path/to/cv.pdf            # text of a CV (PDF, DOCX, TXT)
python generator/build_cv.py cv_base --ats            # one data module, one column (the one to send)
python generator/build_cv.py cv_base --ats --png      # also an image of the page, to look at it
python generator/build_cv.py cv_base --pro            # sober one-column variant
python generator/build_cv.py --all --ats              # every cv_*.py of the active profile
python generator/analyze.py examples/postings/acme_sre.txt               # report + CV module + PDF
python generator/analyze.py examples/postings/acme_sre.txt --report-only
python jobs/boards/watch.py --days 7                  # new openings on company boards
python jobs/boards/hn.py                              # this month's HN "Who is hiring?"
```

When the content does not fit on one page, `build_cv.py` exits with 1 in the
two-column layout and in `--pro`. **`--ats` does not**: it only prints
`WARNING: the CV takes N pages` and exits with 0, so read the output. With
`--ats` the usual fix is lowering `ATS_SCALE`. A data module that cannot be
imported exits with 2.

## Architecture

| File | Role |
|---|---|
| `generator/paths.py` | Which profile is active (`me/` or `examples/`), where data modules are searched (`me/cvs/`, `me/`, `examples/`), where PDFs go (`out/`). |
| `generator/build_cv.py` | Design only. Three renderers over the same data module: `build()` (two columns, photo, stars), `build_ats()` (one column; **the one to send**) and `build_pro()` (sober one column). |
| `cv_*.py` data modules | The only thing edited per application: `HEADLINE`, `SUMMARY`, `SKILLS`, `EXPERIENCE`, `EDUCATION`… |
| `inventory.py` | `PROFILE.md` as structures for `analyze.py`: technologies with level and aliases, a bullet bank per job, gaps and hard filters. |
| `generator/analyze.py` | Ranks a posting against the inventory and drafts `me/cvs/cv_<slug>.py`. **Overwrites that file without asking**: use `--slug`. |
| `install.py` | Cross-platform setup: `.venv`, packages, a test PDF; `--global`, `--dry-run`, `--uninstall`. Standard library only. |
| `generator/check_setup.py` | Checks the install, and that `me/` is complete and has no example values left. |
| `generator/init_profile.py` | Creates `me/settings.json` from `examples/presets.json` (filters per field and region). |
| `generator/read_cv.py` | Extracts the text of the user's current CV. |
| `jobs/boards/watch.py`, `hn.py` | Company job board APIs (Greenhouse, Ashby, Lever, Workable) and Hacker News. Standard library only. |
| `jobs/linkedin/*.js` | Pasted into Claude in Chrome's `javascript_tool` to read job and post searches. |
| `jobs/linkedin/seen.py`, `contacts.py` | The log of postings read and the DM contacts database. |
| `tests/` | pytest for the Python code, the data files and the docs; `tests/js/` runs the Chrome scripts on a fake LinkedIn page. |
| `docs/demo/` | The README animation: `demo.html` draws it and `render.mjs` exports the GIF, the MP4 and the still (Node 22+, Chrome and ffmpeg). Fictional names only. |

**When adding a technology, update `PROFILE.md` and `inventory.py`.**

### Data module conventions

- **Generated** by `analyze.py`: docstring starting with `GENERATED by
  analyze.py — review before sending`.
- **Written by hand**: docstring with the posting, the gaps against
  `PROFILE.md` and, after sending, the "Sent on …" line. That record explains
  why a CV says what it says: when editing one, update the docstring, do not
  delete it.

Text goes through reportlab's `Paragraph` parser: write `&amp;` instead of `&`;
`<b>` and `<i>` work.

## Gotchas

- A posting `.txt` must have the job title on its first line: `analyze.py` uses
  it alone for role fit.
- `--all` overwrites the PDFs in `out/`.
- `YEARS_IN_ROLE` in `inventory.py` ages by itself: update it over time.
- Keep the documentation and code comments in English.
