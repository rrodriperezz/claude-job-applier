# -*- coding: utf-8 -*-
"""
Says whether your profile is ready to apply, or what the onboarding still has to do.

    python generator/check_setup.py

Exit code 0 when me/ is complete, 1 otherwise. The skill runs it before every
session; see ONBOARDING.md.
"""

import importlib.util
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import paths  # noqa: E402

# Values that only exist in the example profile: finding one in me/ means a
# field was copied and never replaced.
PLACEHOLDERS = ["Alex Example", "alex.example@example.com", "your-username", "+1 555 0100",
                "Example Bank", "CloudCo", "Example University"]

SETTINGS_KEYS = {
    "candidate": ["first_name", "last_name", "email", "phone", "linkedin_url", "location",
                  "work_authorization", "notice_period"],
    "salary": ["remote", "published_range"],
    "targets": ["roles", "work_modes"],
    "linkedin": ["jobs_search_url", "easy_apply_daily_cap"],
    "filters": ["role_regex", "exclude_role_regex", "open_location_regex"],
}


def check():
    problems = []
    me = paths.ME

    for name in ("PROFILE.md", "settings.json", "inventory.py", "cv_base.py"):
        if not (me / name).exists():
            problems.append(f"me/{name} is missing")

    for name in ("PROFILE.md", "settings.json", "inventory.py", "cv_base.py"):
        f = me / name
        if f.exists():
            text = f.read_text(encoding="utf-8")
            left = [p for p in PLACEHOLDERS if p in text]
            if left:
                problems.append(f"me/{name} still has example values: {', '.join(left)}")
            if name == "PROFILE.md" and "TODO" in text:
                problems.append("me/PROFILE.md has TODO marks: questions still open")

    f = me / "settings.json"
    if f.exists():
        try:
            s = json.loads(f.read_text(encoding="utf-8"))
        except json.JSONDecodeError as err:
            problems.append(f"me/settings.json does not parse: {err}")
        else:
            for section, keys in SETTINGS_KEYS.items():
                for k in keys:
                    if not (s.get(section) or {}).get(k):
                        problems.append(f"me/settings.json: {section}.{k} is empty")
            for k in ("cv_upload_filename",):
                if not s.get(k):
                    problems.append(f"me/settings.json: {k} is empty")
            if not isinstance(s.get("auto_submit"), bool):
                problems.append("me/settings.json: auto_submit must be true or false "
                                "(ask the user)")

    f = me / "inventory.py"
    if f.exists():
        try:
            spec = importlib.util.spec_from_file_location("inventory", f)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            for attr in ("NAME", "TECHNOLOGIES", "JOBS", "MISSING", "OWN_ROLES"):
                if not getattr(mod, attr, None):
                    problems.append(f"me/inventory.py: {attr} is empty")
        except Exception as err:
            problems.append(f"me/inventory.py does not load: {err}")

    if (me / "cv_base.py").exists():
        r = subprocess.run([sys.executable, os.path.join(HERE, "build_cv.py"), "cv_base", "--ats"],
                           capture_output=True, text=True)
        if r.returncode != 0:
            problems.append(f"me/cv_base.py does not build: {r.stdout.strip()} {r.stderr.strip()}")
        elif "(1 page)" not in r.stdout:
            problems.append(f"me/cv_base.py does not fit on one page: {r.stdout.strip()}")
    return problems


def main():
    problems = check()
    if not problems:
        print("READY: me/ is complete. Apply with the user's profile.")
        return 0
    print("NEEDS ONBOARDING (see ONBOARDING.md):")
    for p in problems:
        print(f"  - {p}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
