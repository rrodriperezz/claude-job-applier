# -*- coding: utf-8 -*-
"""
Structured inventory of the candidate: the machine-readable version of PROFILE.md.

EXAMPLE: everything here belongs to "Alex Example", a made-up person. The
onboarding writes your own version to me/inventory.py.

PROFILE.md is the inventory in prose; this file holds the same facts in
structures that analyze.py can match against postings.

CORE RULE: nothing is invented. What a CV says has to be true.

Something missing here does not block it: analyze.py can only pick from this
file because it is a script, not because of a content rule. A CV written by
hand can use anything real.

When you add a technology here, add it to PROFILE.md too.
"""

# ---------------------------------------------------------------- fixed data
NAME = "Alex Example"
EMAIL = "alex.example@example.com"
PHONE = "+1 555 0100"
LINKEDIN = "linkedin.com/in/your-username/"
LOCATION = "Montevideo, Uruguay · Remote"

ENGLISH_LEVEL = "B2-C1"
LANGUAGES = [("Spanish", "Native"), ("English", f"Advanced ({ENGLISH_LEVEL})")]
ACTIVITIES = []

# A degree in progress always says "in progress": never present it as completed.
EDUCATION = [
    "<b>AWS Certified Solutions Architect – Associate</b> (valid through 2027)",
    "BSc in Information Systems – Example University, in progress",
]

YEARS_IN_ROLE = 4.8          # since 03/2021; update it as time goes by

# Up to how many years asked it is still worth applying. Above that, the
# analyzer flags the posting as a hard filter.
MAX_YEARS_TO_APPLY = 6

# Used by analyze.py in every generated CV. Hand-written CVs write their own.
SUMMARY = (
    "DevOps engineer with <b>4+ years</b> running production infrastructure in "
    "banking and cloud consulting. Designed the <b>GitLab CI/CD platform for 30 "
    "services</b> and cut deploy time from 40 to 8 minutes. Previously managed "
    "<b>AWS infrastructure for 6 clients</b> with Terraform and Ansible. "
    "<b>AWS Certified Solutions Architect – Associate</b>."
)


# ---------------------------------------------------------------- technologies
# key: (level 1-5, label printed in the CV, [aliases detected in the posting])
# The level comes from PROFILE.md. Aliases are matched against the normalized
# posting (lowercase, no accents).
TECHNOLOGIES = {
    "aws": (4, "AWS (EC2, VPC, IAM, ELB, S3, CloudWatch)",
            ["aws", "amazon web services", "ec2", "s3", "vpc"]),
    "terraform": (4, "Terraform / Infrastructure as Code",
                  ["terraform", "iac", "infrastructure as code"]),
    "ansible": (4, "Ansible", ["ansible", "configuration management"]),
    "docker": (4, "Docker", ["docker", "container", "containeriz"]),
    "kubernetes": (4, "Kubernetes",
                   ["kubernetes", "k8s", "openshift", "orchestration", "eks", "gke", "aks"]),
    "jenkins": (3, "Jenkins", ["jenkins"]),
    "gitlab_ci": (4, "GitLab CI", ["gitlab", "gitlab ci"]),
    "github_actions": (4, "GitHub Actions", ["github actions", "github"]),
    "cicd": (5, "CI/CD", ["ci/cd", "cicd", "continuous integration",
                          "continuous delivery", "pipeline"]),
    "git": (5, "Git", ["git", "version control"]),
    "observability": (4, "Prometheus &amp; Grafana",
                      ["observability", "monitoring", "logging", "alerting",
                       "prometheus", "grafana", "loki", "slo"]),
    "linux": (5, "Linux", ["linux", "rhel", "red hat", "ubuntu", "debian", "unix"]),
    "python": (4, "Python", ["python"]),
    "bash": (5, "Bash", ["bash", "shell script", "scripting"]),
    "networking": (3, "Networking (DNS, TCP/IP, load balancing)",
                   ["networking", "dns", "tcp", "load balanc"]),
    "security": (3, "Infrastructure security (IAM, secrets)",
                 ["security", "hardening", "iam", "secrets", "devsecops"]),
    "incidents": (5, "Incident response &amp; RCA",
                  ["troubleshooting", "incident", "on-call", "postmortem", "rca"]),
    "sql": (3, "SQL (PostgreSQL)", ["sql", "postgres", "mysql", "database"]),
    "ai_assisted": (4, "AI-assisted engineering (Claude Code)",
                    ["ai-assisted", "ai assisted", "copilot", "claude",
                     "generative ai", "genai"]),
}

