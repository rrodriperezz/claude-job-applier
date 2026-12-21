# -*- coding: utf-8 -*-
"""
Base CV in English. EXAMPLE: "Alex Ejemplo" is a made-up person.

Each CV written for a job posting inherits from here and overrides the headline,
profile and skills (see POSTULAR.md, "Armar el CV"):

    from datos_base_en import EXPERIENCIA, FORMACION, CONTACTO, NOMBRE, ETIQUETAS

Se renderiza con:  python build_cv.py datos_base_en --ats
"""

ARCHIVO_SALIDA = "AlexEjemploCV-Base-EN.pdf"
ARCHIVO_SALIDA_ATS = "AlexEjemplo-CV-DevOps-EN.pdf"
ESCALA_ATS = 1.0

ETIQUETAS = {
    "competencias": "Skills",
    "idiomas": "Languages",
    "actividades": "Activities",
    "experiencia": "Professional Experience",
    "formacion": "Education &amp; Certifications",
    "perfil": "Profile",
    "competencias_ats": "Technical Skills",
}

NOMBRE = "Alex Ejemplo"
TITULAR = "DevOps Engineer · AWS · Terraform · Kubernetes · CI/CD"

CONTACTO = [
    "alex.ejemplo@example.com",
    "+1 555 0100",
    "linkedin.com/in/tu-usuario/",
    "Montevideo, Uruguay · Remote",
]

PERFIL = (
    "DevOps engineer with <b>4+ years</b> running production infrastructure in "
    "banking and cloud consulting. At Banco Ejemplo I designed the <b>GitLab CI/CD "
    "platform for 30 services</b> and cut deploy time from 40 to 8 minutes. "
    "Previously managed <b>AWS infrastructure for 6 clients</b> with Terraform and "
    "Ansible. <b>AWS Certified Solutions Architect – Associate</b>."
)

COMPETENCIAS = [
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

IDIOMAS = [("Spanish", "Native"), ("English", "Advanced (B2-C1)")]
ACTIVIDADES = []

EXPERIENCIA = [
    {
        "puesto": "DevOps Engineer",
        "empresa": "Banco Ejemplo",
        "ubicacion": "Montevideo, Uruguay · Hybrid",
        "fechas": "05/2023 – Present",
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
        "puesto": "Cloud Engineer",
        "empresa": "NubeCo",
        "ubicacion": "Montevideo, Uruguay · Remote",
        "fechas": "03/2021 – 04/2023",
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

FORMACION = [
    "<b>AWS Certified Solutions Architect – Associate</b> (valid through 2027)",
    "BSc in Information Systems – Universidad Ejemplo, in progress",
]
