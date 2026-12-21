# -*- coding: utf-8 -*-
"""
Where everything lives, and which profile is active.

Your own data goes in `me/` (git-ignored, created during onboarding). Until it
exists, every script falls back to `examples/`, which holds a made-up candidate
(Alex Example) so the tools can be tried right after cloning.
"""

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ME = ROOT / "me"
EXAMPLES = ROOT / "examples"
OUT = ROOT / "out"

# Searched in this order when a CV data module is named, so `me/` shadows `examples/`.
DATA_DIRS = [ME / "cvs", ME, EXAMPLES]


def active_dir():
    """`me/` once onboarding wrote a profile there, `examples/` before that."""
    return ME if (ME / "PROFILE.md").exists() else EXAMPLES


def using_examples():
    return active_dir() == EXAMPLES


def load_settings():
    with open(active_dir() / "settings.json", encoding="utf-8") as fh:
        return json.load(fh)


def load_inventory():
    path = active_dir() / "inventory.py"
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
