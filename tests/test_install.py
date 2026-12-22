"""install.py without installing anything: the real run is a CI job of its own.

Also the other half of the promise: any Python can run the scripts, because they hand
over to the .venv that install.py creates.
"""

import importlib.util
import os
import sys
import venv
from pathlib import Path

import pytest

BUILD = "generator/build_cv.py"
MINE = "---\nname: apply-to-jobs\n---\nMy own skill.\n"


@pytest.fixture
def home(tmp_path):
    folder = tmp_path / "home"
    folder.mkdir()
    return folder


@pytest.fixture
def install(repo, home):
    """Runs install.py with a made-up home folder and, unless told so, without uv."""
    def run(*args, path=""):
        return repo.run("install.py", *args, HOME=str(home), USERPROFILE=str(home), PATH=str(path))
    return run


@pytest.fixture
def uv(tmp_path):
    """A folder with a `uv` that always fails."""
    folder = tmp_path / "bin"
    folder.mkdir()
    if os.name == "nt":
        (folder / "uv.bat").write_text("@exit /b 3\n")
    else:
        (folder / "uv").write_text("#!/bin/sh\nexit 3\n")
        (folder / "uv").chmod(0o755)
    return folder


def files(folder):
    return {p.relative_to(folder).as_posix() for p in folder.rglob("*")
            if p.is_file() and "__pycache__" not in p.parts}


# ---------------------------------------------------------------- the steps

@pytest.mark.parametrize("has_uv", [True, False])
def test_dry_run_shows_the_steps_and_changes_nothing(install, repo, home, uv, has_uv):
    before = files(repo.root)
    done = install("--dry-run", "--global", path=uv if has_uv else "")
    assert done.returncode == 0, done.stderr
    assert ("uv venv" in done.stdout) is has_uv
    assert ("-m venv" in done.stdout) is not has_uv
    assert "requirements.txt" in done.stdout
    assert "build_cv.py cv_acme_sre --ats" in done.stdout
    assert "nothing was changed" in done.stdout
    assert files(repo.root) == before
    assert files(home) == set()


def test_a_step_that_fails_stops_with_an_explanation(install, uv):
    done = install(path=uv)
    assert done.returncode == 1
    assert "could not create the virtual environment" in done.stderr
    assert "2. Installing" not in done.stdout
    assert "Traceback" not in done.stderr


