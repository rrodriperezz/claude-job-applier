# -*- coding: utf-8 -*-
"""
Says whether your profile is ready to apply, or what is still missing.

    python generator/check_setup.py

Prints NEEDS INSTALL (run install.py), NEEDS ONBOARDING (see ONBOARDING.md) or
READY. Exit code 0 only when READY. The skill runs it before every session.
Any Python works: it needs no virtual environment.
"""

import importlib.util
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import paths  # noqa: E402

FILES = ("PROFILE.md", "settings.json", "inventory.py", "cv_base.py")

# Values that only exist in the example profile: finding one in me/ means a
# field was copied and never replaced.
PLACEHOLDERS = ["Alex Example", "alex.example@example.com", "your-username", "+1 555 0100",
                "Example Bank", "CloudCo", "Example University"]

SETTINGS_KEYS = {
    "candidate": ["first_name", "last_name", "email", "phone", "linkedin_url", "location",
                  "work_authorization", "notice_period"],
    "targets": ["roles", "work_modes"],
    "linkedin": ["jobs_search_url", "easy_apply_daily_cap"],
    "filters": ["role_regex", "exclude_role_regex", "open_location_regex"],
}
# One figure is enough: someone who only wants local jobs has no remote salary.
SALARY_KEYS = ["remote", "english_posting", "local_net", "local_gross"]


def _placeholders_in(text):
    return [p for p in PLACEHOLDERS if re.search(rf"(?<!\w){re.escape(p)}(?!\w)", text)]


def _check_settings(path):
    try:
        s = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as err:
        return [f"me/settings.json does not parse (line {err.lineno}, column {err.colno}): "
                f"{err.msg}"]
    problems = []
    for section, keys in SETTINGS_KEYS.items():
        empty = [k for k in keys if not (s.get(section) or {}).get(k)]
        if empty:
            problems.append(f"me/settings.json: {section} is missing {', '.join(empty)}")
    if not any((s.get("salary") or {}).get(k) for k in SALARY_KEYS):
        problems.append("me/settings.json: salary has no figure "
                        f"(fill at least one of {', '.join(SALARY_KEYS)})")
    for name, value in (s.get("filters") or {}).items():
        if name.endswith("_regex") and value:
            try:
                re.compile(value)
            except re.error as err:
                problems.append(f"me/settings.json: filters.{name} is not a valid regular "
                                f"expression: {err}")
    if not s.get("cv_upload_filename"):
        problems.append("me/settings.json: cv_upload_filename is empty")
    if not isinstance(s.get("auto_submit"), bool):
        problems.append("me/settings.json: auto_submit must be true or false (ask the user)")
    return problems


def _check_inventory(path):
    try:
        spec = importlib.util.spec_from_file_location("inventory", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    except Exception as err:
        return [f"me/inventory.py does not load: {err}"]
    return [f"me/inventory.py: {attr} is empty"
            for attr in ("NAME", "TECHNOLOGIES", "JOBS", "MISSING", "OWN_ROLES")
            if not getattr(mod, attr, None)]


def _check_cv_base():
    r = subprocess.run([sys.executable, os.path.join(HERE, "build_cv.py"), "cv_base", "--ats"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        last = (r.stderr.strip() or r.stdout.strip() or "unknown error").splitlines()[-1]
        return [f"me/cv_base.py does not build: {last}"]
    if "(1 page)" not in r.stdout:
        return [f"me/cv_base.py does not fit on one page: {r.stdout.strip()}"]
    return []


def check():
    """List of what is missing or wrong in me/. Empty when it is ready."""
    me = paths.ME
    problems = [f"me/{name} is missing" for name in FILES if not (me / name).exists()]

    for name in FILES:
        if (me / name).exists():
            text = (me / name).read_text(encoding="utf-8")
            left = _placeholders_in(text)
            if left:
                problems.append(f"me/{name} still has example values: {', '.join(left)}")
            if name == "PROFILE.md" and "TODO:" in text:
                problems.append(f"me/PROFILE.md has {text.count('TODO:')} open question(s) "
                                "marked TODO:")

    if (me / "settings.json").exists():
        problems += _check_settings(me / "settings.json")
    if (me / "inventory.py").exists():
        problems += _check_inventory(me / "inventory.py")
    if (me / "cv_base.py").exists():
        problems += _check_cv_base()
    return problems


def main():
    if not paths.has_reportlab() and paths.venv_python() is None:
        print(f"NEEDS INSTALL: the PDF tools are not set up yet. {paths.INSTALL_HINT}")
        return 1
    problems = check()
    if not problems:
        print("READY: me/ is complete. Apply with the user's profile.")
        return 0
    print("NEEDS ONBOARDING (see ONBOARDING.md):")
    for p in problems:
        print(f"  - {p}")
    if not any((paths.ME / name).exists() for name in FILES):
        print("Nothing is set up yet: start at step 1 of ONBOARDING.md.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
