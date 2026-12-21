# Cómo lee un reclutador — criterios de diseño y redacción del CV

Qué mira un reclutador, en qué orden y por cuánto tiempo, y qué se hace con eso.
Todo lo de acá es **evidencia o criterio probado**, no gusto personal de quien
escriba el CV. Si algo se descarta, que sea a propósito y anotado.

Este archivo responde "**cómo** se dice". `PERFIL.md` responde "**qué** se puede
decir" y es el que manda en honestidad: **ninguna técnica de acá justifica
afirmar algo que no es verdad.** Si una regla de redacción choca con la verdad,
gana la verdad y se recorta el contenido.

Los ejemplos usan a Alex Ejemplo, el perfil inventado de `PERFIL.md`.

---

## 1. El dato duro: 7,4 segundos

El estudio de eye-tracking de **Ladders (2018)** midió el escaneo inicial real de
reclutadores profesionales sobre CVs. Resultados que importan:

| Hallazgo | Número |
|---|---|
| Tiempo de escaneo inicial promedio | **7,4 segundos** |
| Medición anterior del mismo estudio (2012) | 6 segundos |

Ese tiempo **no alcanza para leer**: alcanza para decidir si vale la pena leer.
Todo el diseño del CV apunta a sobrevivir esos 7 segundos.

### El recorrido de la mirada es fijo

En ese primer escaneo el ojo hace siempre lo mismo:

1. **Puesto y empresa actual.**
2. **Puesto y empresa anterior.**
3. **Se desvía a la derecha, a las fechas** — para verificar progresión y que no
   haya huecos.
4. **Baja al final, a la formación.**

De ahí sale la regla de layout más importante que tiene este repo:

> **Las fechas van a la DERECHA, en el mismo renglón que el puesto.**
> Si están debajo, ese movimiento de ojo a la derecha no encuentra nada y el
> escaneo se rompe.

Ya está implementado en `construir_ats()` de `build_cv.py`: puesto y
empresa en negrita a la izquierda, fechas en negrita a la derecha, y la ubicación
en gris en el renglón de abajo, para que no compita con el puesto.

### Qué rinde y qué no

| Rinde | Hunde |
|---|---|
| Layout simple, una columna | **Múltiples columnas** |
| Secciones y encabezados claros | Falta de encabezados de sección o de puesto |
| Títulos en negrita | Texto uniforme, sin jerarquía |
| Bullets de logros | Párrafos corridos |
| Espacio en blanco generoso | Layout apretado, sin aire |
| Frases cortas | **Frases largas** |
| Lectura en patrón E o F | Texto que no guía el ojo hacia abajo |

El patrón de dos columnas del renderizador `construir()` —banda verde, foto,
estrellas— es justamente el que peor rinde en este escaneo. **Para postular en
serio, usar `--ats`**, que es una columna sobre blanco. El de dos columnas queda
como referencia de diseño, no como CV de trabajo.

---

## 2. El resumen: 4 o 5 líneas, ni una más

El reclutador screenea respondiendo tres preguntas en orden. El resumen las
contesta antes de que tenga que bajar a los bullets:

1. **¿Está en el nivel?** → años y certificación, en la primera línea.
2. **¿Qué es lo más fuerte que hizo?** → el logro más grande, cuantificado.
3. **¿Entiende de qué va este puesto?** → vocabulario del aviso.

**Cada línea de más empuja la experiencia abajo del pliegue, y el reclutador no
vuelve a subir.** Por eso el límite es duro.

Lo que arruina un resumen: adjetivos y generalidades. "Profesional proactivo y
orientado a resultados" no dice nada y consume el espacio más caro del CV.

Ejemplo (Alex Ejemplo, CV de SRE):

> Site reliability engineer con 4+ años operando sistemas productivos en banca
> y consultoría cloud. Bajé el tiempo de detección de incidentes a menos de 5
> minutos con alertas en Prometheus y Grafana, y migré 12 aplicaciones a
> Kubernetes sin corte. Gestioné AWS para 6 clientes con Terraform. AWS
> Certified Solutions Architect – Associate.