@pytest.fixture
def steps(repo, home, monkeypatch):
    """install.py as a module: records the commands instead of running them."""
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    spec = importlib.util.spec_from_file_location("install", repo.root / "install.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module.shutil, "which", lambda name: None)
    module.commands = []
    monkeypatch.setattr(module, "run", lambda command, dry_run, hint: module.commands.append(
        " ".join(map(str, command))))
    return module


def test_an_old_python_without_uv_says_what_to_install(steps, run_main, monkeypatch):
    monkeypatch.setattr(steps, "MIN_PYTHON", (99, 0))
    with pytest.raises(SystemExit, match=r"99\.0 or newer is needed.*python\.org.*uv"):
        run_main(steps)
    assert steps.commands == []


def test_a_working_environment_is_kept_and_a_foreign_one_replaced(steps, run_main, repo):
    python = steps.expected_python()
    python.parent.mkdir(parents=True)
    python.touch()
    assert "already there" in run_main(steps).out
    assert not any("-m venv" in c for c in steps.commands)

    python.unlink()
    other = repo.root / ".venv" / ("bin/python" if os.name == "nt" else "Scripts/python.exe")
    other.parent.mkdir(exist_ok=True)
    other.touch()
    assert "does not work on this system" in run_main(steps).out
    assert not other.exists()
    assert any("-m venv" in c for c in steps.commands)


# ---------------------------------------------------------------- the global skill

def test_global_writes_a_pointer_to_this_folder(steps, run_main, repo, home):
    run_main(steps, "--global")
    skill = home / ".claude/skills/apply-to-jobs/SKILL.md"
    text = skill.read_text(encoding="utf-8")
    original = (repo.root / ".claude/skills/apply-to-jobs/SKILL.md").read_text(encoding="utf-8")
    assert text.split("---")[1] == original.split("---")[1], "same name and description"
    assert f"{repo.root.as_posix()}/.claude/skills/apply-to-jobs/SKILL.md" in text
    run_main(steps, "--global")
    assert skill.read_text(encoding="utf-8") == text


def test_without_global_nothing_is_written_outside(steps, run_main, home):
    run_main(steps)
    assert files(home) == set()


def test_a_skill_of_someone_else_is_never_touched(steps, run_main, home):
    skill = home / ".claude/skills/apply-to-jobs/SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text(MINE, encoding="utf-8")
    with pytest.raises(SystemExit, match="already another skill"):
        run_main(steps, "--global")
    run_main(steps, "--uninstall")
    assert skill.read_text(encoding="utf-8") == MINE


def test_uninstall_undoes_it_and_keeps_the_user_data(steps, run_main, repo, home):
    run_main(steps, "--global")
    for name in [".venv/x", "me/PROFILE.md", "out/cv.pdf"]:
        (repo.root / name).parent.mkdir(exist_ok=True)
        (repo.root / name).write_text("x", encoding="utf-8")
    preview = run_main(steps, "--uninstall", "--dry-run").out
    assert ".venv" in preview
    assert (repo.root / ".venv/x").exists()
    assert files(home) != set()

    run_main(steps, "--uninstall")
    assert not (repo.root / ".venv").exists()
    assert not (home / ".claude/skills/apply-to-jobs").exists()
    assert (repo.root / "me/PROFILE.md").exists()
    assert (repo.root / "out/cv.pdf").exists()
    assert "Nothing to remove" in run_main(steps, "--uninstall").out


# ---------------------------------------------------------------- any Python works

@pytest.mark.parametrize("script", [
    [BUILD, "cv_base", "--ats"], ["generator/light_cv.py", "cv_base", "--ats"],
    ["generator/analyze.py", "examples/postings/acme_sre.txt"]])
def test_without_reportlab_or_venv_it_says_how_to_install(repo, script):
    done = repo.run(*script, packages=False)
    assert done.returncode == 1
    assert "python install.py" in done.stderr
    assert "Traceback" not in done.stderr


@pytest.mark.parametrize("script", [
    ["generator/analyze.py", "examples/postings/acme_sre.txt", "--report-only"],
    ["jobs/boards/watch.py", "--help"], ["jobs/boards/hn.py", "--help"],
    ["jobs/linkedin/contacts.py", "pending"]])
def test_what_draws_no_pdf_needs_no_install(repo, script):
    done = repo.run(*script, packages=False)
    assert done.returncode == 0, done.stderr


@pytest.fixture
def environment(repo):
    """A real .venv in the repo copy, borrowing the packages of this one."""
    def create(with_packages):
        folder = repo.root / ".venv"
        venv.create(folder, with_pip=False)
        site = next(folder.rglob("site-packages"))
        # Counts how many times this Python starts, and gives up at the fourth: a script
        # that keeps handing over to itself would otherwise fill the machine with processes.
        starts = repo.root / "starts.txt"
        (site / "limit.pth").write_text("import limit_starts\n", encoding="utf-8")
        (site / "limit_starts.py").write_text(
            f"import os\n"
            f"with open({str(starts)!r}, 'a') as log:\n"
            f"    log.write('x')\n"
            f"if os.path.getsize({str(starts)!r}) > 3:\n"
            f"    os._exit(99)\n", encoding="utf-8")
        if with_packages:
            packages = Path(importlib.util.find_spec("reportlab").origin).parents[1]
            (site / "borrowed.pth").write_text(str(packages), encoding="utf-8")
    return create


def test_the_scripts_hand_over_to_the_venv(repo, environment):
    environment(with_packages=True)
    done = repo.run(BUILD, "cv_base", "--ats", packages=False)
    assert done.returncode == 0, done.stderr
    assert "(1 page)" in done.stdout


def test_the_exit_code_comes_back_from_the_venv(repo, environment):
    environment(with_packages=True)
    assert repo.run(BUILD, "cv_nowhere", packages=False).returncode == 2


def test_a_venv_without_reportlab_is_not_a_loop(repo, environment):
    environment(with_packages=False)
    done = repo.run(BUILD, "cv_base", "--ats", packages=False)
    assert done.returncode == 1
    assert "python install.py" in done.stderr
    assert (repo.root / "starts.txt").read_text() == "x", "the .venv is tried once"


def test_this_suite_runs_on_a_supported_python():
    assert sys.version_info >= (3, 11)
