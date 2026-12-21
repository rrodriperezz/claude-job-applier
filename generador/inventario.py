# -*- coding: utf-8 -*-
"""
Inventario estructurado del candidato: la versión legible por máquina de PERFIL.md.

EJEMPLO: todo lo de acá es de "Alex Ejemplo", una persona inventada. Reemplazalo
con tus datos antes de generar un CV de verdad.

PERFIL.md es el inventario en prosa; este archivo es lo mismo en estructuras que
postular.py puede leer para matchear ofertas y armar CVs.

REGLA CENTRAL: no se inventa nada. Lo que un CV dice tiene que ser verdad.

Que algo no figure acá no lo bloquea: postular.py sólo puede elegir de esta
tabla porque es un script, no porque sea una regla de contenido. Un CV escrito a
mano puede usar cualquier cosa real, esté registrada acá o no.

Al agregar una tecnología nueva acá, sumala también a PERFIL.md.
"""

# ---------------------------------------------------------------- datos fijos
NOMBRE = "Alex Ejemplo"
EMAIL = "alex.ejemplo@example.com"
TELEFONO = "+1 555 0100"
LINKEDIN = "linkedin.com/in/tu-usuario/"
UBICACION_ES = "Montevideo, Uruguay"
UBICACION_EN = "Montevideo, Uruguay"

NIVEL_INGLES = "B2-C1"
IDIOMAS_ES = [("Español", "Nativo"), ("Inglés", f"Avanzado ({NIVEL_INGLES})")]
IDIOMAS_EN = [("Spanish", "Native"), ("English", f"Advanced ({NIVEL_INGLES})")]

ACTIVIDADES_ES = ["Mentor voluntario en un bootcamp de infraestructura"]
ACTIVIDADES_EN = ["Volunteer mentor at an infrastructure bootcamp"]

# Un título en curso se marca siempre "en curso": nunca como obtenido.
FORMACION_ES = [
    "AWS Certified Solutions Architect – Associate (vigente hasta 2027)",
    "Licenciatura en Sistemas – Universidad Ejemplo, en curso",
    "Curso de Kubernetes – plataforma online",
]
FORMACION_EN = [
    "AWS Certified Solutions Architect – Associate (valid through 2027)",
    "BSc in Information Systems – Universidad Ejemplo, in progress",
    "Kubernetes course – online platform",
]

ANIOS_DEVOPS = 4.8          # desde 03/2021; actualizarlo con el tiempo
ANIOS_AWS_PRODUCCION = 2.5  # sólo NubeCo

# Hasta cuántos años pedidos vale la pena postular igual. Por encima, el
# analizador lo marca como filtro duro.
ANIOS_TOPE_POSTULACION = 6


