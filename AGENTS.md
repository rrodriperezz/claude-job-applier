# AGENTS.md

Guía para Codex y otros agentes en este repo (igual que CLAUDE.md). Documentación y comentarios
en español.

## Qué es esto

Un sistema para postular a empleos con un CV distinto por aviso. Un solo diseño de
PDF, muchos contenidos. El valor está en las reglas de contenido, no en el código.

Cuatro archivos de criterio, y cuál manda en qué:

| Archivo | Responde |
|---|---|
| `PERFIL.md` | **Qué** se puede decir: inventario y honestidad. Manda sobre los otros. |
| `RECLUTAMIENTO.md` | **Cómo** se dice: eye-tracking, layout, verbos, números. |
| `MERCADO.md` | **En qué orden**: frecuencia de demanda medida sobre 250 avisos. |
| `POSTULAR.md` | **Cómo se postula**: encuadre, sueldo, formularios, cada plataforma. |

**Regla que gobierna todo: nada entra a un CV si no es verdad.** Si un aviso pide
algo que el candidato no tiene, se reporta como hueco y se omite. El encuadre
favorable de `POSTULAR.md` ("Cuánto inflar") nunca toca hechos verificables.

`PERFIL.md` e `inventario.py` son referencia, no un filtro: que algo no figure ahí
no lo bloquea si el candidato confirma en la conversación que es real.

**Los datos de este repo son de ejemplo** (Alex Ejemplo, una persona inventada).
Quien lo clona los reemplaza con los suyos en `PERFIL.md`, `generador/inventario.py`,
`generador/datos_base_*.py` y las tablas "Sueldo" y "Datos fijos" de `POSTULAR.md`.

## Entorno

`.venv` en la raíz con `uv`, versiones en `requirements.txt` (`reportlab`;
`pypdfium2` sólo para pasar el PDF a PNG y mirarlo):

```bash
uv venv .venv && uv pip install --python .venv/bin/python -r requirements.txt
```

En Windows el intérprete es `.venv/Scripts/python`.

Fuente: `build_cv.py` busca Segoe UI en `generador/fuentes/` y en la carpeta de
fuentes de Windows; si no está, usa DejaVu Sans (Linux) o Helvetica. Cambiar de
fuente cambia las métricas: el chequeo de "entra en una página" vale para la
fuente con la que se generó. `generador/fuentes/` no se versiona.

No hay tests ni linter. La verificación es visual: abrir el PDF generado.

## Comandos

Desde `generador/` (las rutas de ofertas son relativas al cwd), con el Python del
venv:

```bash
python build_cv.py                          # usa datos.py
python build_cv.py datos_base_en --ats      # un datos_*.py puntual, una columna
python build_cv.py datos_base_en --pro      # variante sobria de una columna
python build_cv.py --todos                  # regenera todos los datos*.py (dos columnas)
python postular.py ../ofertas/ofertas/ejemplo_acme_sre.txt                 # analiza + genera datos_*.py + PDF
python postular.py ../ofertas/ofertas/ejemplo_acme_sre.txt --solo-analisis # sólo el informe
python postular.py --lote ../ofertas/ofertas/                              # ranking de una carpeta
```

Cuando el contenido no entra en una página, `build_cv.py` sale con código 1 en el
layout de dos columnas y en `--pro`. **`--ats` no**: sólo imprime `AVISO: el CV
ocupa N paginas` y sale con 0, así que hay que leer la salida. Con `--ats` la
solución habitual es bajar `ESCALA_ATS`. Un archivo de datos que no existe sale
con código 2.

## Arquitectura

| Archivo | Rol |
|---|---|
| `generador/build_cv.py` | Sólo diseño. Tres renderizadores sobre el mismo archivo de datos: `construir()` (dos columnas, foto, estrellas), `construir_ats()` (una columna; **el de trabajo**) y `construir_pro()` (una columna sobria). |
| `generador/datos_*.py` | Lo único que se edita por postulación: `TITULAR`, `PERFIL`, `COMPETENCIAS`, `EXPERIENCIA`, `FORMACION`… |
| `generador/inventario.py` | `PERFIL.md` en estructuras que lee `postular.py`: tecnologías con nivel y alias, banco de bullets, huecos y filtros duros. |
| `generador/postular.py` | Analizador: ordena las tecnologías por la posición en que aparecen en el aviso, elige bullets y genera un `datos_<slug>.py`. **Pisa ese archivo sin preguntar**: usar `--slug`. |
| `ofertas/tableros/vigilar.py` | Lee las APIs públicas de Greenhouse, Ashby, Lever y Workable de `empresas.json` y lista los puestos nuevos del rol. |
| `ofertas/tableros/hn.py` | Filtra el hilo mensual "Who is hiring?" de Hacker News. |
| `ofertas/linkedin/*.js` | Se pegan en `javascript_tool` de Claude in Chrome para leer búsquedas de empleos y de posts. |
| `ofertas/linkedin/vistos.jsonl` | Registro de todo aviso leído (enviado, pendiente o descartado). |
| `ofertas/linkedin/contactos.py` | Base SQLite de posts que piden mensaje privado; fuera de git. |
| `skill/postular-linkedin/SKILL.md` | La skill de Claude Code que orquesta todo. |

**Al agregar una tecnología hay que tocar `PERFIL.md` y `inventario.py`.**

### Convención de los `datos_*.py`

- **Generados** por `postular.py`: docstring que arranca con `GENERADO por
  postular.py — revisar antes de mandar`.
- **Escritos a mano**: docstring con el aviso, los huecos frente a `PERFIL.md` y,
  después del envío, la línea "Enviado el …". Ese registro explica por qué un CV
  dice lo que dice: al editar uno, actualizar el docstring, no borrarlo.

El texto pasa por el parser de `Paragraph` de reportlab: lleva `&amp;` en vez de
`&`, y acepta `<b>` e `<i>`.

## Detalles que muerden

- **Los PDFs se escriben en `generador/`**: `ARCHIVO_SALIDA` es un nombre pelado.
- `--todos` pisa los PDFs: probar con un archivo puntual.
- La primera línea del `.txt` de un aviso tiene que ser el título del puesto:
  `postular.py` la usa sola para el encaje de rol.
- `ANIOS_DEVOPS` en `inventario.py` envejece solo: actualizarlo con el tiempo.
