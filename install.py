#!/usr/bin/env python3
"""
Sets up claude-job-applier on Windows, macOS or Linux.

    python install.py              # create .venv, install the PDF tools and test them
    python install.py --global     # also make the skill available outside this folder
    python install.py --dry-run    # show what it would do, change nothing
    python install.py --uninstall  # undo the two above; your data in me/ is kept

Everything stays inside this folder, except the small file that --global writes
to ~/.claude/skills/apply-to-jobs/. Uses uv when it is installed, and Python's
own venv and pip when it is not. Standard library only.
"""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"
REQUIREMENTS = ROOT / "requirements.txt"
SKILL = ROOT / ".claude" / "skills" / "apply-to-jobs" / "SKILL.md"
GLOBAL_SKILL = Path.home() / ".claude" / "skills" / "apply-to-jobs" / "SKILL.md"
MIN_PYTHON = (3, 11)
# Written into the global file, so --uninstall never deletes one it did not write.
MARK = "<!-- written by claude-job-applier/install.py -->"


def fail(message):
    sys.exit("\nError: " + message)


def short(part):
    """Path as the user would type it from this folder."""
    path = Path(str(part))
    if path.is_absolute():
        try:
            return path.relative_to(ROOT).as_posix()
        except ValueError:
            return path.stem
    return str(part)


def run(command, dry_run, hint):
    # flush: otherwise the output of the command shows up before this line.
    print("  $ " + " ".join(short(c) for c in command), flush=True)
    if dry_run:
        return
    try:
        code = subprocess.call([str(c) for c in command], cwd=str(ROOT))
    except OSError as err:
        fail("could not run {}: {}".format(command[0], err))
    if code != 0:
        fail(hint)


def venv_python():
    for rel in ("Scripts/python.exe", "bin/python"):
        if (VENV / rel).exists():
            return VENV / rel
    return None


def expected_python():
    return VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def create_venv(uv, dry_run):
    if venv_python() == expected_python():
        print("1. Virtual environment: .venv is already there")
        return
    print("1. Creating the virtual environment in .venv")
    if VENV.exists():
        # Copied from another system, or half made: it cannot be repaired.
        print("  (the existing .venv does not work on this system: replacing it)")
        if not dry_run:
            shutil.rmtree(str(VENV))
    if uv:
        # uv downloads a suitable Python by itself when there is none.
        run([uv, "venv", "--quiet", "--python", ">={}.{}".format(*MIN_PYTHON), VENV], dry_run,
            "uv could not create the virtual environment.")
    elif sys.version_info < MIN_PYTHON:
        fail("this is Python {}.{} and {}.{} or newer is needed. Install it from "
             "https://www.python.org/downloads/, or install uv (https://docs.astral.sh/uv/), "
             "which brings its own.".format(*(sys.version_info[:2] + MIN_PYTHON)))
    else:
        run([sys.executable, "-m", "venv", VENV], dry_run,
            "Python could not create the virtual environment. On Debian and Ubuntu run "
            "`sudo apt install python3-venv` and try again.")


def install_requirements(uv, dry_run):
    print("2. Installing the PDF tools (reportlab, pypdfium2, pillow)")
    python = expected_python()
    if uv:
        command = [uv, "pip", "install", "--quiet", "--python", python, "-r", REQUIREMENTS]
    else:
        command = [python, "-m", "pip", "install", "--quiet", "--disable-pip-version-check",
                   "-r", REQUIREMENTS]
    run(command, dry_run, "the packages could not be installed. Check your internet connection "
                          "(or your company's proxy) and run install.py again.")


def test_generator(dry_run):
    print("3. Building the example CV, to check that it works")
    run([expected_python(), ROOT / "generator" / "build_cv.py", "cv_acme_sre", "--ats"], dry_run,
        "the example CV could not be built. Run `python install.py --uninstall` and install again; "
        "if it keeps failing, open an issue with the text above.")


def front_matter(text):
    return text.split("---", 2)[1]


def install_global_skill(dry_run):
    """A pointer to the skill in this folder, so `git pull` updates it too."""
    print("4. Making the skill available in every folder")
    print("  writes " + str(GLOBAL_SKILL))
    if GLOBAL_SKILL.exists() and MARK not in GLOBAL_SKILL.read_text(encoding="utf-8"):
        fail("there is already another skill there. Move it away and run this again.")
    if dry_run:
        return
    repo = ROOT.as_posix()
    GLOBAL_SKILL.parent.mkdir(parents=True, exist_ok=True)
    GLOBAL_SKILL.write_text(
        "---{}---\n\n{}\n\n"
        "The repository of this skill is at `{repo}`. Read\n"
        "`{repo}/.claude/skills/apply-to-jobs/SKILL.md` and follow it, running every\n"
        "command from `{repo}`.\n".format(
            front_matter(SKILL.read_text(encoding="utf-8")), MARK, repo=repo),
        encoding="utf-8")


def uninstall(dry_run):
    done = False
    if VENV.exists():
        print("Removing " + str(VENV))
        done = True
        if not dry_run:
            shutil.rmtree(str(VENV))
    if GLOBAL_SKILL.exists() and MARK in GLOBAL_SKILL.read_text(encoding="utf-8"):
        print("Removing " + str(GLOBAL_SKILL))
        done = True
        if not dry_run:
            GLOBAL_SKILL.unlink()
            if not any(GLOBAL_SKILL.parent.iterdir()):
                GLOBAL_SKILL.parent.rmdir()
    if not done:
        print("Nothing to remove.")
    print("Your profile and CVs (me/ and out/) are untouched: delete them by hand if you want.")


def main():
    ap = argparse.ArgumentParser(description="Set up claude-job-applier.")
    ap.add_argument("--global", dest="everywhere", action="store_true",
                    help="also make the skill available outside this folder (~/.claude/skills)")
    ap.add_argument("--dry-run", action="store_true", help="show the steps, change nothing")
    ap.add_argument("--uninstall", action="store_true",
                    help="remove .venv and the global skill; keep your data")
    args = ap.parse_args()

    if args.uninstall:
        uninstall(args.dry_run)
        return

    uv = shutil.which("uv")
    create_venv(uv, args.dry_run)
    install_requirements(uv, args.dry_run)
    test_generator(args.dry_run)
    if args.everywhere:
        install_global_skill(args.dry_run)
    if args.dry_run:
        print("\nDry run: nothing was changed.")
        return
    where = "any folder" if args.everywhere else "this folder"
    print("\nDone. Now open Claude Code in {} with your browser connected:\n\n"
          "    claude --chrome\n\n"
          "and say:  set up my job search\n".format(where))


if __name__ == "__main__":
    main()