# The usual strengths, used to top up a CV when the posting mentions little.
DEFAULT_SKILLS = ["aws", "terraform", "kubernetes", "docker", "cicd", "linux",
                  "python", "incidents"]

# Technologies the candidate does NOT have. If a posting asks for them they are
# reported as gaps and NEVER go into the CV.
MISSING = {
    "azure": ["azure", "entra id"],
    "gcp": ["gcp", "google cloud"],
    "argocd": ["argocd", "argo cd", "fluxcd"],
    "service mesh": ["istio", "linkerd", "service mesh"],
    "go": ["golang", " go "],
    "datadog": ["datadog"],
}

# Areas with limited experience: they can be mentioned, not highlighted.
LIMITED = {
    "microservices": ["microservice", "event-driven"],
    "serverless": ["serverless", "lambda"],
}


# ---------------------------------------------------------------- jobs and bullets
# Bank of achievements per job. Each bullet declares which technologies it
# proves; analyze.py picks the ones that best match the posting.
JOBS = [
    {
        "title": "DevOps Engineer",
        "company": "Example Bank",
        "location": "Montevideo, Uruguay · Hybrid",
        "dates": "05/2023 – Present",
        "bullets": [
            {"tech": ["cicd", "gitlab_ci", "git"],
             "text": "Designed <b>GitLab CI/CD pipelines for 30 services</b>, cutting "
                     "deploy time from 40 to 8 minutes."},
            {"tech": ["kubernetes", "docker"],
             "text": "Migrated 12 applications from VMs to <b>Kubernetes</b> with "
                     "zero-downtime deployments."},
            {"tech": ["observability", "incidents"],
             "text": "Implemented <b>Prometheus and Grafana</b> monitoring and on-call "
                     "alerts, bringing mean time to detect under 5 minutes."},
            {"tech": ["python", "bash", "linux"],
             "text": "Automated manual operational tasks with Python and Bash that took "
                     "about <b>20 hours a week</b> of team time."},
            {"tech": ["security", "cicd"],
             "text": "Added security scanning and secrets management to every pipeline."},
        ],
    },
    {
        "title": "Cloud Engineer",
        "company": "CloudCo",
        "location": "Montevideo, Uruguay · Remote",
        "dates": "03/2021 – 04/2023",
        "bullets": [
            {"tech": ["aws", "terraform"],
             "text": "Managed <b>AWS infrastructure for 6 clients</b> with Terraform "
                     "(EC2, VPC, IAM, ELB, S3)."},
            {"tech": ["ansible", "linux"],
             "text": "Managed a fleet of <b>80 Linux servers</b> with Ansible playbooks "
                     "and roles."},
            {"tech": ["incidents", "networking"],
             "text": "Covered on-call rotations and resolved network and availability "
                     "incidents in production."},
            {"tech": ["github_actions", "cicd", "docker"],
             "text": "Built GitHub Actions pipelines that publish Docker images on "
                     "every merge."},
        ],
    },
]


# ---------------------------------------------------------------- hard filters
# Things no CV fixes. The analyzer reports them apart from the score.
LOCATION_BLOCKERS = [
    ("on-site in India", ["noida", "bangalore", "bengaluru", "hyderabad", "pune"]),
    ("on-site in Spain", ["madrid", "barcelona"]),
    ("on-site in the US", ["new york", "san francisco", "seattle", "austin, tx"]),
]

# Locations that work from where the candidate lives.
GOOD_LOCATIONS = ["remote", "remoto", "latam", "latin america", "america latina",
                  "uruguay", "worldwide", "anywhere"]

# Declared country of the job. Does not block, but usually means local work
# authorization, so it gets a note.
FAR_COUNTRIES = {
    "the US": ["united states", "usa", "u.s."],
    "Canada": ["canada"],
    "the UK": ["united kingdom", "uk,"],
}

# Role type by title. A Data Engineer posting that mentions AWS and Python is
# not a good match even if it shares technologies.
OWN_ROLES = ["devops", "sre", "site reliability", "platform engineer",
             "cloud engineer", "infrastructure engineer"]
OTHER_ROLES = ["data engineer", "full stack", "fullstack", "frontend", "front-end",
               "backend developer", "software engineer", "ml engineer",
               "data scientist", "qa engineer"]

# English requirements that block (native or C2) and the ones that only get a note.
ENGLISH_BLOCKERS = ["native english", "english c2", "bilingual english", "ingles nativo"]
ENGLISH_WARNINGS = ["english c1", "c1 level", "ingles c1", "c1 excluyente"]
