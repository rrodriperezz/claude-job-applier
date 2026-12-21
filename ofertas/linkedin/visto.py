#!/usr/bin/env python3
"""Agrega un renglón a vistos.jsonl si el id no está.

    python3 visto.py <id> <enviado|pendiente|descartado> <datos_x o ""> "<nota>" [fuente]
"""
import json
import sys
from datetime import date
from pathlib import Path

RUTA = Path(__file__).with_name("vistos.jsonl")

if len(sys.argv) < 5:
    sys.exit(__doc__)
id_, estado, datos, nota = sys.argv[1:5]
if any(json.loads(l)["id"] == id_ for l in RUTA.open() if l.strip()):
    sys.exit(f"ya estaba {id_}")
fila = {"id": id_, "fecha": date.today().isoformat(), "estado": estado, "datos": datos or None, "nota": nota}
if len(sys.argv) > 5:
    fila["fuente"] = sys.argv[5]
with RUTA.open("a") as f:
    f.write(json.dumps(fila, ensure_ascii=False) + "\n")
print("ok", id_)
