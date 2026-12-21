# ONBOARDING.md: setting up a new user

The skill cannot apply for anyone until `me/` holds that person's profile. This
file is what Claude does the first time, or whenever `generator/check_setup.py`
reports something missing.

`me/` is git-ignored: the user's data never goes into the repo. `examples/` has
the same files for a made-up candidate (Alex Example); use them as the template
for every file below.

## When it runs

At the start of every session the skill runs:

```bash
python generator/check_setup.py
```

- `READY`: skip this file and go apply.
- `NEEDS ONBOARDING`: follow the steps below, then run it again until it says
  `READY`. If only some items are listed, do only the steps that fix them.

## 1. Ask for the sources

Ask in one message, and wait for the answer:

> To apply on your behalf I first need your profile. Please send me:
> 1. **Your current CV**: the path to the PDF or DOCX, or paste the text.
> 2. **Your LinkedIn profile URL** (linkedin.com/in/…).
> 3. **What you are looking for**: roles, remote/hybrid/on-site, and where you
>    can work from.

If the user has no CV, the LinkedIn profile is enough to start. If they have
neither, interview them for each job (title, company, dates, what they did, with
numbers) and build the profile from that.

## 2. Read them

- **CV:** read the file with your file tools (PDF and DOCX are readable). If it
  was pasted, use the text.
- **LinkedIn:** open the profile in Claude in Chrome and read it with
  `get_page_text`. The main page truncates long sections: also open
  `/details/experience/`, `/details/education/`, `/details/certifications/`,
  `/details/skills/` and `/details/languages/` under the same profile URL.
- Where the CV and LinkedIn disagree (dates, titles, a job missing from one),
  write both down: it becomes a question in step 3.

## 3. Draft the profile and ask what is missing

Write `me/PROFILE.md` following `examples/PROFILE.md`: contact, languages, every
job with its bullets, a technology table with levels, what the user does **not**
have, education and certifications with their status, work authorization, and
the numbers worth using. Mark every doubt with `TODO:`.

Then ask the open questions **in a single message**, grouped, and only the ones
the sources did not answer. The usual ones:

- **Facts to confirm:** dates or titles where the CV and LinkedIn disagree;
  whether each certification is still valid; whether a degree is completed or in
  progress.
- **Levels:** for each technology, used in production (and for how long),
  used in something real but limited, or only studied.
- **Numbers:** for the two or three strongest achievements, what can be
  measured (time saved, scale, before and after). Never invent one: if there is
  no number, the bullet goes without it.
- **Gaps:** common technologies in their field they have never used, so they
  are never claimed.
- **Work authorization** and the countries they can legally work in.
- **Salary expectations:** for remote jobs, for postings in English, and for
  local jobs (net and gross, if the forms of their country ask for gross).
- **Form defaults:** notice period, contract type (employee, contractor,
  either), and whether they accept recorded interviews.
- **Search:** target roles, work modes, countries; roles and places to skip.
- **Auto-submit:** "Should I submit each application without asking you, or
  show it to you before sending?" The answer goes to `auto_submit`.

Remove each `TODO:` as it gets answered. A question the user does not want to
answer is noted as such and the field stays out of the CV.

## 4. Write the rest of `me/`

All from `PROFILE.md`, using the files in `examples/` as templates:

| File | What goes in |
|---|---|
| `me/settings.json` | Contact and form data, `cv_upload_filename` (e.g. `JaneDoe-DevOps-CV.pdf`), `auto_submit`, targets, salary, form defaults, the LinkedIn search URL and the role and location filters. |
| `me/inventory.py` | The same facts as `PROFILE.md` in structures: technologies with level and aliases, a bank of bullets per job tagged with the technologies they prove, what is missing, and the hard filters. |
| `me/cv_base.py` | The base CV, in the language of most postings. Every CV per posting inherits from it. |
| `me/seen.jsonl` | Empty file: the log of every posting read. |

The **LinkedIn search URL**: open `linkedin.com/jobs/search-results/` in
Chrome, search the target roles with the location filters the user wants, set
"Date posted" to the last 24 hours (`f_TPR=r86400`), and copy the URL.

The **filters** in `settings.json` are regular expressions over job titles and
locations used by `jobs/boards/watch.py` and `hn.py`. Adapt the example ones to
the user's roles and region.

If the user is not in the field of the example (DevOps), also adapt the
`OWN_ROLES` and `OTHER_ROLES` lists of `me/inventory.py`.

## 5. Check the base CV with the user

```bash
python generator/build_cv.py cv_base --ats
```

It has to say `(1 page)`. Render it to PNG (`pypdfium2`), look at it, and show
it to the user. Ask for corrections and apply them to `PROFILE.md` first and
then to the other files.

## 6. Finish

Run `python generator/check_setup.py` until it says `READY`. Then tell the user
in a few lines what was set up, the salary and the auto-submit choice, and how
to start: paste LinkedIn job links, or say "find jobs and apply".

Never write passwords, tokens or ID numbers into `me/`. Logins are done by the
user in their own browser.