Nivel, logro cuantificado, comprensión del rol y certificación, en cinco líneas.

---

## 3. Números: uno vale más que tres frases

Un dato cuantificado pesa más que tres afirmaciones vagas. Es lo que separa
"mantengo pipelines" de "bajé el despliegue de 40 a 8 minutos".

Juntá tus números en `PERFIL.md`, con de dónde sale cada uno. Los de Alex Ejemplo:

| Dato | Dónde |
|---|---|
| **30 servicios** con CI/CD; despliegue **de 40 a 8 minutos**, medido | Banco Ejemplo |
| **12 aplicaciones** migradas a Kubernetes sin corte | Banco Ejemplo |
| Detección de incidentes en **menos de 5 minutos** | Banco Ejemplo |
| **20 horas por semana** ahorradas con automatizaciones | Banco Ejemplo |
| Infraestructura AWS de **6 clientes**; **80 servidores** Linux | NubeCo |

**Reglas al usarlos:**

- **No inventar precisión.** Si lo que sabés es "cientos de horas por mes", va
  así, no como "320 horas". Un número exacto que no podés reconstruir en la
  entrevista es peor que un rango honesto.
- **Los nombres propios cuentan como números.** Un cliente o un empleador
  conocido dimensiona sin necesidad de una métrica.
- Antes de mandar un CV nuevo, buscá métricas para ese aviso: casi siempre hay
  datos que no están escritos.

---

## 4. Verbos: neutros para LATAM y de alto impacto

Si postulás en toda LATAM, el CV se lee en **México, Perú, Colombia y Chile**,
no sólo en el Río de la Plata. Un regionalismo suena informal o
directamente raro fuera de Uruguay y Argentina.

**Cada bullet arranca con el verbo.** "Lideré la implementación de X" pega;
"Estuve a cargo de X" no.

### Lista negra

| No usar | Por qué |
|---|---|
| **monté**, **armé** | Rioplatenses. Fuera del Río de la Plata suenan informales |
| **hice** | Débil y vago |
| **sostuve** (como "mantuve") | Regional en ese sentido |
| **me encargué de** | Pasivo, describe asignación y no logro |
| **ayudé a**, **participé en**, **colaboré en** | Diluyen la autoría: sugieren que el logro fue de otro |
| **fui responsable de** | Describe el puesto, no lo que se logró |

### Lista buena

`Lideré / Lidero` · `Implementé` · `Diseñé` · `Automaticé` · `Gestioné` ·
`Administré` · `Migré` · `Optimicé` · `Reduje` · `Escalé` · `Desarrollé` ·
`Construí` · `Resolví` · `Coordiné` · `Cubrí` · `Integré`

### Reemplazos de ejemplo

| Antes | Después |
|---|---|
| Monté la observabilidad | Implementé el stack de observabilidad |
| Sostuve la infraestructura AWS | Gestioné la infraestructura AWS |
| Construí pipelines CI/CD | Diseñé e implementé pipelines CI/CD |
| Desplegué y sostuve MongoDB | Implementé y administré MongoDB |
| hago análisis de causa raíz | realizo análisis de causa raíz |
| Opero aplicaciones | Gestiono y despliego aplicaciones |
| Guardias on-call (sin verbo) | Cubrí guardias on-call |

### En inglés

Mismo criterio: verbo al frente y ortografía **americana**, no británica
(*optimization*, no *optimisation*; *containerized*, no *containerised*). Verbos:
`Led` · `Built` · `Designed` · `Automated` · `Managed` · `Operated` · `Migrated` ·
`Reduced` · `Scaled` · `Drove` · `Owned`.

---

## 5. Espejar el aviso

- **El titular del CV espeja el título del puesto.** Si buscan "Platform
  Engineer", el CV dice "Platform Engineer" en el primer renglón. El reclutador
  busca su propio puesto.
- **El orden de competencias espeja el orden del aviso.** Escanea buscando sus
  propias palabras, en el orden en que las escribió. `postular.py` ya hace esto
  automático: ordena por posición de aparición en el texto de la oferta.
