# claude-job-applier

**English summary.** A [Claude Code](https://claude.com/claude-code) skill that
applies to jobs end to end: it finds postings (LinkedIn, public ATS APIs,
Hacker News "Who is hiring?", recruiter posts), writes a one-page CV tailored to
each posting with a small Python/ReportLab generator, fills the application form
in your own Chrome through Claude in Chrome, submits it, and logs everything.
It never invents experience: verifiable facts stay as they are. Docs and code
are in Spanish. All personal data in the repo belongs to a made-up person
(Alex Ejemplo): replace it with yours.

---

Una skill de Claude Code que postula a empleos de punta a punta:

1. **Busca avisos** en LinkedIn, en las APIs públicas de Greenhouse, Ashby, Lever
   y Workable de 334 empresas, en el hilo mensual "Who is hiring?" de Hacker News
   y en los posts de reclutadores.
2. **Lee cada aviso** y lo descarta si es de otro rol o exige vivir en otro país.
3. **Escribe un CV de una página para ese aviso**: el titular repite el título
   del puesto y las competencias van en el orden de los requisitos.
4. **Completa el formulario** en tu Chrome (Solicitud sencilla de LinkedIn,
   Greenhouse, Ashby, Lever, Workable, Recruitee, SmartRecruiters…) y lo envía.
5. **Registra** cada aviso leído y te deja un resumen: qué se envió, qué quedó
   esperando un paso tuyo y por qué.

La usé en noviembre de 2026 para más de 100 postulaciones en nueve días, como
DevOps desde Uruguay.

![CV de ejemplo generado para un aviso de SRE](docs/ejemplo-cv.png)

## Qué no hace

- **No inventa.** Lo que el aviso pide y no tenés queda afuera y se anota como
  hueco. El encuadre es favorable, pero el título, las certificaciones, los
  empleos, las herramientas, la visa y los años totales se dejan como son (ver
  "Cuánto inflar" en [`POSTULAR.md`](POSTULAR.md)).
- **No crea cuentas, no resuelve captchas ni graba videos.** Esos avisos se
  descartan o quedan con la pestaña abierta para vos.
- **No manda mensajes privados ni comenta en LinkedIn.** Los posts que piden eso
  se guardan con un mensaje sugerido para que los escribas a mano.

## Requisitos

- [Claude Code](https://claude.com/claude-code) con la extensión
  **Claude in Chrome**, y tu sesión de LinkedIn abierta en ese Chrome.
- Python 3.11 o más nuevo y [uv](https://docs.astral.sh/uv/).
- Opcional: el conector de Gmail en Claude, para los avisos que piden el CV por mail
  y para leer las respuestas.

## Instalación

```bash
git clone https://github.com/rrodriperezz/claude-job-applier.git
cd claude-job-applier
uv venv .venv && uv pip install --python .venv/bin/python -r requirements.txt   # Windows: .venv/Scripts/python

# La skill, con la ruta del repo adentro
mkdir -p ~/.claude/skills/postular-linkedin
sed "s#<REPO>#$(pwd)#g" skill/postular-linkedin/SKILL.md > ~/.claude/skills/postular-linkedin/SKILL.md
```

Probá el generador con el perfil de ejemplo:

```bash
cd generador
../.venv/bin/python build_cv.py datos_ejemplo_acme_sre --ats
../.venv/bin/python postular.py ../ofertas/ofertas/ejemplo_acme_sre.txt --solo-analisis
```

## Ponerle tus datos

Todo lo personal del repo es de **Alex Ejemplo**, una persona inventada. Antes de
la primera postulación, reemplazá:

| Archivo | Qué tiene |
|---|---|
| [`PERFIL.md`](PERFIL.md) | Tu inventario: experiencia, logros con números, tecnologías con nivel, lo que no tenés. Es la fuente de verdad. |
| [`generador/inventario.py`](generador/inventario.py) | Lo mismo, en estructuras que lee `postular.py`. |
| `generador/datos_base_en.py`, `datos_base_es.py` | Tus CV base en inglés y en español. Cada CV por aviso hereda de acá. |
| [`POSTULAR.md`](POSTULAR.md), "Sueldo" y "Datos fijos" | Tu pretensión y lo que se escribe en todos los formularios. |
| [`POSTULAR.md`](POSTULAR.md), "Buscar avisos" | La búsqueda de LinkedIn: palabras y países. |
| `ofertas/tableros/empresas.json` | Las empresas cuyos tableros se revisan (hoy, tecnológicas que contratan en LATAM). |

Si tu rol no es DevOps, cambiá también los filtros de rol en
`ofertas/tableros/vigilar.py`, `hn.py` e `inventario.py` (`ROL_PROPIO`).

## Uso

En Claude Code, dentro del repo:

- Pegá uno o varios links de `linkedin.com/jobs`: postula a esos.
- **"buscá y postulá"**: recorre todas las fuentes y postula a lo que encaje.
- **"buscá y postulá por 1 hora"**: lo mismo, de corrido, hasta cumplir la hora.

LinkedIn restringe las cuentas que postulan mucho en forma automática: la skill se
frena en 10 a 15 Solicitudes sencillas por día. Los sitios externos no cuentan
para ese tope.

## Cómo está armado

| Carpeta o archivo | Qué es |
|---|---|
| `skill/postular-linkedin/SKILL.md` | Los pasos que sigue Claude. |
| [`POSTULAR.md`](POSTULAR.md) | Las reglas: encuadre, sueldo, formularios y las trampas de cada plataforma. |
| [`RECLUTAMIENTO.md`](RECLUTAMIENTO.md) | Cómo lee un reclutador (el estudio de eye-tracking de Ladders) y qué se hace con eso en el CV. |
| [`MERCADO.md`](MERCADO.md) | Qué piden 250 avisos de DevOps, SRE y Cloud. |
| `generador/build_cv.py` | El PDF con ReportLab: tres diseños sobre el mismo archivo de datos. |
| `generador/postular.py` | Analiza un aviso: tecnologías que cubrís, huecos, filtros duros y un CV generado. |
| `ofertas/tableros/` | `vigilar.py` (APIs de los tableros) y `hn.py` (Hacker News). Sólo biblioteca estándar. |
| `ofertas/linkedin/` | Los scripts que se pegan en Chrome para leer búsquedas y posts, y el registro de avisos vistos. |

## Licencia

MIT.
