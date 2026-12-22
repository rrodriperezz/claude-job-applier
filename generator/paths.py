# -*- coding: utf-8 -*-
"""
Where everything lives, and which profile is active.

Your own data goes in `me/` (git-ignored, created during onboarding). Until it
exists, every script falls back to `examples/`, which holds a made-up candidate
(Alex Example) so the tools can be tried right after cloning.
"""

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ME = ROOT / "me"
EXAMPLES = ROOT / "examples"
OUT = ROOT / "out"
VENV = ROOT / ".venv"

# Searched in this order when a CV data module is named, so `me/` shadows `examples/`.
DATA_DIRS = [ME / "cvs", ME, EXAMPLES]

INSTALL_HINT = "Run this once from the repository folder:  python install.py"


def active_dir():
    """`me/` once onboarding wrote a profile there, `examples/` before that."""
    return ME if (ME / "PROFILE.md").exists() else EXAMPLES


def using_examples():
    return active_dir() == EXAMPLES


def _active_file(name):
    path = active_dir() / name
    if not path.exists():
        sys.exit(f"{path.relative_to(ROOT).as_posix()} is missing. "
                 "Run python generator/check_setup.py to see what is left to set up.")
    return path


def load_settings():
    path = _active_file("settings.json")
    try:
        # utf-8-sig: Notepad and PowerShell may save the file with a BOM.
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as err:
        sys.exit(f"{path.relative_to(ROOT).as_posix()} is not valid JSON "
                 f"(line {err.lineno}, column {err.colno}): {err.msg}")


def load_inventory():
    path = _active_file("inventory.py")
    spec = importlib.util.spec_from_file_location("inventory", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def seen_log():
    """Log of every job read (sent, pending or discarded). Always personal: lives in me/."""
    ME.mkdir(exist_ok=True)
    return ME / "seen.jsonl"


def enable_data_imports():
    for d in reversed(DATA_DIRS):
        if d.exists() and str(d) not in sys.path:
            sys.path.insert(0, str(d))


def venv_python():
    """Interpreter of the repository's .venv, or None if install.py has not run here."""
    for rel in ("Scripts/python.exe", "bin/python"):
        if (VENV / rel).exists():
            return str(VENV / rel)
    return None


def has_reportlab():
    return importlib.util.find_spec("reportlab") is not None


def use_venv():
    """Lets any Python run the PDF scripts: without ReportLab, hands over to .venv.

    So `python generator/build_cv.py …` works the same on every system, with no
    virtual environment to activate. Call it only from a script, never on import.
    """
    if has_reportlab():
        return
    python = venv_python()
    if python is None:
        sys.exit(f"ReportLab is not installed. {INSTALL_HINT}")
    if os.environ.get("JOB_APPLIER_VENV"):
        sys.exit(f"The .venv folder has no ReportLab. {INSTALL_HINT}")
    env = dict(os.environ, JOB_APPLIER_VENV="1")
    sys.exit(subprocess.call([python, *sys.argv], env=env))
