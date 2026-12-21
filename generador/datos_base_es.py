# -*- coding: utf-8 -*-
"""
CV base en español. EJEMPLO: "Alex Ejemplo" es una persona inventada.

Cada CV escrito para un aviso hereda de acá y pisa titular, perfil y
competencias (ver POSTULAR.md, "Armar el CV"):

    from datos_base_es import EXPERIENCIA, FORMACION, CONTACTO, NOMBRE

Se renderiza con:  python build_cv.py datos_base_es --ats
"""

ARCHIVO_SALIDA = "AlexEjemploCV-Base-ES.pdf"
ARCHIVO_SALIDA_ATS = "AlexEjemplo-CV-DevOps-ES.pdf"
ESCALA_ATS = 1.0

NOMBRE = "Alex Ejemplo"
TITULAR = "Ingeniero DevOps · AWS · Terraform · Kubernetes · CI/CD"

CONTACTO = [
    "alex.ejemplo@example.com",
    "+1 555 0100",
    "linkedin.com/in/tu-usuario/",
    "Montevideo, Uruguay · Remoto",
]

PERFIL = (
    "Ingeniero DevOps con <b>4+ años</b> operando infraestructura productiva en "
    "banca y consultoría cloud. En Banco Ejemplo diseñé la <b>plataforma de CI/CD "
    "en GitLab para 30 servicios</b> y bajé el despliegue de 40 a 8 minutos. Antes "
    "gestioné la <b>infraestructura AWS de 6 clientes</b> con Terraform y Ansible. "
    "<b>AWS Certified Solutions Architect – Associate</b>."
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
    ("Prometheus y Grafana", 4),
    ("Linux", 5),
    ("Python", 4),
    ("Bash", 5),
    ("Incidentes y análisis de causa raíz", 5),
]

IDIOMAS = [("Español", "Nativo"), ("Inglés", "Avanzado (B2-C1)")]
ACTIVIDADES = []

EXPERIENCIA = [
    {
        "puesto": "Ingeniero DevOps",
        "empresa": "Banco Ejemplo",
        "ubicacion": "Montevideo, Uruguay · Híbrido",
        "fechas": "05/2023 – Actualidad",
        "bullets": [
            "Diseñé los <b>pipelines de CI/CD en GitLab para 30 servicios</b> y "
            "bajé el despliegue de 40 a 8 minutos.",
            "Migré 12 aplicaciones de máquinas virtuales a <b>Kubernetes</b>, sin "
            "corte de servicio.",
            "Implementé el monitoreo con <b>Prometheus y Grafana</b> y las alertas "
            "de guardia; la detección bajó a menos de 5 minutos.",
            "Automaticé con Python y Bash tareas manuales que consumían unas "
            "<b>20 horas por semana</b> del equipo.",
            "Sumé análisis de seguridad y manejo de secretos a cada pipeline.",
        ],
    },
    {
        "puesto": "Cloud Engineer",
        "empresa": "NubeCo",
        "ubicacion": "Montevideo, Uruguay · Remoto",
        "fechas": "03/2021 – 04/2023",
        "bullets": [
            "Gestioné la <b>infraestructura AWS de 6 clientes</b> con Terraform "
            "(EC2, VPC, IAM, ELB, S3).",
            "Administré una flota de <b>80 servidores Linux</b> con playbooks y "
            "roles de Ansible.",
            "Cubrí guardias on-call y resolví incidentes de red y de "
            "disponibilidad en producción.",
            "Construí pipelines con GitHub Actions que publican imágenes Docker en "
            "cada merge.",
        ],
    },
]

FORMACION = [
    "<b>AWS Certified Solutions Architect – Associate</b> (vigente hasta 2027)",
    "Licenciatura en Sistemas – Universidad Ejemplo, en curso",
]
