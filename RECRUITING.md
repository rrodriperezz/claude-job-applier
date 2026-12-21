# How a recruiter reads: CV design and writing criteria

What a recruiter looks at, in what order and for how long, and what to do about
it. Everything here is **evidence or tested criteria**, not the taste of
whoever writes the CV. If something gets dropped, drop it on purpose and note
why.

This file answers "**how** to say it". `PROFILE.md` answers "**what** can be
said" and rules on honesty: **no technique here justifies claiming something
that is not true.** If a writing rule clashes with the truth, the truth wins and
the content gets cut.

The examples use Alex Example, the made-up profile in `examples/PROFILE.md`.

---

## 1. The hard number: 7.4 seconds

The **Ladders (2018)** eye-tracking study measured the real first scan of
professional recruiters over CVs:

| Finding | Number |
|---|---|
| Average first scan | **7.4 seconds** |
| Earlier measurement of the same study (2012) | 6 seconds |

That time **is not enough to read**: it is enough to decide whether to read. The
whole CV design aims to survive those 7 seconds.

### The eye path is fixed

In that first scan the eye always does the same thing:

1. **Current title and company.**
2. **Previous title and company.**
3. **Glances right, to the dates**, to check progression and gaps.
4. **Drops to the bottom, to education.**

Hence the most important layout rule in this repo:

> **Dates go on the RIGHT, on the same line as the title.**
> If they sit below, that glance to the right finds nothing and the scan breaks.

`build_ats()` in `generator/build_cv.py` does this: title and company in bold
on the left, dates in bold on the right, and the location in grey on the line
below, so it does not compete with the title.

### What works and what sinks

| Works | Sinks |
|---|---|
| Simple one-column layout | **Multiple columns** |
| Clear sections and headings | No section or job headings |
| Bold titles | Uniform text, no hierarchy |
| Achievement bullets | Running paragraphs |
| Generous white space | Cramped layout |
| Short sentences | **Long sentences** |
| E or F reading pattern | Text that does not lead the eye down |

The two-column pattern of `build()` (colored band, photo, stars) is exactly the
one that performs worst in this scan. **To apply for real, use `--ats`**, one
column on white. The two-column one stays as a design reference.

---

## 2. The summary: 4 or 5 lines, not one more

The recruiter screens by answering three questions in order. The summary
answers them before they reach the bullets:

1. **Is the level right?** → years and certification, in the first line.
2. **What is the strongest thing they did?** → the biggest achievement,
   quantified.
3. **Do they get what this job is about?** → the posting's vocabulary.

**Every extra line pushes the experience below the fold, and the recruiter does
not scroll back up.** That is why the limit is hard.

What ruins a summary: adjectives and generalities. "Proactive, results-oriented
professional" says nothing and takes the most expensive space of the CV.

Example (Alex Example, SRE CV):

> Site reliability engineer with 4+ years keeping production systems up in
> banking and cloud consulting. Brought mean time to detect under 5 minutes
> with Prometheus and Grafana alerting, and migrated 12 applications to
> Kubernetes with zero downtime. Managed AWS for 6 clients with Terraform. AWS
> Certified Solutions Architect – Associate.

Level, quantified achievement, grasp of the role and certification, in five
lines.

---

## 3. Numbers: one is worth more than three sentences

A quantified fact weighs more than three vague claims. It is what separates
"I maintain pipelines" from "I cut deploy time from 40 to 8 minutes".

Collect your numbers in `PROFILE.md`, with where each one comes from (see
"Numbers worth using" in `examples/PROFILE.md`).

**Rules when using them:**

- **Do not invent precision.** If what you know is "hundreds of hours a month",
  it goes like that, not as "320 hours". An exact number you cannot reconstruct
  in the interview is worse than an honest range.
- **Proper names count as numbers.** A well-known client or employer gives
  scale without a metric.
- Before sending a new CV, look for metrics for that posting: there is almost
  always data that is not written down.

---

## 4. Verbs: first word, high impact

**Every bullet starts with the verb.** "Led the migration of X" lands; "Was in
charge of X" does not.

| Do not use | Why |
|---|---|
| **was responsible for** | Describes the job, not what was achieved |
| **helped**, **participated in**, **collaborated on** | Dilute ownership: they suggest the achievement was someone else's |
| **worked on**, **did** | Weak and vague |
| **handled** | Passive, describes an assignment and not a result |

Good ones: `Led` · `Built` · `Designed` · `Implemented` · `Automated` ·
`Managed` · `Operated` · `Migrated` · `Optimized` · `Reduced` · `Scaled` ·
`Resolved` · `Drove` · `Owned`.