# ---------------------------------------------------------------- tecnologías
# clave: (nivel 1-5, etiqueta_es, etiqueta_en, [alias para detectar en la oferta])
# El nivel sale de PERFIL.md. Los alias se buscan en el texto normalizado de la
# oferta (minúsculas, sin acentos).
TECNOLOGIAS = {
    "aws": (4, "Cloud AWS (EC2, VPC, IAM, ELB, S3)",
               "AWS (EC2, VPC, IAM, ELB, S3, CloudWatch)",
               ["aws", "amazon web services", "ec2", "s3", "vpc"]),
    "terraform": (4, "IaC con Terraform", "Terraform / Infrastructure as Code",
               ["terraform", "iac", "infrastructure as code",
                "infraestructura como codigo"]),
    "ansible": (4, "Ansible: playbooks y roles", "Ansible: playbooks and roles",
               ["ansible", "gestion de configuracion", "configuration management"]),
    "docker": (4, "Docker y contenedores", "Docker & containers",
               ["docker", "contenedor", "container", "containeriz"]),
    "kubernetes": (4, "Kubernetes", "Kubernetes",
               ["kubernetes", "k8s", "openshift", "orquestacion", "orchestration",
                "eks", "gke", "aks"]),
    "jenkins": (3, "Jenkins", "Jenkins", ["jenkins"]),
    "gitlab_ci": (4, "GitLab CI/CD", "GitLab CI/CD", ["gitlab", "gitlab ci"]),
    "github_actions": (4, "GitHub Actions", "GitHub Actions",
               ["github actions", "github"]),
    "cicd": (5, "CI/CD y automatización de despliegues",
               "CI/CD & deployment automation",
               ["ci/cd", "cicd", "ci cd", "integracion continua",
                "continuous integration", "continuous delivery", "pipeline"]),
    "git": (5, "Git y control de versiones", "Git & version control",
               ["git", "control de versiones", "version control"]),
    "observabilidad": (4, "Observabilidad (Prometheus, Grafana, Loki)",
               "Observability (Prometheus, Grafana, Loki)",
               ["observabilidad", "observability", "monitoreo", "monitoring",
                "logging", "alerting", "prometheus", "grafana", "loki", "slo"]),
    "linux": (5, "Linux (Ubuntu, Debian, RHEL)", "Linux (Ubuntu, Debian, RHEL)",
               ["linux", "rhel", "red hat", "ubuntu", "debian", "unix"]),
    "python": (4, "Python", "Python", ["python"]),
    "bash": (5, "Bash y scripting", "Bash & shell scripting",
               ["bash", "shell script", "scripting"]),
    "redes": (3, "Redes (DNS, TCP/IP, balanceo)", "Networking (DNS, TCP/IP, load balancing)",
               ["redes", "networking", "dns", "tcp"]),
    "seguridad": (3, "Seguridad de infraestructura (IAM, secretos)",
               "Infrastructure security (IAM, secrets)",
               ["seguridad", "security", "hardening", "iam", "secretos", "secrets",
                "devsecops"]),
    "troubleshooting": (5, "Troubleshooting e incidentes en producción",
               "Troubleshooting & production incidents",
               ["troubleshooting", "incidente", "incident", "on-call", "guardia",
                "rca"]),
    "sql": (3, "SQL (PostgreSQL)", "SQL (PostgreSQL)",
               ["sql", "postgres", "mysql", "base de datos", "database"]),
    "ia_asistida": (4, "Desarrollo asistido por IA (Claude Code)",
               "AI-assisted development (Claude Code)",
               ["ai-assisted", "ai assisted", "copilot", "claude", "generative ai",
                "ia generativa", "genai"]),
}

# Tecnologías que el candidato NO tiene. Si una oferta las pide, se reportan como
# hueco y nunca entran al CV.
NO_TIENE = {
    "azure": ["azure", "entra id"],
    "gcp": ["gcp", "google cloud"],
    "argocd": ["argocd", "argo cd", "fluxcd"],
    "service mesh": ["istio", "linkerd", "service mesh"],
    "go": ["golang", " go "],
    "datadog": ["datadog"],
}

# Áreas con experiencia limitada: se pueden mencionar pero no destacar.
POCA_EXPERIENCIA = {
    "microservicios": ["microservicio", "microservice", "event-driven"],
    "serverless": ["serverless", "lambda"],
}


# ---------------------------------------------------------------- bullets
# Banco de logros. Cada uno declara qué tecnologías demuestra: el generador elige
# los que más peguen con la oferta. Todo tiene que salir de PERFIL.md.
BULLETS_BANCO = [
    {
        "tec": ["cicd", "gitlab_ci", "git"],
        "es": "Diseñé los pipelines de CI/CD en GitLab CI para 30 servicios y "
              "bajé el tiempo de despliegue de 40 a 8 minutos.",
        "en": "Designed GitLab CI/CD pipelines for 30 services, cutting deploy "
              "time from 40 to 8 minutes.",
    },
    {
        "tec": ["kubernetes", "docker"],
        "es": "Migré 12 aplicaciones de máquinas virtuales a Kubernetes, con "
              "despliegues sin corte de servicio.",
        "en": "Migrated 12 applications from VMs to Kubernetes with zero-downtime "
              "deployments.",
    },
    {
        "tec": ["observabilidad", "troubleshooting"],
        "es": "Implementé el monitoreo con Prometheus y Grafana y las alertas de "
              "guardia; el tiempo medio de detección bajó a menos de 5 minutos.",
        "en": "Implemented Prometheus and Grafana monitoring and on-call alerts, "
              "bringing mean time to detect under 5 minutes.",
    },
    {
        "tec": ["python", "bash", "linux"],
        "es": "Automaticé con Python y Bash tareas operativas manuales que "
              "consumían unas 20 horas por semana del equipo.",
        "en": "Automated manual operational tasks with Python and Bash that took "
              "about 20 hours a week of team time.",
    },
    {
        "tec": ["seguridad", "cicd"],
        "es": "Sumé análisis de seguridad y manejo de secretos a cada pipeline.",
        "en": "Added security scanning and secrets management to every pipeline.",
    },
]

