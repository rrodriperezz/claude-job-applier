# -*- coding: utf-8 -*-
"""
Analiza una oferta laboral y genera el CV adaptado.

    python postular.py ofertas/hcl.txt                  # analiza y genera CV + PDF
    python postular.py ofertas/hcl.txt --solo-analisis  # sólo el informe, sin CV
    python postular.py --lote ofertas/                  # ranking de muchas ofertas

El contenido sale siempre de inventario.py: es un script, no tiene de dónde más
sacar. Si la oferta pide algo que no figura ahí, aparece en "huecos" y no entra
al CV — nunca se inventa.

Eso es un límite de ESTE generador, no una regla de contenido: un CV escrito a
mano puede usar cualquier cosa real, esté registrada o no. Ver CLAUDE.md.
"""

import argparse
import glob
import os
import re
import sys
import unicodedata

import inventario as inv

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)


# ---------------------------------------------------------------- utilidades
def normalizar(texto):
    """Minúsculas, sin acentos, espacios colapsados."""
    t = unicodedata.normalize("NFKD", texto.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", t)


def _posicion(texto, alias):
    """Primera posición donde aparece alguno de los alias, o None."""
    mejor = None
    for a in alias:
        patron = re.escape(a.strip())
        # Palabras cortas piden límite de palabra para no matchear dentro de otra.
        if len(a.strip()) <= 4 and a.strip().isalnum():
            patron = r"\b" + patron + r"\b"
        m = re.search(patron, texto)
        if m and (mejor is None or m.start() < mejor):
            mejor = m.start()
    return mejor


def es_ingles(texto):
    """Heurística simple: proporción de palabras marcadamente inglesas."""
    marcas = ["the ", " and ", "with ", "you ", "we ", "experience with",
              "required", "skills", "team", "our "]
    return sum(texto.count(m) for m in marcas) >= 4


# ---------------------------------------------------------------- análisis
def analizar(texto_oferta):
    t = normalizar(texto_oferta)

    # Tecnologías pedidas que el candidato tiene, en el orden en que aparecen.
    encontradas = []
    for clave, (nivel, et_es, et_en, alias) in inv.TECNOLOGIAS.items():
        pos = _posicion(t, alias)
        if pos is not None:
            encontradas.append((pos, clave, nivel, et_es, et_en))
    encontradas.sort()

    # Tecnologías pedidas que NO tiene.
    huecos = [nombre for nombre, alias in inv.NO_TIENE.items()
              if _posicion(t, alias) is not None]

    # "AWS / GCP / Azure" es un O, no un Y: si piden AWS y lo tiene, las otras
    # nubes no son huecos. Sólo cuentan si piden Azure/GCP sin ofrecer AWS.
    if any(c == "aws" for _, c, _, _, _ in encontradas):
        huecos = [h for h in huecos if h not in ("gcp", "azure")]

    # Áreas donde tiene poco.
    flojos = [nombre for nombre, alias in inv.POCA_EXPERIENCIA.items()
              if _posicion(t, alias) is not None]

    # Filtros duros.
    bloqueos = []
    for etiqueta, alias in inv.FILTROS_UBICACION:
        if _posicion(t, alias) is not None:
            bloqueos.append(etiqueta)

    # Años pedidos: busca patrones tipo "5 años", "8-10 años", "3+ years".
    pedidos = 0
    for m in re.finditer(r"(\d{1,2})\s*(?:-|a|\+|\s+to\s+)?\s*(\d{1,2})?\s*"
                         r"(?:anos|years)", t):
        bajo = int(m.group(1))
        pedidos = max(pedidos, bajo)
    # Encaje de rol: el título manda. Un Data Engineer que menciona AWS y Python
    # comparte tecnologías pero no es el mismo puesto. El título sale del texto
    # crudo: normalizar() colapsa los saltos de línea.
    titulo = normalizar(texto_oferta.strip().splitlines()[0]) if texto_oferta.strip() else ""
    if _posicion(titulo, inv.ROL_PROPIO) is not None:
        rol, nota_rol = 1.0, None
    elif _posicion(titulo, inv.ROL_AJENO) is not None:
        rol, nota_rol = 0.35, "el título es de otro rol"
    else:
        rol, nota_rol = 0.7, None

    avisos = []
    if nota_rol:
        avisos.append(nota_rol)

    # País del puesto: no bloquea, pero si no es remoto/LATAM suele pedir
    # autorización laboral local.
    remoto = _posicion(t, inv.UBICACION_BUENA) is not None
    for pais, alias in inv.PAISES_LEJANOS.items():
        if _posicion(t, alias) is not None and not remoto:
            avisos.append(f"puesto radicado en {pais}: puede pedir "
                          "autorización laboral local")
            break

    if pedidos > inv.ANIOS_TOPE_POSTULACION:
        bloqueos.append(f"pide {pedidos} años y tiene {inv.ANIOS_DEVOPS}")
    elif pedidos > inv.ANIOS_DEVOPS:
        avisos.append(f"pide {pedidos} años y tiene {inv.ANIOS_DEVOPS} "
                      "(estirable, no descarta)")

    if _posicion(t, inv.FILTRO_INGLES) is not None:
        bloqueos.append(f"pide inglés nativo o C2 (tiene {inv.NIVEL_INGLES})")
    elif _posicion(t, inv.FILTRO_INGLES_AVISO) is not None:
        avisos.append(f"pide inglés C1 excluyente y la autoevaluación es "
                      f"{inv.NIVEL_INGLES}: la entrevista puede ser en inglés")

    # Puntaje = cuánto de lo pedido cubre × cuánto de su stack aparece × encaje
    # de rol, penalizado por bloqueos y áreas flojas.
    pedidas = len(encontradas) + len(huecos)
    cobertura = len(encontradas) / pedidas if pedidas else 0
    relevancia = min(1.0, len(encontradas) / 6)
    puntaje = 10 * cobertura * relevancia * rol
    puntaje = max(0, puntaje - 1.5 * len(bloqueos) - 0.3 * len(flojos))

    return {
        "encontradas": encontradas,
        "huecos": huecos,
        "flojos": flojos,
        "bloqueos": bloqueos,
        "avisos": avisos,
        "puntaje": round(puntaje, 1),
        "ingles": es_ingles(t),
    }


def informe(nombre, a):
    en = " [oferta en inglés]" if a["ingles"] else ""
    print(f"\n=== {nombre}{en}")
    print(f"Puntaje: {a['puntaje']}/10")
    if a["bloqueos"]:
        print("  FILTROS DUROS (el CV no los arregla):")
        for b in a["bloqueos"]:
            print(f"    - {b}")
    for av in a.get("avisos", []):
        print(f"  Aviso: {av}")
    print(f"  Cubre ({len(a['encontradas'])}): "
          + ", ".join(c for _, c, _, _, _ in a["encontradas"]))
    if a["huecos"]:
        print(f"  NO tiene: {', '.join(a['huecos'])}")
    if a["flojos"]:
        print(f"  Poca experiencia: {', '.join(a['flojos'])}")


# ---------------------------------------------------------------- generación
def elegir_bullets(puesto, claves_oferta, idioma, minimo=4, maximo=6):
    """Ordena los bullets del puesto por cuántas tecnologías de la oferta tocan."""
    pesos = {c: len(claves_oferta) - i for i, c in enumerate(claves_oferta)}
    puntuados = []
    for i, b in enumerate(puesto["bullets"]):
        peso = sum(pesos.get(tec, 0) for tec in b["tec"])
        puntuados.append((-peso, i, b))       # i mantiene el orden original
    puntuados.sort()
    elegidos = [b for _, _, b in puntuados[:maximo]]
    # Si casi nada matcheó, caé en los primeros del banco para no dejarlo pelado.
    if len([b for b in elegidos if any(t in claves_oferta for t in b["tec"])]) < minimo:
        elegidos = puesto["bullets"][:maximo]
    # Devolver en el orden original del banco: lee más natural.
    orden = {id(b): i for i, b in enumerate(puesto["bullets"])}
    elegidos.sort(key=lambda b: orden[id(b)])
    return [b[idioma] for b in elegidos]


def generar_datos(slug, titular, a, texto_oferta, max_competencias=9):
    ingles = a["ingles"]
    idioma = "en" if ingles else "es"
    claves = [c for _, c, _, _, _ in a["encontradas"]]

    competencias = [
        (et_en if ingles else et_es, nivel)
        for _, _, nivel, et_es, et_en in a["encontradas"][:max_competencias]
    ]
    # Si la oferta menciona poco, completá con los puntos fuertes de siempre.
    if len(competencias) < 6:
        for clave in ["aws", "terraform", "ansible", "docker", "kubernetes",
                      "cicd", "linux", "python", "troubleshooting"]:
            if clave in claves or len(competencias) >= 9:
                continue
            nivel, et_es, et_en = inv.TECNOLOGIAS[clave][:3]
            competencias.append((et_en if ingles else et_es, nivel))
            claves.append(clave)

    experiencia = []
    for p in inv.PUESTOS:
        experiencia.append({
            "puesto": p["puesto"],
            "empresa": p["empresa_en"] if ingles else p["empresa_es"],
            "fechas": p["fechas_en"] if ingles else p["fechas_es"],
            "bullets": elegir_bullets(p, claves, idioma),
        })

    if ingles:
        perfil = (f"{int(inv.ANIOS_DEVOPS)}+ years in DevOps and cloud infrastructure. "
                  "Infrastructure automation with Terraform and Ansible on AWS, "
                  "containerized workloads with Docker and Kubernetes, CI/CD "
                  "pipelines and monitoring on production Linux environments.")
        etiquetas = {"competencias": "Skills", "idiomas": "Languages",
                     "actividades": "Activities", "experiencia": "Experience",
                     "formacion": "Education & Certifications"}
    else:
        perfil = (f"{int(inv.ANIOS_DEVOPS)}+ años en DevOps e infraestructura. "
                  "Automatización de infraestructura con Terraform y Ansible sobre "
                  "AWS, contenedores con Docker y Kubernetes, pipelines de CI/CD y "
                  "monitoreo sobre entornos Linux productivos.")
        etiquetas = {}

    contacto = [inv.EMAIL, inv.TELEFONO, inv.LINKEDIN,
                (inv.UBICACION_EN if ingles else inv.UBICACION_ES) +
                (" - Remote" if ingles else " - Remoto")]

    ruta = os.path.join(AQUI, f"datos_{slug}.py")
    with open(ruta, "w", encoding="utf-8") as fh:
        fh.write("# -*- coding: utf-8 -*-\n")
        fh.write(f'"""\nGENERADO por postular.py — revisar antes de mandar.\n\n')
        fh.write(f"Puntaje: {a['puntaje']}/10\n")
        if a["bloqueos"]:
            fh.write("FILTROS DUROS: " + "; ".join(a["bloqueos"]) + "\n")
        if a["huecos"]:
            fh.write("NO tiene (excluido del CV): " + ", ".join(a["huecos"]) + "\n")
        fh.write(f'"""\n\n')
        fh.write(f'ARCHIVO_SALIDA = "{inv.NOMBRE.replace(" ", "")}CV-{slug}.pdf"\n')
        if etiquetas:
            fh.write(f"ETIQUETAS = {etiquetas!r}\n")
        fh.write(f'NOMBRE = {inv.NOMBRE!r}\n')
        fh.write(f'TITULAR = {titular!r}\n')
        fh.write(f"CONTACTO = {contacto!r}\n")
        fh.write(f"PERFIL = {perfil!r}\n")
        fh.write(f"COMPETENCIAS = {competencias!r}\n")
        fh.write(f"IDIOMAS = {inv.IDIOMAS_EN if ingles else inv.IDIOMAS_ES!r}\n")
        fh.write(f"ACTIVIDADES = {inv.ACTIVIDADES_EN if ingles else inv.ACTIVIDADES_ES!r}\n")
        fh.write(f"EXPERIENCIA = {experiencia!r}\n")
        fh.write(f"FORMACION = {inv.FORMACION_EN if ingles else inv.FORMACION_ES!r}\n")
    return ruta


# ---------------------------------------------------------------- CLI
def main():
    p = argparse.ArgumentParser(description="Analiza ofertas y genera CVs.")
    p.add_argument("oferta", nargs="?", help="archivo .txt con el texto de la oferta")
    p.add_argument("--lote", help="carpeta con varios .txt: imprime ranking")
    p.add_argument("--slug", help="nombre corto para el CV (por defecto, el archivo)")
    p.add_argument("--titular", help="titular del CV")
    p.add_argument("--solo-analisis", action="store_true")
    args = p.parse_args()

    if args.lote:
        filas = []
        for ruta in sorted(glob.glob(os.path.join(args.lote, "*.txt"))):
            a = analizar(open(ruta, encoding="utf-8").read())
            filas.append((a["puntaje"], os.path.basename(ruta), a))
        filas.sort(reverse=True)
        print(f"\n{len(filas)} ofertas, de mejor a peor:\n")
        for punt, nombre, a in filas:
            marca = "  BLOQUEADA" if a["bloqueos"] else ""
            print(f"{punt:>4}/10  {nombre:<40}{marca}")
        print("\nDetalle de las que no están bloqueadas:")
        for punt, nombre, a in filas:
            if not a["bloqueos"]:
                informe(nombre, a)
        return

    if not args.oferta:
        p.error("pasá un archivo de oferta o usá --lote")

    texto = open(args.oferta, encoding="utf-8").read()
    a = analizar(texto)
    slug = args.slug or os.path.splitext(os.path.basename(args.oferta))[0]
    informe(slug, a)

    if args.solo_analisis:
        return

    titular = args.titular or ("DevOps Engineer" if a["ingles"]
                               else "DevOps Engineer | Cloud & Automatización")
    ruta = generar_datos(slug, titular, a, texto)
    print(f"\nDatos generados: {ruta}")

    import build_cv
    import importlib
    mod = importlib.import_module(f"datos_{slug}")
    salida, avisos = build_cv.construir(mod)
    print(f"PDF generado: {salida}")
    for av in avisos:
        print(f"  AVISO: {av}")
    print("\nRevisá el PDF antes de mandarlo. El generador elige, no inventa,\n"
          "pero el criterio final es tuyo.")


if __name__ == "__main__":
    main()