Use **American** spelling (*optimization*, not *optimisation*; *containerized*,
not *containerised*).

### For CVs in Spanish (Latin America)

The CV gets read in Mexico, Peru, Colombia and Chile, not only in the River
Plate. Avoid regionalisms that sound informal elsewhere: **monté**, **armé**
(say *implementé*, *construí*), **sostuve** as "maintained" (say *gestioné*,
*administré*), and the diluting ones: **me encargué de**, **ayudé a**,
**participé en**, **fui responsable de**. Good ones: `Lideré` · `Implementé` ·
`Diseñé` · `Automaticé` · `Gestioné` · `Administré` · `Migré` · `Optimicé` ·
`Reduje` · `Escalé` · `Construí` · `Resolví` · `Integré`.

---

## 5. Mirror the posting

- **The CV headline mirrors the job title.** If they are hiring a "Platform
  Engineer", the CV says "Platform Engineer" on the first line. The recruiter
  looks for their own job.
- **The skills order mirrors the posting's order.** They scan for their own
  words, in the order they wrote them. `analyze.py` does this automatically:
  it sorts by position of appearance in the posting.
- **Lead with the posting's tools, even if they are not your strongest.** If
  your strongest is GitLab CI and the posting asks for GitHub Actions, lead with
  GitHub Actions and put GitLab after. It still shows, but does not take the
  scan spot.
- **Drop what the posting does not ask for.** A real technology the posting
  does not mention takes a line that pushes down what matters.

---

## 6. How to claim without exaggerating

Three patterns worth reusing:

**An explicit scope makes the claim defensible.** "PostgreSQL: queries and
migrations, not administration" is not an excuse: it is what lets you name
PostgreSQL without it collapsing in the interview. **Do not delete the scope to
sound stronger.**

**Claim your own action, not the headcount.** If you are the only person doing
DevOps at your company, the CV says "Led the DevOps adoption", not "sole DevOps
owner". The first is about you and verifiable; the second claims something
about the company's staff that, if checked, can backfire over a sentence you did
not need.

**Study is not production.** What you learned goes in the skills section, which
says "I can work with this". Experience bullets only describe what was done for
an employer or client. If a technology without production use needs
explaining, it gets one line in education.

---

## 7. The file name is read too

The recruiter sees the attachment name before opening it.

- **Yes**: `JaneDoe-CV-PlatformEngineer.pdf`
- **No**: `JaneDoeCV-Cloud-ATS.pdf`, `cv_base-Pro.pdf`

Set it with `OUTPUT_FILE_ATS` in the data module, and use `cv_upload_filename`
when uploading. Without it, the renderer appends "-ATS", which looks odd in an
attachment.

---

## 8. Checklist before sending

1. Does it fit on **one page**? `--ats` says how many it takes. If it overflows,
   lower `ATS_SCALE` before cutting content.
2. Does the **headline mirror** the job title?
3. Is the **summary** 4-5 lines, answering level, achievement and grasp of the
   role?
4. Is there **at least one number** in the first three bullets?
5. Does **every** bullet start with a verb, none from the "do not use" list?
6. Are the **dates on the right**?
7. Are the **posting's tools** before your favorites?
8. Is there anything you **cannot defend** in an interview? If so, it goes.
9. Is the **file name** presentable?
10. Open the PDF and look at it. Verification in this repo is visual.

---

## Sources

- [The Ladders — You have 7.4 seconds to make an impression](https://www.theladders.com/career-advice/you-only-get-6-seconds-of-fame-make-it-count)
- [HR Dive — Eye tracking study shows recruiters look at resumes for 7 seconds](https://www.hrdive.com/news/eye-tracking-study-shows-recruiters-look-at-resumes-for-7-seconds/541582/)
- [HR Daily Advisor — Recruiters average 7.4 seconds reviewing a résumé](https://hrdailyadvisor.hci.org/2018/11/15/eye-tracking-recruiters-average-7-4-seconds-reviewing-a-resume/)
- [PR Newswire — Ladders updates eye-tracking study](https://www.prnewswire.com/news-releases/ladders-updates-popular-recruiter-eye-tracking-study-with-new-key-insights-on-how-job-seekers-can-improve-their-resumes-300744217.html)
- [Resume Worded — How to quantify your resume](https://resumeworded.com/how-to-quantify-resume-key-advice)
- [The Interview Guys — Resume summary examples](https://blog.theinterviewguys.com/resume-summary-examples/)
