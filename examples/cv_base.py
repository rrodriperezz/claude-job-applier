# -*- coding: utf-8 -*-
"""
Base CV. EXAMPLE: "Alex Example" is a made-up person; the onboarding writes
yours to me/cv_base.py.

Every CV written for a posting inherits from here and overrides the headline,
summary and skills (see APPLYING.md, "Writing the CV"):

    from cv_base import CONTACT, EDUCATION, EXPERIENCE, LANGUAGES, NAME

Render with:  python generator/build_cv.py cv_base --ats
"""

OUTPUT_FILE = "AlexExampleCV-Base.pdf"
OUTPUT_FILE_ATS = "AlexExample-CV-DevOps.pdf"
ATS_SCALE = 1.0

NAME = "Alex Example"
HEADLINE = "DevOps Engineer · AWS · Terraform · Kubernetes · CI/CD"

CONTACT = [
    "alex.example@example.com",
    "+1 555 0100",
    "linkedin.com/in/your-username/",
    "Montevideo, Uruguay · Remote",
]

SUMMARY = (
    "DevOps engineer with <b>4+ years</b> running production infrastructure in "
    "banking and cloud consulting. At Example Bank I designed the <b>GitLab CI/CD "
    "platform for 30 services</b> and cut deploy time from 40 to 8 minutes. "
    "Previously managed <b>AWS infrastructure for 6 clients</b> with Terraform and "
    "Ansible. <b>AWS Certified Solutions Architect – Associate</b>."
)

SKILLS = [
    ("AWS", 4),
    ("Terraform", 4),
    ("Kubernetes", 4),
    ("Docker", 4),
    ("CI/CD", 5),
    ("GitLab CI", 4),
    ("GitHub Actions", 4),
    ("Ansible", 4),
    ("Prometheus &amp; Grafana", 4),
    ("Linux", 5),
    ("Python", 4),
    ("Bash", 5),
    ("Incident response &amp; RCA", 5),
]

LANGUAGES = [("Spanish", "Native"), ("English", "Advanced (B2-C1)")]
ACTIVITIES = []

EXPERIENCE = [
    {
        "title": "DevOps Engineer",
        "company": "Example Bank",
        "location": "Montevideo, Uruguay · Hybrid",
        "dates": "05/2023 – Present",
        "bullets": [
            "Designed <b>GitLab CI/CD pipelines for 30 services</b>, cutting deploy "
            "time from 40 to 8 minutes.",
            "Migrated 12 applications from VMs to <b>Kubernetes</b> with "
            "zero-downtime deployments.",
            "Implemented <b>Prometheus and Grafana</b> monitoring and on-call "
            "alerts, bringing mean time to detect under 5 minutes.",
            "Automated manual operational tasks with Python and Bash that took "
            "about <b>20 hours a week</b> of team time.",
            "Added security scanning and secrets management to every pipeline.",
        ],
    },
    {
        "title": "Cloud Engineer",
        "company": "CloudCo",
        "location": "Montevideo, Uruguay · Remote",
        "dates": "03/2021 – 04/2023",
        "bullets": [
            "Managed <b>AWS infrastructure for 6 clients</b> with Terraform (EC2, "
            "VPC, IAM, ELB, S3).",
            "Managed a fleet of <b>80 Linux servers</b> with Ansible playbooks and "
            "roles.",
            "Covered on-call rotations and resolved network and availability "
            "incidents in production.",
            "Built GitHub Actions pipelines that publish Docker images on every "
            "merge.",
        ],
    },
]

EDUCATION = [
    "<b>AWS Certified Solutions Architect – Associate</b> (valid through 2027)",
    "BSc in Information Systems – Example University, in progress",
]
