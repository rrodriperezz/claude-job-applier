"""Builds a CV with Helvetica (a standard PDF font, not embedded): ~4 KB instead of ~44.

For uploading the CV from the app's built-in browser, which has no file tool:
the PDF goes in base64 inside javascript_tool and is loaded into the input with
DataTransfer (see APPLYING.md, "Without Chrome"). Same design; only the font changes.

    python generator/light_cv.py cv_x --ats

Overwrites the normal PDF of that module: after copying it, run build_cv.py again.
"""

import os
import runpy
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import paths  # noqa: E402

paths.use_venv()

_exists = os.path.exists
# Without the .ttf files, build_cv falls back to Helvetica.
os.path.exists = lambda p: False if str(p).endswith(".ttf") else _exists(p)
sys.argv = ["build_cv.py"] + sys.argv[1:]
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_cv.py"),
               run_name="__main__")