BULLETS_NUBECO = [
    {
        "tec": ["aws", "terraform"],
        "es": "Gestioné la infraestructura AWS de 6 clientes con Terraform "
              "(EC2, VPC, IAM, ELB, S3).",
        "en": "Managed AWS infrastructure for 6 clients with Terraform (EC2, VPC, "
              "IAM, ELB, S3).",
    },
    {
        "tec": ["ansible", "linux"],
        "es": "Administré una flota de 80 servidores Linux con playbooks y roles "
              "de Ansible.",
        "en": "Managed a fleet of 80 Linux servers with Ansible playbooks and roles.",
    },
    {
        "tec": ["troubleshooting", "redes"],
        "es": "Cubrí guardias on-call y resolví incidentes de red y de "
              "disponibilidad en producción.",
        "en": "Covered on-call rotations and resolved network and availability "
              "incidents in production.",
    },
    {
        "tec": ["github_actions", "cicd", "docker"],
        "es": "Construí pipelines con GitHub Actions que publican imágenes Docker "
              "en cada merge.",
        "en": "Built GitHub Actions pipelines that publish Docker images on every "
              "merge.",
    },
]

PUESTOS = [
    {
        "puesto": "DevOps Engineer",
        "empresa_es": "Banco Ejemplo, Montevideo, Híbrido",
        "empresa_en": "Banco Ejemplo, Montevideo, Hybrid",
        "fechas_es": "05/2023 - Actualidad",
        "fechas_en": "05/2023 - Present",
        "bullets": BULLETS_BANCO,
    },
    {
        "puesto": "Cloud Engineer",
        "empresa_es": "NubeCo, Montevideo, Remoto",
        "empresa_en": "NubeCo, Montevideo, Remote",
        "fechas_es": "03/2021 - 04/2023",
        "fechas_en": "03/2021 - 04/2023",
        "bullets": BULLETS_NUBECO,
    },
]


# ---------------------------------------------------------------- filtros duros
# Cosas que ningún CV arregla. El analizador las marca aparte del puntaje.
FILTROS_UBICACION = [
    ("presencial en India", ["noida", "bangalore", "bengaluru", "hyderabad", "pune"]),
    ("presencial en España", ["madrid", "barcelona"]),
    ("presencial en EE.UU.", ["new york", "san francisco", "seattle", "austin, tx"]),
]

# Ubicaciones que juegan a favor desde donde vive el candidato.
UBICACION_BUENA = ["remote", "remoto", "latam", "latin america", "america latina",
                   "uruguay", "worldwide", "anywhere"]

# País declarado del puesto. No bloquea, pero suele implicar autorización
# laboral local, así que se avisa.
PAISES_LEJANOS = {
    "EE.UU.": ["united states", "usa", "u.s.", "estados unidos"],
    "Canadá": ["canada"],
    "Reino Unido": ["united kingdom", "uk,"],
}

# Tipo de rol según el título. Un Data Engineer que menciona AWS y Python no es
# un buen match aunque comparta tecnologías.
ROL_PROPIO = ["devops", "sre", "site reliability", "platform engineer",
              "cloud engineer", "infrastructure engineer", "ingeniero devops",
              "ingeniero de infraestructura"]

ROL_AJENO = ["data engineer", "full stack", "fullstack", "frontend", "front-end",
             "backend developer", "software engineer", "ml engineer",
             "data scientist", "qa engineer"]

# Pedidos de inglés que bloquean (nativo o C2) y los que sólo merecen un aviso.
FILTRO_INGLES = ["ingles nativo", "native english", "english c2", "bilingual english"]
FILTRO_INGLES_AVISO = ["ingles c1", "english c1", "c1 excluyente", "c1 level"]
