# claude-job-applier

[![CI](https://github.com/rrodriperezz/claude-job-applier/actions/workflows/ci.yml/badge.svg)](https://github.com/rrodriperezz/claude-job-applier/actions/workflows/ci.yml)

A [Claude Code](https://claude.com/claude-code) skill that applies to jobs end
to end.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/demo-still.png">
  <img src="docs/demo.gif" width="840" alt="Animation: the cursor opens a job posting, a one-page CV is written for it, the form is filled in and submitted, more postings follow, and a calendar fills up with interviews.">
</picture>

<sub>Illustration with a made-up candidate and made-up companies, not a recording or a promise of results. Also as [MP4](docs/demo.mp4).</sub>

## Quick start

```bash
git clone https://github.com/rrodriperezz/claude-job-applier.git
cd claude-job-applier
claude --chrome
```

Then tell Claude: **"set up my job search"**. It installs what it needs inside
that folder, asks for your CV and your LinkedIn profile, sends you one list of
questions and shows you your base CV. After that, paste a job link or say "find
jobs and apply".

You need [Claude Code](https://code.claude.com/docs/en/quickstart), the
[Claude in Chrome](https://chromewebstore.google.com/detail/claude/fcoeoabgfenejglbffodgkkbkcdhcgfn)
extension and Python 3.11 or newer. More in [Requirements](#requirements);
if something fails, [Troubleshooting](#troubleshooting).

## What it does

1. **Sets you up** the first time: asks for your CV and your LinkedIn profile,
   reads both, asks what is missing (levels, numbers, salary, what you are
   looking for) and builds your profile and base CV.
2. **Finds postings** on LinkedIn, on the public Greenhouse, Ashby, Lever and
   Workable boards of more than 300 companies, in Hacker News' monthly "Who is hiring?"
   thread and in recruiter posts.
3. **Reads each posting** and skips it if it is another role or requires living
   somewhere you cannot work from.
4. **Writes a one-page CV for that posting**: the headline mirrors the job
   title and the skills follow the order of the requirements.
5. **Fills in the form** in your own Chrome (LinkedIn Easy Apply, Greenhouse,
   Ashby, Lever, Workable, Recruitee, SmartRecruiters…) and submits it, or shows
   it to you first if you prefer.
6. **Logs** every posting read and leaves you a summary: what was sent, what is
   waiting for a step of yours, and why.

I used it in November 2026 for more than 100 applications in nine days, as a
DevOps engineer in Uruguay.

![Example CV generated for an SRE posting](docs/example-cv.png)

## Who it is for

Out of the box it is tuned for **DevOps, SRE and Cloud roles open to Latin
America**: that is the search it was built for. The flow itself does not depend
on the role, so it works for **any tech job**: backend, frontend and mobile
developers, data, QA, security, support, product. The onboarding asks for your
field and region and writes these pieces for you. There are ready-made filters
for DevOps, backend, frontend, full stack, mobile, data, machine learning, QA and
security, and for Latin America, North America, Europe and worldwide
([`examples/presets.json`](examples/presets.json)); for any other field Claude
adapts the closest one.

| What is tuned for DevOps in LATAM | Where yours goes |
|---|---|
| Your skills, achievements and what you have never used | `me/PROFILE.md`, `me/inventory.py` |
| Which job titles count as yours, and which do not | `filters` in `me/settings.json`, `OWN_ROLES` and `OTHER_ROLES` in `me/inventory.py` |
| Where you can work from | `filters.open_location_regex`, `filters.closed_regions` and `targets` in `me/settings.json` |
| The LinkedIn job and post searches | `linkedin` in `me/settings.json` |
| The company boards to watch (tech companies, all roles) | [`jobs/boards/companies.json`](jobs/boards/companies.json): add the ones of your field |
| The agencies list (they hire in Latin America) | [`jobs/boards/agencies.json`](jobs/boards/agencies.json) |
| Market demand by technology | [`MARKET.md`](MARKET.md): only DevOps, SRE and Cloud were measured |

## What it does not do

- **It does not invent.** What a posting asks for and you lack stays out and is
  logged as a gap. The framing is favorable, but degree, certifications,
  employers, tools, visa and total years stay as they are (see "How much to
  stretch" in [`APPLYING.md`](APPLYING.md)).
- **It does not create accounts, solve captchas or record videos.** Those
  postings are skipped or left in an open tab for you.
- **It does not send DMs or comment on LinkedIn.** Posts that ask for that are
  stored with a suggested message for you to write by hand.

## Requirements

- [Claude Code](https://code.claude.com/docs/en/quickstart), signed in with a
  Claude plan (Pro, Max, Ultra, Team or Enterprise): the browser connection
  [does not work with an API key](https://code.claude.com/docs/en/chrome#prerequisites).
- Chrome, Edge or another Chromium browser with the **Claude in Chrome**
  extension, and your LinkedIn session open in it. On Windows, use Windows itself
  and not WSL.
- Python 3.11 or newer. With [uv](https://docs.astral.sh/uv/) installed, any
  Python works: it downloads the right one.
- Optional: the Gmail connector in Claude, for postings that ask for the CV by
  email and to read the replies.

## Setup in detail

**Install.** Claude runs it for you the first time. To do it by hand, on any
system:

```bash
python install.py              # python3 on macOS and Linux, py on some Windows
```

It creates `.venv` in this folder, installs the PDF tools and builds an example
CV to check them. Options: `--dry-run` shows the steps without doing them,
`--global` makes the skill available in every folder (it loads by itself in this
one), and `--uninstall` undoes everything and keeps your data.

**Onboarding.** Two messages from you and one PDF to review
([`ONBOARDING.md`](ONBOARDING.md)):

1. You send your CV (PDF, Word or pasted text), your LinkedIn profile and what
   you are looking for. Claude reads both.
2. You answer one numbered list, eight questions at most, with what they do not
   say: levels, numbers behind your achievements, what you have never used,
   salary, work authorization, limits, and whether to submit without asking you.
3. You review your base CV.

**Your data** is saved in `me/`, which git ignores, so it cannot end up in a
commit. Claude reads it to work, like any file you open with Claude Code, and it
reaches the companies you apply to.

**Try it first, without a profile.** Until the onboarding, every tool uses a
made-up candidate (Alex Example, in [`examples/`](examples/)):

```bash
python generator/build_cv.py cv_acme_sre --ats                          # a CV in out/
python generator/analyze.py examples/postings/acme_sre.txt --report-only  # match against a posting
python jobs/boards/watch.py --days 7                                    # real openings on company boards
```

## Use

In Claude Code, inside the repo:

- Paste one or more `linkedin.com/jobs` links: it applies to those.
- **"find jobs and apply"**: goes through every source and applies to what fits.
- **`/goal find jobs and apply for 1 hour`**: the same, nonstop, until the hour is
  up. [`/goal`](https://code.claude.com/docs/en/goal) keeps Claude working across
  turns until the condition is met; without it the request also works, but Claude
  may stop earlier.
- **"update my profile"**: a new job, certification or salary.

LinkedIn restricts accounts that apply a lot automatically: the skill stops at
10 to 15 Easy Apply applications a day (`easy_apply_daily_cap`). External sites
do not count toward that cap.

## Troubleshooting

| What you see | What to do |
|---|---|
| `python` is not found, or opens the Microsoft Store | Use `python3` (macOS, Linux) or `py` (Windows). If there is none, install it from [python.org](https://www.python.org/downloads/). |
| `NEEDS INSTALL`, or "ReportLab is not installed" | `python install.py` |
| Claude does not know the skill | Open Claude Code inside this folder and accept trusting it, or type `/apply-to-jobs`. For every folder: `python install.py --global`. |
| Claude says it has no browser | Start with `claude --chrome`, and run `/chrome` to check the connection. See the [requirements](#requirements). |
| Claude asks for permission at every step | Choose the option that remembers the answer, for the commands of this folder and for the sites you apply on. |
| `NEEDS ONBOARDING` and a list | It says what is missing from your profile. Tell Claude "finish my setup". |
| LinkedIn returns 0 jobs | LinkedIn changed its page. The other sources still work; please [open an issue](https://github.com/rrodriperezz/claude-job-applier/issues). |
| The CV takes 2 pages | Ask Claude to make it fit, or lower `ATS_SCALE` in the CV file (0.95, 0.9). |

## How it is built

| Path | What it is |
|---|---|
| `.claude/skills/apply-to-jobs/SKILL.md` | The steps Claude follows. |
| `install.py` | Sets up the folder on Windows, macOS and Linux. |
| [`ONBOARDING.md`](ONBOARDING.md) | How a new user gets set up from their CV and LinkedIn. |
| [`APPLYING.md`](APPLYING.md) | The rules: framing, salary, forms and the traps of each platform. |
| [`RECRUITING.md`](RECRUITING.md) | How a recruiter reads (the Ladders eye-tracking study) and what that means for the CV. |
| [`MARKET.md`](MARKET.md) | What 250 DevOps, SRE and Cloud postings ask for. |
| `generator/` | The CV PDF with ReportLab (three layouts over one data module), the posting analyzer, the CV reader and the setup check. |
| `jobs/boards/` | `watch.py` (job board APIs) and `hn.py` (Hacker News), plus the lists of companies and nearshore agencies. Standard library only. |
| `jobs/linkedin/` | Scripts pasted into Chrome to read job and post searches, the log of postings seen and the DM contacts database. |
| `examples/` | The made-up candidate: profile, settings, inventory, base CV, one CV per posting, a posting, and the filters per field and region. |
| `me/` | Yours, created by the onboarding. Git-ignored. |

## Tests

```bash
uv venv && uv pip install -r requirements-dev.txt
uv run --no-project pytest                               # Python code, data files and docs
npm ci --prefix tests/js && npm test --prefix tests/js   # the scripts pasted into Chrome (Node 24)
```

No test reaches the network or touches `me/`. On every push, GitHub Actions runs
them on Linux, Windows and macOS, and installs the project from scratch on the
three systems, with and without uv.

## License

MIT.
