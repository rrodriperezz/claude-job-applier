#!/usr/bin/env python3
"""Base de contactos de LinkedIn a los que escribís a mano.

Son las publicaciones donde la forma de postular es un mensaje privado o un
comentario: eso no se automatiza (riesgo de restricción de la cuenta), así que
se guardan acá con un mensaje sugerido y los contactás cuando quieras.

    python3 contactos.py pendientes            # lista lo que falta escribir
    python3 contactos.py agregar archivo.json  # agrega uno o varios (lista de objetos)
    python3 contactos.py marcar <id> escrito   # o: descartado, respondio
    python3 contactos.py ver <id>              # ficha completa con el mensaje sugerido

Sólo biblioteca estándar. La base vive al lado de este archivo, fuera de git.
"""

import json
import sqlite3
import sys
from datetime import date
from pathlib import Path

BASE = Path(__file__).with_name("contactos.db")
ESTADOS = ("pendiente", "escrito", "respondio", "descartado")

ESQUEMA = """
CREATE TABLE IF NOT EXISTS contacto (
    id          TEXT PRIMARY KEY,   -- id del post (post-<n> o grupo-<g>-<n>)
    fecha       TEXT NOT NULL,      -- cuándo se encontró
    autor       TEXT NOT NULL,
    perfil_url  TEXT,               -- perfil o página de quien publicó
    post_url    TEXT NOT NULL,
    puesto      TEXT,
    empresa     TEXT,
    lugar       TEXT,               -- remoto LATAM, Montevideo, etc.
    canal       TEXT NOT NULL,      -- privado | comentario
    texto       TEXT,               -- el post, recortado
    mensaje     TEXT,               -- mensaje sugerido para mandar
    estado      TEXT NOT NULL DEFAULT 'pendiente',
    nota        TEXT
);
"""


def conectar():
    con = sqlite3.connect(BASE)
    con.row_factory = sqlite3.Row
    con.executescript(ESQUEMA)
    return con


def agregar(ruta):
    filas = json.loads(Path(ruta).read_text())
    if isinstance(filas, dict):
        filas = [filas]
    con = conectar()
    nuevos = 0
    for f in filas:
        f.setdefault("fecha", date.today().isoformat())
        f.setdefault("estado", "pendiente")
        cur = con.execute(
            "INSERT OR IGNORE INTO contacto (id, fecha, autor, perfil_url, post_url, puesto,"
            " empresa, lugar, canal, texto, mensaje, estado, nota) VALUES (:id, :fecha, :autor,"
            " :perfil_url, :post_url, :puesto, :empresa, :lugar, :canal, :texto, :mensaje,"
            " :estado, :nota)",
            {k: f.get(k) for k in ("id", "fecha", "autor", "perfil_url", "post_url", "puesto",
                                    "empresa", "lugar", "canal", "texto", "mensaje", "estado",
                                    "nota")},
        )
        nuevos += cur.rowcount
    con.commit()
    print(f"{nuevos} nuevos, {len(filas) - nuevos} ya estaban")


def pendientes():
    con = conectar()
    filas = con.execute(
        "SELECT id, fecha, autor, puesto, empresa, lugar, canal FROM contacto"
        " WHERE estado = 'pendiente' ORDER BY fecha DESC").fetchall()
    for f in filas:
        print(f"{f['id']}  {f['fecha']}  {f['canal']:<10}  {f['puesto'] or '-'} · "
              f"{f['empresa'] or '-'} · {f['lugar'] or '-'}  ({f['autor']})")
    print(f"{len(filas)} pendientes")


def ver(id_):
    f = conectar().execute("SELECT * FROM contacto WHERE id = ?", (id_,)).fetchone()
    if not f:
        sys.exit(f"no existe {id_}")
    for k in f.keys():
        print(f"{k}: {f[k]}")


def marcar(id_, estado):
    if estado not in ESTADOS:
        sys.exit(f"estado inválido; usar uno de {ESTADOS}")
    con = conectar()
    n = con.execute("UPDATE contacto SET estado = ? WHERE id = ?", (estado, id_)).rowcount
    con.commit()
    print("ok" if n else f"no existe {id_}")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["agregar"] and len(args) == 2:
        agregar(args[1])
    elif args[:1] == ["pendientes"]:
        pendientes()
    elif args[:1] == ["ver"] and len(args) == 2:
        ver(args[1])
    elif args[:1] == ["marcar"] and len(args) == 3:
        marcar(args[1], args[2])
    else:
        sys.exit(__doc__)
