"""Genera un CV con Helvetica (fuente estándar del PDF, no se incrusta): pesa ~4 KB en vez de ~44.

Sirve para subir el CV desde el navegador integrado de la app, que no tiene herramienta de
archivos: el PDF se pasa en base64 dentro de javascript_tool y se carga en el input con
DataTransfer (ver POSTULAR.md, "Sin Chrome"). El diseño es el mismo; sólo cambia la fuente.

    ../.venv/bin/python cv_liviano.py datos_x --ats

Pisa el PDF normal de ese datos_*.py: después de copiarlo, volver a correr build_cv.py.
"""

import os
import runpy
import sys

_existe = os.path.exists
# Sin las .ttf, build_cv cae a Helvetica.
os.path.exists = lambda p: False if str(p).endswith(".ttf") else _existe(p)
sys.argv = ["build_cv.py"] + sys.argv[1:]
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_cv.py"), run_name="__main__")
