# ONBOARDING.md: setting up a new user

What Claude does the first time, or whenever `generator/check_setup.py` reports
something missing. The user only answers two messages and reviews one PDF:

1. **Message 1:** their CV, their LinkedIn profile and what they are looking for.
2. **Message 2:** one numbered list with what the sources did not say.
3. **Review:** the base CV.

Everything else is Claude's work. The data goes to `me/`, which is git-ignored:
it never gets into the repository. `examples/` has the same files for a made-up
candidate (Alex Example), to use as templates.

How to talk to the user: plain words, in their language, no file names or
regular expressions unless they ask. Say in one line what you are doing at each
step. Any answer can be "skip" or "I do not know".

## 0. Check the setup

```bash
python generator/check_setup.py
```

Use whatever Python the system has (`python`, `python3` or `py`): the scripts
switch to `.venv` by themselves.

- `NEEDS INSTALL`: tell the user you are going to install the PDF tools inside
  this folder, run `python install.py`, and check again.
- `NEEDS ONBOARDING`: follow the steps below. If only some items are listed, do
  only the steps that fix them.
- `READY`: skip this file and go apply.

## 1. Ask for the sources

One message, then wait:

> Let's set up your profile. It takes two messages from you. Please send me:
>
> 1. **Your CV**: the path to the PDF or Word file, or paste the text.
> 2. **Your LinkedIn profile** (linkedin.com/in/…).
> 3. **What you are looking for**: the roles, remote or on-site, and the country
>    you live in.
>
> I save it only in this folder of your computer, outside the repository.

Send only those three: the rest of the questions wait for step 4, because the
sources answer most of them. Do not look for a CV on the user's computer: use
only what they send.

With no CV, LinkedIn is enough to start, and the other way around. With neither,
interview them job by job (title, company, dates, what they did, with numbers).

## 2. Read them

- **CV:** `python generator/read_cv.py <path>` prints the text of a PDF, DOCX or
  TXT. If a PDF has no text (a scan), read it as an image or ask for the text.
- **LinkedIn:** open the profile in Claude in Chrome and read it with
  `get_page_text`. The main page cuts long sections: also open
  `details/experience/`, `details/education/`, `details/certifications/`,
  `details/skills/` and `details/languages/` under the profile URL.
- **LinkedIn without Chrome:** ask the user to open their own profile, choose
  "More" (or "Resources") → "Save to PDF", and send that file. Never ask for
  their password.
- Where the CV and LinkedIn disagree (dates, titles, a job missing from one),
  keep both: it becomes a question in step 4.

## 3. Create `me/` with the filters of their field

```bash
python generator/init_profile.py --list
python generator/init_profile.py --field backend --region latam --place Colombia --place Medellín
```

This writes `me/settings.json` with the job title and region filters filled in
and the personal fields blank. The region is the one they live in (every region
also accepts worldwide jobs); `worldwide` is for the places not listed. If no
field fits, take the closest one and rewrite `role_regex`, `exclude_role_regex`
and the role lists for theirs.

Then draft `me/PROFILE.md` following `examples/PROFILE.md`: contact, languages,
every job with its bullets, a technology table with levels, what the user does
**not** have, education and certifications with their status, work
authorization, and the numbers worth using. Mark every open question `TODO:`.

## 4. Ask what is missing

**One message, numbered**, so the user can answer "1 yes, 2 no, 3 …". Only what
the sources did not answer, with your best guess to confirm instead of an open
question. Eight questions at most; group the rest. Always needed:

1. **Contradictions and status:** dates or titles that differ, whether each
   certification is still valid, whether a degree is finished.
2. **Levels:** show the technology table you drafted ("in production: …; used a
   little: …; only studied: …") and ask what to move.
3. **Numbers:** for the two or three strongest achievements, anything measurable
   (time, scale, before and after). No number is a valid answer: the bullet goes
   without it. Never invent one.
4. **Never used:** a short list of common technologies of their field that do
   not appear in the sources, to confirm they are gaps.
5. **Salary:** for remote jobs, for postings in English, and for local jobs (net
   and gross if their country's forms ask for gross). One figure is enough.
6. **Work authorization, notice period** and phone, if they are not in the CV.
7. **Limits:** companies, industries, places or roles to skip.
8. **Submitting:** "Should I submit each application on my own, or show you each
   one before sending it?" The answer goes to `auto_submit`. If they have doubts,
   start with `false`: it can be changed at any time.

Close the message with the defaults, so they only speak up if they disagree:

> Unless you say otherwise, your forms will say that any contract type works and
> that recorded interviews are fine. Gender and photo stay blank, optional
> cookies and marketing are rejected, and I send at most 15 LinkedIn Easy Apply
> applications a day.

Write the answers into `me/PROFILE.md` and remove each `TODO:`. What the user
does not want to answer stays out of the CV.

## 5. Write the rest of `me/`

All from `me/PROFILE.md`, with the files in `examples/` as templates:

| File | What goes in |
|---|---|
| `me/settings.json` | The blanks left by step 3: contact, `cv_upload_filename` (e.g. `JaneDoe-Backend-CV.pdf`), `auto_submit`, work modes, salary and form defaults. `check_setup.py` lists the ones still empty. |
| `me/inventory.py` | The same facts in structures: technologies with level and aliases, a bank of bullets per job tagged with the technologies they prove, what is missing, and the hard filters. `init_profile.py` prints the role lists. Adapt `LOCATION_BLOCKERS`, `GOOD_LOCATIONS` and `FAR_COUNTRIES` to where the user lives. |
| `me/cv_base.py` | The base CV, in the language of most postings. Every CV per posting inherits from it. |

**LinkedIn search:** open `linkedin.jobs_search_url` of `me/settings.json` in
Chrome, set the location and work mode filters the user wants, check that the
results are of their role, and copy the final URL back. Keep `f_TPR=r86400`
(last 24 hours).

## 6. Review the base CV

```bash
python generator/build_cv.py cv_base --ats --png
```

It has to say `(1 page)`. Look at the image yourself, then show the user the PDF
path and ask what to correct. Fix `me/PROFILE.md`
first and then the files that derive from it.

## 7. Finish

Run `python generator/check_setup.py` until it says `READY`. Then tell the user,
in a few lines, the salary and submitting choices you recorded and how to start:

> All set. Paste a job link, or say "find jobs and apply". For the first ones I
> suggest a single link, so you can see how it works.

Never write passwords, tokens or ID numbers into `me/`. Logins are done by the
user in their own browser.
