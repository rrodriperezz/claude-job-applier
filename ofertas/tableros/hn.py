#!/usr/bin/env python3
"""Filtra el hilo mensual "Ask HN: Who is hiring?" de Hacker News.

Toma el hilo más reciente (lo publica la cuenta whoishiring el primer día hábil del mes),
se queda con los comentarios que piden DevOps, SRE, Platform o Infra y aceptan remoto
fuera de EE. UU. o Europa, y muestra empresa, mails y links. Lo ya registrado en
ofertas/linkedin/vistos.jsonl (id hn-<comentario>) no se repite.

    python hn.py            # hilo de este mes
    python hn.py --todos    # incluye los ya vistos
    python hn.py --mes 2026-10

Sólo biblioteca estándar; usa la API pública de Algolia para HN.
"""

import argparse
import html
import json
import re
import urllib.request
from pathlib import Path

VISTOS = Path(__file__).parent.parent / "linkedin" / "vistos.jsonl"
API = "https://hn.algolia.com/api/v1"

ROL = re.compile(r"devops|\bsre\b|site reliab|platform eng|infrastructure eng|infra eng|"
                 r"cloud eng|kubernetes|terraform", re.I)
REMOTO = re.compile(r"remote", re.I)
ABIERTO = re.compile(r"latam|latin america|south america|americas|uruguay|anywhere|"
                     r"worldwide|global|any timezone|any time zone|fully remote", re.I)
SOLO = re.compile(r"(remote|remotely)[^.\n]{0,25}\b(us|usa|u\.s\.|united states|canada|"
                  r"north america|eu|europe|uk)\b[ -]?only|us[- ]based only|must (be|reside) in "
                  r"the (us|united states)", re.I)


def pedir(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def hilo(mes):
    datos = pedir(f"{API}/search_by_date?tags=story,author_whoishiring&query=hiring&hitsPerPage=12")
    for h in datos["hits"]:
        if "who is hiring" in h["title"].lower() and (not mes or h["created_at"].startswith(mes)):
            return h["objectID"], h["title"]
    raise SystemExit("no encontré el hilo")


def texto(c):
    t = re.sub(r"<p>", "\n", c.get("text") or "")
    t = re.sub(r'<a href="([^"]+)"[^>]*>[^<]*</a>', r"\1", t)
    return html.unescape(re.sub(r"<[^>]+>", "", t))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mes")
    ap.add_argument("--todos", action="store_true")
    args = ap.parse_args()

    vistos = set()
    if VISTOS.exists():
        vistos = {json.loads(l)["id"] for l in VISTOS.open() if l.strip()}

    id_hilo, titulo = hilo(args.mes)
    comentarios = pedir(f"{API}/items/{id_hilo}")["children"]
    n = 0
    for c in comentarios:
        t = texto(c)
        cid = f"hn-{c['id']}"
        if not t or not ROL.search(t) or not REMOTO.search(t) or SOLO.search(t):
            continue
        if not ABIERTO.search(t) and re.search(r"\b(us|usa|europe|eu|uk)\b", t.split("\n")[0], re.I):
            continue
        if not args.todos and cid in vistos:
            continue
        n += 1
        cabeza = t.strip().split("\n")[0][:160]
        mails = sorted(set(re.findall(r"[\w.+-]+(?:@| ?\[at\] ?)[\w-]+(?:\.| ?\[dot\] ?)[\w.]+", t)))
        links = sorted(set(re.findall(r"https?://[^\s)]+", t)))[:3]
        marca = "abierto" if ABIERTO.search(t) else "remoto?"
        print(f"{cid}  [{marca}]  {cabeza}\n    mail: {', '.join(mails) or '-'}  "
              f"links: {' '.join(links) or '-'}\n")
    print(f"{n} comentarios del rol en «{titulo}» (de {len(comentarios)})")


if __name__ == "__main__":
    main()
