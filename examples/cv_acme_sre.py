# -*- coding: utf-8 -*-
"""
CV for Site Reliability Engineer — Acme Cloud (LATAM, remote). WRITTEN BY HAND.
EXAMPLE: the posting and the company are made up. This is what one CV per
application looks like; yours go to me/cvs/.

Posting: examples/postings/acme_sre.txt
Render with:  python generator/build_cv.py cv_acme_sre --ats

- Base: cv_base.py.
- Headline: mirrors the job title.
- Skills: in the order of the posting's requirements.
- The monitoring bullet goes first: the posting talks about SLOs before CI/CD.

Left out on purpose: Go and Datadog (asked for, never used). Logged as gaps,
not named in the CV.

Sent on 2026-01-15 through Greenhouse, as AlexExample-DevOps-CV.pdf.
Answers: salary USD 4,000/month (posting in English), English B2-C1.
"""

import copy

from cv_base import CONTACT, EDUCATION, EXPERIENCE as _BASE_EXPERIENCE, LANGUAGES, NAME

OUTPUT_FILE = "AlexExampleCV-SRE-Acme.pdf"
OUTPUT_FILE_ATS = "AlexExample-CV-SRE-Acme.pdf"
ATS_SCALE = 1.0

HEADLINE = "Site Reliability Engineer · Kubernetes · Prometheus · AWS · Terraform"

SUMMARY = (
    "Site reliability engineer with <b>4+ years</b> keeping production systems "
    "up in banking and cloud consulting. Brought <b>mean time to detect under 5 "
    "minutes</b> with Prometheus and Grafana alerting, and migrated 12 "
    "applications to Kubernetes with zero downtime. Managed <b>AWS for 6 "
    "clients</b> with Terraform. <b>AWS Certified Solutions Architect – Associate</b>."
)

SKILLS = [
    ("Kubernetes", 4),
    ("Prometheus &amp; Grafana", 4),
    ("SLOs &amp; alerting", 4),
    ("Incident response &amp; RCA", 5),
    ("AWS", 4),
    ("Terraform", 4),
    ("Linux", 5),
    ("Python", 4),
    ("Bash", 5),
    ("CI/CD", 5),
    ("Docker", 4),
]

ACTIVITIES = []

EXPERIENCE = copy.deepcopy(_BASE_EXPERIENCE)
bullets = EXPERIENCE[0]["bullets"]
bullets.insert(0, bullets.pop(2))
