---
name: postular-linkedin
description: Postula al usuario a avisos de empleo de LinkedIn de punta a punta con Claude in Chrome: lee el aviso, arma un CV a medida en <REPO>, completa el formulario (Solicitud sencilla o sitio externo) y lo envía sin pedir confirmación. Usar cuando el usuario pega uno o varios links de linkedin.com/jobs, pide "postulá/aplicá a este puesto", o pide buscar avisos y postular sin pasar links ("buscá y postulá", "la tanda de hoy", "buscá y postulá por 1 hora"), o pide buscar en publicaciones/posts.
---

# Postular desde links de LinkedIn

`<REPO>` es la carpeta donde se clonó el repo de esta skill. Si en este archivo todavía
dice `<REPO>` literal, preguntar dónde está antes de seguir.

Las reglas (cuánto inflar, sueldo, nombre del PDF, datos fijos, cada plataforma,
trampas) están en **`<REPO>/POSTULAR.md`**. Es la única fuente: leerlo
entero antes del paso 1, y `<REPO>/RECLUTAMIENTO.md` antes del paso 2.

El encuadre es **favorable**, según "Cuánto inflar" de POSTULAR.md. Los hechos
verificables (título, certificaciones, empleos, herramientas usadas, visa, años
totales) quedan como son. Instalar esta skill es autorizar **enviar sin preguntar**; sólo se frena en
lo que no puede hacer Claude (login, crear cuenta, captcha).

**Si el usuario pide un tiempo** ("por 1 hora"): seguir "Sesión por tiempo" de
POSTULAR.md. Los pasos 0 a 4 se repiten aviso por aviso, fuente por fuente, hasta
cumplir la hora (mirarla con `date`), y el paso 5 cierra con el resumen en el orden
de "Resumen final".

**"Buscá y postulá" no es sólo LinkedIn**: recorre todas las fuentes del paso 3 de
"Sesión por tiempo" (tableros con `ofertas/tableros/vigilar.py`, Hacker News con
`hn.py`, LinkedIn, Uruguay local, consultoras y posts). Detalle en "Otras fuentes".

## Pasos

### 0. Buscar avisos (sólo si no se pasaron links)

Seguir "Buscar avisos" de POSTULAR.md: abrir su búsqueda de LinkedIn, correr
`ofertas/linkedin/buscar.js`, sacar lo que ya está en `ofertas/linkedin/vistos.jsonl`
y filtrar por título y lugar.

Listo cuando hay una lista de ids nuevos de su rol, hasta el tope del día, y los
descartados por título quedaron fuera sin abrirse.

Después, la segunda fuente: "Buscar en publicaciones" de POSTULAR.md
(`ofertas/linkedin/buscar_posts.js`). Los posts con link van al flujo normal, los
que piden el CV por mail se mandan desde Gmail con el CV adjunto, y los que piden
mensaje privado o comentario se guardan con `ofertas/linkedin/contactos.py` para
escribirlos a mano, sin mandar nada.

### 1. Leer cada aviso

Por cada link, sacar `currentJobId`, abrir `https://www.linkedin.com/jobs/view/<id>/`
en una pestaña de Claude in Chrome y leerlo con `get_page_text`. Anotar: empresa,
puesto, ubicación y modalidad, idioma del aviso, si es "Solicitud sencilla" o
"Solicitar" (externo), sueldo publicado, requisitos en orden, horario exigido.

Listo cuando cada link tiene esa ficha completa.

### 2. Armar un CV por aviso

Un `generador/datos_<empresa>_<rol>.py` escrito a mano que hereda de la base en inglés
o en español (POSTULAR.md, "Armar el CV"), con titular, perfil y competencias en el
orden del aviso, y el docstring con link, foco y huecos. Generar con `--ats`, copiar
el PDF con el nombre genérico de "Nombre del PDF" a `<scratchpad>/envio/<empresa>/`.

Listo cuando cada PDF dice `(1 pág.)` y uno de la tanda se miró como imagen.

### 3. Completar cada postulación

Una pestaña por aviso. Seguir la sección de la plataforma en POSTULAR.md (en la
Solicitud sencilla, el parche del input de archivo antes de "Cargar currículum").
Responder cada pregunta con las reglas de inflado, sueldo y datos fijos; corregir los
valores prellenados que las contradigan.

Listo cuando cada formulario tiene todos los obligatorios llenos, el CV genérico
subido, y está en el último paso antes de enviar. Lo que pide login queda anotado como
pendiente, con la pestaña abierta.

### 4. Enviar y verificar

Enviar cada una y confirmar con la pantalla de éxito de esa plataforma (el texto de
cada una está en POSTULAR.md).

Listo cuando cada envío tiene su confirmación vista en pantalla.

### 5. Registrar y resumir

Línea "Enviado el …" dentro del docstring de cada `datos_*.py`; un renglón por aviso
leído en `ofertas/linkedin/vistos.jsonl`; entrada de la tanda en tus notas,
si llevás (POSTULAR.md, "Registro"). Cerrar las pestañas
terminadas. Resumen en el chat: enviadas con su confirmación, pendientes y por qué,
horarios o sueldos raros, respuestas veraces que pueden costar el filtro, huecos.

Listo cuando cada postulación de la tanda figura en el docstring, en `vistos.jsonl`
y en el resumen.
