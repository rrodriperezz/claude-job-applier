---
name: apply-to-jobs
description: Applies to jobs end to end with Claude in Chrome. It finds postings (LinkedIn, company job boards, Hacker News, recruiter posts), writes a one-page CV tailored to each posting, fills in the application form (LinkedIn Easy Apply or an external site) and submits it. On first use it onboards the user from their CV and LinkedIn profile. Use when the user pastes one or more linkedin.com/jobs links, asks to "apply to this job", asks to find jobs and apply ("find jobs and apply", "apply for 1 hour", "today's batch"), asks to search recruiter posts, or asks to set up or update their job-search profile.
---

# Apply to jobs

The repository of this skill is `${CLAUDE_SKILL_DIR}/../../..`: every path here is
relative to it, and every command runs from it. Any Python 3.11 or newer works
(`python`, `python3` or `py`): the scripts switch to the repository's `.venv` by
themselves.

The rules (how much to stretch, salary, file name, form answers, every
platform, traps) are in **`APPLYING.md`**. It is the single source: read it whole
before step 1, and `RECRUITING.md` before step 3.

Framing is **favorable**, per "How much to stretch" in APPLYING.md. Verifiable
facts (degree, certifications, employers, tools used, visa, total years) stay as
they are. **Never claim anything that is not in `me/PROFILE.md` or that the user
did not confirm.**

## Steps

### 0. Check the profile (every time)

```bash
python generator/check_setup.py
```

- `READY`: go on.
- `NEEDS INSTALL`: tell the user you are installing the PDF tools inside this
  folder, run `python install.py`, and check again.
- `NEEDS ONBOARDING`: follow `ONBOARDING.md` before anything else. It asks the
  user for their CV and LinkedIn profile, asks the open questions in one
  message, writes `me/`, and reviews the base CV with them. Do not apply to
  anything until it says `READY`.

If the browser tools of Claude in Chrome are missing, tell the user to restart
with `claude --chrome`, or to run `/chrome` to install or reconnect the
extension. The onboarding can go on without it, with the LinkedIn profile saved
as a PDF.

If the user asks to update their profile (new job, new certification, new
salary), edit `me/PROFILE.md` first and then the files that derive from it.

Done when `check_setup.py` says `READY`.

### 1. Find postings (only if no links were given)

Follow "Finding postings", "Other sources" and "Searching posts" in
APPLYING.md: company boards (`jobs/boards/watch.py`), Hacker News
(`jobs/boards/hn.py`), the LinkedIn search from `me/settings.json` with
`jobs/linkedin/search_jobs.js`, local sources, agencies and recruiter posts
with `jobs/linkedin/search_posts.js`. Drop what is already in `me/seen.jsonl`
and filter by title and place without opening.

Posts with a link go to the normal flow; posts that ask for the CV by email
are sent from Gmail with the CV attached; posts that ask for a DM or a comment
are stored with `jobs/linkedin/contacts.py` for the user to write by hand,
sending nothing.

Done when there is a list of new postings of the user's roles, up to the daily
cap, and the ones discarded by title are out without being opened.

### 2. Read each posting

For each link, take `currentJobId`, open `https://www.linkedin.com/jobs/view/<id>/`
in a Claude in Chrome tab and read it with `get_page_text`. Note: company,
title, location and work mode, language, Easy Apply or external, published
salary, requirements in order, required schedule.

Done when every posting has that card complete.

### 3. Write one CV per posting

A hand-written `me/cvs/cv_<company>_<role>.py` inheriting from `me/cv_base.py`
(APPLYING.md, "Writing the CV"), with headline, summary and skills in the
posting's order, and a docstring with the link, the focus and the gaps. Build it
with `python generator/build_cv.py cv_<company>_<role> --ats` and copy the PDF
from `out/`, renamed to `cv_upload_filename`, into `<scratchpad>/send/<company>/`.

Done when every PDF says `(1 page)` and one of the batch was looked at as an
image (`--png`).

### 4. Fill in each application

One tab per posting. Follow the platform's section in APPLYING.md (for Easy
Apply, patch the file input before "Upload resume"). Answer every question with
the stretching rules, the salary and the form answers from `me/settings.json`;
fix prefilled values that contradict them.

Done when every form has all required fields filled, the CV uploaded, and sits
at the last step before submitting. Whatever needs a login stays pending, with
its tab open.

### 5. Submit and verify

If `me/settings.json` → `auto_submit` is `true`, submit each one. If it is
`false`, show the user a short summary of each filled form (company, role, CV,
salary and any unusual answer) and submit only the ones they approve.

Confirm each submission with the platform's success screen (APPLYING.md lists
them).

Done when every submission has its confirmation seen on screen.

### 6. Log and summarize

A "Sent on …" line inside the docstring of each CV module; one line per posting
read in `me/seen.jsonl` (`jobs/linkedin/seen.py`). Close finished tabs. Then the
"Final summary" of APPLYING.md in the chat.

Done when every application of the batch is in its docstring, in `seen.jsonl`
and in the summary.

**If the user asks for a time** ("apply for 1 hour"): follow "Timed session" in
APPLYING.md. Steps 1 to 5 repeat posting by posting, source by source, until the
time is up (check it with `date`), and step 6 closes the session.
