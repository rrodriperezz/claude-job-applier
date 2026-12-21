#!/usr/bin/env python3
"""Revisa los tableros de empleo de una lista de empresas y muestra los puestos del rol.

Consulta las APIs públicas de Greenhouse, Ashby, Lever y Workable, se queda con DevOps,
SRE, Cloud, Platform e Infraestructura, descarta los que piden estar en otro país y
saca los que ya están en ofertas/linkedin/vistos.jsonl. No postula nada: el resultado
es la lista de candidatos para la sesión de "buscá y postulá" (ver POSTULAR.md).

    python vigilar.py              # puestos nuevos (no vistos) de todas las empresas
    python vigilar.py --dias 14    # sólo publicados o actualizados en los últimos 14 días
    python vigilar.py --todos      # incluye los ya vistos
    python vigilar.py --probar     # dice qué slugs no responden (para limpiar la lista)

Las empresas salen de empresas.json y de las consultoras.json con slug verificado.
Sólo biblioteca estándar.
"""

import argparse
import json
import re
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

AQUI = Path(__file__).parent
VISTOS = AQUI.parent / "linkedin" / "vistos.jsonl"
GENERADOR = AQUI.parent.parent / "generador"

ROL = re.compile(r"devops|\bsre\b|site reliab|platform eng|infrastructure|infra eng|"
                 r"cloud eng|cloud infra|cloud architect|devsecops|mlops|reliability", re.I)
# Roles que contienen esas palabras pero no son del perfil.
NO_ROL = re.compile(r"manager|director|head of|\bvp\b|sales|account exec|recruit|analyst|"
                    r"software engineer|frontend|full.?stack|data engineer|intern", re.I)
ABIERTO = re.compile(r"latam|latin|south america|americas|uruguay|montevideo|anywhere|"
                     r"worldwide|global|^remote$|remote \(global\)", re.I)

UA = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}


def pedir(url, cuerpo=None):
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    cab = dict(UA, **({"Content-Type": "application/json"} if datos else {}))
    with urllib.request.urlopen(urllib.request.Request(url, data=datos, headers=cab),
                                timeout=20) as r:
        return json.load(r)


def greenhouse(slug):
    for j in pedir(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs")["jobs"]:
        yield dict(id=f"gh-{slug}-{j['id']}", titulo=j["title"],
                   lugar=(j.get("location") or {}).get("name", ""),
                   fecha=j.get("updated_at", "")[:10], url=j["absolute_url"])


def ashby(slug):
    for j in pedir(f"https://api.ashbyhq.com/posting-api/job-board/{urllib.parse.quote(slug)}")["jobs"]:
        otros = [s.get("location", "") for s in j.get("secondaryLocations") or []]
        lugar = " / ".join([j.get("location", "")] + otros)
        yield dict(id=f"ashby-{slug}-{j['id'][:8]}", titulo=j["title"], lugar=lugar,
                   fecha=(j.get("publishedAt") or "")[:10], url=j["jobUrl"])


def lever(slug):
    for j in pedir(f"https://api.lever.co/v0/postings/{slug}?mode=json"):
        cat = j.get("categories") or {}
        lugar = " / ".join(cat.get("allLocations") or [cat.get("location", "")])
        fecha = datetime.fromtimestamp(j["createdAt"] / 1000, timezone.utc).date().isoformat()
        yield dict(id=f"lever-{slug}-{j['id'][:8]}", titulo=j["text"], lugar=lugar,
                   fecha=fecha, url=j["hostedUrl"])


def workable(slug):
    # La API v3 responde 429 sin navegador; el widget no. Repite el puesto una vez por país.
    puestos = {}
    for j in pedir(f"https://apply.workable.com/api/v1/widget/accounts/{slug}")["jobs"]:
        p = puestos.setdefault(j["shortcode"], dict(
            id=f"workable-{slug}-{j['shortcode']}", titulo=j["title"], lugar="",
            fecha=j.get("published_on") or "",
            url=f"https://apply.workable.com/{slug}/j/{j['shortcode']}/"))
        if j.get("country") and j["country"] not in p["lugar"]:
            p["lugar"] += (" / " if p["lugar"] else "") + j["country"]
    yield from puestos.values()


LECTORES = {"greenhouse": greenhouse, "ashby": ashby, "lever": lever, "workable": workable}


def empresas():
    lista = json.loads((AQUI / "empresas.json").read_text())
    consultoras = AQUI / "consultoras.json"
    if consultoras.exists():
        for c in json.loads(consultoras.read_text()):
            if c.get("slug_verificado") and c.get("ats") in LECTORES:
                lista.append({"nombre": c["nombre"], "ats": c["ats"], "slug": c["slug"]})
    unicas = {(e["ats"], e["slug"]): e for e in lista}
    return list(unicas.values())


def leer(e):
    try:
        return e, list(LECTORES[e["ats"]](e["slug"])), None
    except Exception as err:  # un tablero caído no frena al resto
        return e, [], f"{type(err).__name__}: {err}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dias", type=int)
    ap.add_argument("--todos", action="store_true")
    ap.add_argument("--probar", action="store_true")
    args = ap.parse_args()

    vistos = set()
    if VISTOS.exists():
        vistos = {json.loads(l)["id"] for l in VISTOS.open() if l.strip()}
    # Lo postulado antes de este script figura con el id de LinkedIn: se busca el id del
    # tablero en las notas y en los docstrings de los CVs.
    registro = (VISTOS.read_text() if VISTOS.exists() else "") + "".join(
        f.read_text() for f in GENERADOR.glob("datos_*.py"))
    desde = None
    if args.dias:
        desde = (datetime.now(timezone.utc) - timedelta(days=args.dias)).date().isoformat()

    with ThreadPoolExecutor(16) as pool:
        resultados = list(pool.map(leer, empresas()))

    if args.probar:
        for e, puestos, err in resultados:
            print(f"{'FALLA' if err else 'ok   '} {e['ats']:<10} {e['slug']:<28} "
                  f"{err or str(len(puestos)) + ' puestos'}")
        return

    filas, fallas = [], []
    for e, puestos, err in resultados:
        if err:
            fallas.append(e["slug"])
        for p in puestos:
            if not ROL.search(p["titulo"]) or NO_ROL.search(p["titulo"]):
                continue
            lugar = p["lugar"].strip()
            if lugar and not ABIERTO.search(lugar):
                continue
            if desde and p["fecha"] and p["fecha"] < desde:
                continue
            if not args.todos and (p["id"] in vistos or p["id"].rsplit("-", 1)[1] in registro):
                continue
            filas.append((p["fecha"], e["nombre"], p))

    for fecha, nombre, p in sorted(filas, key=lambda f: f[0], reverse=True):
        print(f"{fecha or '?':<10}  {nombre[:18]:<18}  {p['titulo'][:48]:<48}  "
              f"{(p['lugar'] or '?')[:30]}\n            {p['id']}  {p['url']}")
    print(f"\n{len(filas)} puestos; {len(resultados)} tableros"
          + (f"; no respondieron: {', '.join(fallas)}" if fallas else ""), file=sys.stderr)


if __name__ == "__main__":
    main()