- **Liderar con las herramientas del aviso, aunque no sean las más fuertes.**
  Si lo más fuerte tuyo es GitLab CI pero el aviso pide GitHub Actions, el CV
  lidera con GitHub Actions y deja GitLab después. Sigue apareciendo, pero no
  ocupa el lugar de escaneo.
- **Sacar lo que la oferta no pide.** Una tecnología real que el aviso no
  menciona ocupa una línea que empuja hacia abajo lo que sí importa.

---

## 6. Cómo afirmar sin exagerar

Tres patrones que salieron de casos concretos y conviene reusar:

**El alcance explícito hace la afirmación defendible.** "PostgreSQL: consultas
y migraciones, no administración" no es una disculpa: es lo que permite nombrar
PostgreSQL sin que se caiga en la entrevista. **No borrar el alcance para que
suene más fuerte.**

**Reclamar la acción propia, no la dotación ajena.** Si sos el único que hace
DevOps en tu empresa, en el CV va "Lidero la adopción DevOps", no "único
responsable DevOps". Lo primero es sobre vos y es verificable; lo segundo afirma
algo sobre la plantilla de la empresa que, si el reclutador lo contrasta, puede
dejarte mal parado por una frase que no necesitabas.

**Estudio no es producción.** Lo aprendido va en competencias técnicas, que es
una declaración de "sé trabajar con esto". Los bullets de experiencia describen
sólo lo que se hizo en un cliente. Si hace falta explicar de dónde sale una
tecnología sin producción, va una línea en formación.

---

## 7. El archivo también se lee

El reclutador ve el nombre del adjunto antes de abrirlo.

- **Sí**: `AlexEjemplo-CV-PlatformEngineer.pdf`
- **No**: `AlexEjemploCV-Cloud-ATS.pdf`, `datos_pro-Pro.pdf`

Se controla con `ARCHIVO_SALIDA_ATS` en el `datos_*.py`. Sin eso, el
renderizador le agrega "-ATS" al nombre, que en un adjunto queda raro.

---

## 8. Checklist antes de mandar

1. ¿Entra en **una página**? `--ats` avisa cuántas ocupa. Si se pasa, bajar
   `ESCALA_ATS` antes que recortar contenido.
2. ¿El **titular espeja** el título del aviso?
3. ¿El **resumen** tiene 4-5 líneas y contesta nivel, logro y comprensión del rol?
4. ¿Hay **al menos un número** en los primeros tres bullets?
5. ¿**Todos** los bullets arrancan con verbo, y ninguno está en la lista negra?
6. ¿Las **fechas quedaron a la derecha**?
7. ¿Las **herramientas del aviso** están antes que tus favoritas?
8. ¿Hay algo que **no pueda defender** en entrevista? Si sí, sale.
9. ¿El **nombre del archivo** es presentable?
10. Abrir el PDF y mirarlo. La verificación de este repo es visual.

---

## Fuentes

- [The Ladders — You have 7.4 seconds to make an impression](https://www.theladders.com/career-advice/you-only-get-6-seconds-of-fame-make-it-count)
- [HR Dive — Eye tracking study shows recruiters look at resumes for 7 seconds](https://www.hrdive.com/news/eye-tracking-study-shows-recruiters-look-at-resumes-for-7-seconds/541582/)
- [HR Daily Advisor — Recruiters average 7.4 seconds reviewing a résumé](https://hrdailyadvisor.hci.org/2018/11/15/eye-tracking-recruiters-average-7-4-seconds-reviewing-a-resume/)
- [PR Newswire — Ladders updates eye-tracking study](https://www.prnewswire.com/news-releases/ladders-updates-popular-recruiter-eye-tracking-study-with-new-key-insights-on-how-job-seekers-can-improve-their-resumes-300744217.html)
- [Resume Worded — How to quantify your resume](https://resumeworded.com/how-to-quantify-resume-key-advice)
- [The Interview Guys — Resume summary examples](https://blog.theinterviewguys.com/resume-summary-examples/)
