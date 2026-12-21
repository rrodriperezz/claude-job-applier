# -*- coding: utf-8 -*-
"""
CV para Site Reliability Engineer — Acme Cloud (LATAM, remoto). ESCRITO A MANO.
EJEMPLO: el aviso y la empresa son inventados. Así queda un CV por postulación.

Aviso en ../ofertas/ofertas/ejemplo_acme_sre.txt
Se renderiza con:  python build_cv.py datos_ejemplo_acme_sre --ats

- Base: datos_base_en.py.
- Titular: espeja el título del aviso.
- Competencias: en el orden de los requisitos del aviso.
- El bullet de monitoreo pasa primero: el aviso habla de SLOs antes que de CI/CD.

Fuera a propósito: Go y Datadog (los pide y el candidato no los usó). Se anotan
como huecos y no se nombran.

Enviado el 2026-01-15 por Greenhouse, con el PDF como AlexEjemplo-DevOps-CV.pdf.
Respuestas: pretensión USD 4.000/mes (aviso en inglés), inglés B2-C1.
"""

import copy

from datos_base_en import CONTACTO, ETIQUETAS, EXPERIENCIA as _EXP_BASE, FORMACION, NOMBRE

ARCHIVO_SALIDA = "AlexEjemploCV-SRE-Acme.pdf"
ARCHIVO_SALIDA_ATS = "AlexEjemplo-CV-SRE-Acme.pdf"
ESCALA_ATS = 1.0

TITULAR = "Site Reliability Engineer · Kubernetes · Prometheus · AWS · Terraform"

PERFIL = (
    "Site reliability engineer with <b>4+ years</b> keeping production systems "
    "up in banking and cloud consulting. Brought <b>mean time to detect under 5 "
    "minutes</b> with Prometheus and Grafana alerting, and migrated 12 "
    "applications to Kubernetes with zero downtime. Managed <b>AWS for 6 "
    "clients</b> with Terraform. <b>AWS Certified Solutions Architect – Associate</b>."
)

COMPETENCIAS = [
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

IDIOMAS = [("Spanish", "Native"), ("English", "Advanced (B2-C1)")]
ACTIVIDADES = []

EXPERIENCIA = copy.deepcopy(_EXP_BASE)
b = EXPERIENCIA[0]["bullets"]
b.insert(0, b.pop(2))
