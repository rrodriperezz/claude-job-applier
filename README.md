# claude-job-applier

A [Claude Code](https://claude.com/claude-code) skill that applies to jobs end
to end.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/demo-still.png">
  <img src="docs/demo.gif" width="840" alt="Animation: the cursor opens a job posting, a one-page CV is written for it, the form is filled in and submitted, more postings follow, and a calendar fills up with interviews.">
</picture>

<sub>Illustration with a made-up candidate and made-up companies, not a recording or a promise of results. Also as [MP4](docs/demo.mp4).</sub>

What it does:

1. **Sets you up** the first time: asks for your CV and your LinkedIn profile,
   reads both, asks what is missing (levels, numbers, salary, what you are
   looking for) and builds your profile and base CV.
2. **Finds postings** on LinkedIn, on the public Greenhouse, Ashby, Lever and
   Workable boards of 334 companies, in Hacker News' monthly "Who is hiring?"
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
field and region and writes these pieces for you:

| What is tuned for DevOps in LATAM | Where yours goes |
|---|---|
| Your skills, achievements and what you have never used | `me/PROFILE.md`, `me/inventory.py` |
| Which job titles count as yours, and which do not | `filters` in `me/settings.json`, `OWN_ROLES` and `OTHER_ROLES` in `me/inventory.py` |
| Where you can work from | `filters.open_location_regex` and `targets` in `me/settings.json` |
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

- [Claude Code](https://claude.com/claude-code) with the **Claude in Chrome**
  extension, and your LinkedIn session open in that Chrome.
- Python 3.11 or newer and [uv](https://docs.astral.sh/uv/).
- Optional: the Gmail connector in Claude, for postings that ask for the CV by
  email and to read the replies.

## Install

```bash
git clone https://github.com/rrodriperezz/claude-job-applier.git
cd claude-job-applier
uv venv .venv && uv pip install --python .venv/bin/python -r requirements.txt   # Windows: .venv/Scripts/python

# The skill, with the repo path filled in
mkdir -p ~/.claude/skills/apply-to-jobs
sed "s#<REPO>#$(pwd)#g" skill/apply-to-jobs/SKILL.md > ~/.claude/skills/apply-to-jobs/SKILL.md
```

## First run

Open Claude Code in the repo and say **"set up my job search"** (or just paste
a job link). The skill sees there is no profile yet and starts the onboarding
([`ONBOARDING.md`](ONBOARDING.md)):

1. It asks for your CV (a PDF or DOCX path, or pasted text) and your LinkedIn
   profile URL, and reads both.
2. It drafts your profile and asks, in a single message, what the sources do
   not say: technology levels, numbers behind your achievements, what you have
   never used, salary, work authorization, target roles and places, and whether
   to submit without asking you.
3. It writes your data to `me/` (git-ignored, never leaves your machine through
   this repo) and shows you your base CV to review.

Until then every tool works with a made-up example candidate (Alex Example, in
[`examples/`](examples/)), so you can try them right after cloning:

```bash
.venv/bin/python generator/build_cv.py cv_acme_sre --ats                         # -> out/
.venv/bin/python generator/analyze.py examples/postings/acme_sre.txt --report-only
.venv/bin/python jobs/boards/watch.py --days 7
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

## How it is built

| Path | What it is |
|---|---|
| `skill/apply-to-jobs/SKILL.md` | The steps Claude follows. |
| [`ONBOARDING.md`](ONBOARDING.md) | How a new user gets set up from their CV and LinkedIn. |
| [`APPLYING.md`](APPLYING.md) | The rules: framing, salary, forms and the traps of each platform. |
| [`RECRUITING.md`](RECRUITING.md) | How a recruiter reads (the Ladders eye-tracking study) and what that means for the CV. |
| [`MARKET.md`](MARKET.md) | What 250 DevOps, SRE and Cloud postings ask for. |
| `generator/` | The CV PDF with ReportLab (three layouts over one data module), the posting analyzer and the setup check. |
| `jobs/boards/` | `watch.py` (job board APIs) and `hn.py` (Hacker News), plus the lists of companies and nearshore agencies. Standard library only. |
| `jobs/linkedin/` | Scripts pasted into Chrome to read job and post searches, the log of postings seen and the DM contacts database. |
| `examples/` | The made-up candidate: profile, settings, inventory, base CV, one CV per posting and a posting. |
| `me/` | Yours, created by the onboarding. Git-ignored. |

## License

MIT.
