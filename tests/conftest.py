"""Shared fixtures.

Nothing here touches the real `me/` or `out/`, and nothing reaches the network:

- `sandbox` points the active profile and the output folder at a temporary folder,
  for tests that call the code directly.
- `repo` is a throwaway copy of the scripts, for tests that run them as a user does.
- `web` answers HTTP requests from a dictionary.
"""

import importlib.util
import io
import json
import os
import shutil
import socket
import subprocess
import sys
import urllib.request
from pathlib import Path
from types import SimpleNamespace

import paths
import pypdfium2
import pytest

ROOT = Path(__file__).resolve().parent.parent
PROFILE_FILES = ("PROFILE.md", "settings.json", "inventory.py", "cv_base.py")


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """Fails the test on any real connection.

    pytest.fail raises a BaseException, so code that swallows every Exception (one
    job board down does not stop the rest) cannot hide it.
    """
    def refuse(*args, **kwargs):
        pytest.fail(f"a test tried to reach the network: {args}")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    monkeypatch.setattr(socket, "getaddrinfo", refuse)


@pytest.fixture(autouse=True)
def sandbox(tmp_path, monkeypatch):
    """An empty me/ and out/ for the test, with the real examples/ as fallback."""
    me, out = tmp_path / "me", tmp_path / "out"
    monkeypatch.setattr(paths, "ME", me)
    monkeypatch.setattr(paths, "OUT", out)
    monkeypatch.setattr(paths, "DATA_DIRS", [me / "cvs", me, paths.EXAMPLES])

    # Scripts extend sys.path and import data modules by bare name.
    monkeypatch.setattr(sys, "path", list(sys.path))
    before = set(sys.modules)
    yield SimpleNamespace(me=me, out=out)
    for name in set(sys.modules) - before:
        if name.startswith("cv_"):
            del sys.modules[name]


def load(relative):
    """Imports a script from its path, fresh: several read the settings on import."""
    path = ROOT / relative
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def analyze(sandbox):
    return load("generator/analyze.py")


@pytest.fixture
def build_cv(sandbox):
    return load("generator/build_cv.py")


@pytest.fixture
def watch(sandbox):
    return load("jobs/boards/watch.py")


@pytest.fixture
def hn(sandbox):
    return load("jobs/boards/hn.py")


@pytest.fixture
def run_main(monkeypatch, capsys):
    """Calls module.main() with command-line arguments and returns what it printed."""
    def run(module, *args):
        monkeypatch.setattr(sys, "argv", [module.__name__, *map(str, args)])
        module.main()
        return capsys.readouterr()
    return run


@pytest.fixture
def pdf_text():
    """What a reader, or an ATS, gets out of a PDF, on one line."""
    def read(path):
        document = pypdfium2.PdfDocument(path)
        try:
            pages = [document[i].get_textpage().get_text_range() for i in range(len(document))]
        finally:
            document.close()
        return " ".join(" ".join(pages).split())
    return read


class Web(dict):
    """Part of a URL -> JSON payload, or an exception to raise. Records the requests."""

    def __init__(self):
        super().__init__()
        self.requested = []

    def open(self, request, timeout=None):
        url = getattr(request, "full_url", request)
        self.requested.append(url)
        answers = [answer for part, answer in self.items() if part in url]
        if len(answers) != 1:
            pytest.fail(f"{len(answers)} answers prepared for {url}")
        answer = answers[0]
        if isinstance(answer, Exception):
            raise answer
        return io.BytesIO(json.dumps(answer).encode())


@pytest.fixture
def web(monkeypatch):
    fake = Web()
    monkeypatch.setattr(urllib.request, "urlopen", fake.open)
    return fake


@pytest.fixture
def repo(tmp_path):
    """A copy of the scripts and the example profile, with a runner for them."""
    copy = tmp_path / "repo"
    ignore = shutil.ignore_patterns("__pycache__", "fonts")
    for folder in ("generator", "examples", "jobs", ".claude/skills"):
        shutil.copytree(ROOT / folder, copy / folder, ignore=ignore)
    for name in ("install.py", "requirements.txt"):
        shutil.copy(ROOT / name, copy)

    def run(script, *args, packages=True, **env):
        """packages=False runs it with a Python that has no ReportLab, as before installing."""
        python = [sys.executable] if packages else [sys.executable, "-S"]
        return subprocess.run(
            [*python, str(copy / script), *map(str, args)],
            cwd=copy, env={**os.environ, "PYTHONIOENCODING": "utf-8", **env},
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)

    return SimpleNamespace(root=copy, me=copy / "me", out=copy / "out", run=run)


@pytest.fixture
def complete_profile(repo):
    """Fills repo/me/ the way a finished onboarding does: no example value left."""
    values = {
        "alex.example@example.com": "jane.doe@example.com",
        "AlexExample": "JaneDoe",
        "Alex Example": "Jane Doe",
        "your-username": "jane-doe-demo",
        "+1 555 0100": "+1 555 0199",
        "Example Bank": "Harbor Savings",
        "CloudCo": "Northwind Hosting",
        "Example University": "Harbor College",
    }
    leftovers = load("generator/check_setup.py").PLACEHOLDERS
    values |= {p: "Filled in" for p in leftovers if p not in values}

    repo.me.mkdir()
    for name in PROFILE_FILES:
        text = (repo.root / "examples" / name).read_text(encoding="utf-8")
        for old, new in values.items():
            text = text.replace(old, new)
        (repo.me / name).write_text(text, encoding="utf-8")
    return repo
