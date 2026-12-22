"""What is versioned: no personal data, no secrets, and docs that match the files."""

import re
import subprocess

import pytest
from conftest import ROOT

BINARY = {".png", ".gif", ".mp4", ".pdf", ".ttf"}

SECRETS = {
    "GitHub token": r"\b(gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})",
    "Anthropic or OpenAI key": r"\bsk-[A-Za-z0-9_-]{20,}",
    "AWS access key": r"\b(AKIA|ASIA)[0-9A-Z]{16}\b",
    "Google API key": r"\bAIza[0-9A-Za-z_-]{35}",
    "Slack token or webhook": r"\bxox[abeprs]-[A-Za-z0-9-]{10,}|hooks\.slack\.com/services/T\w+",
    "private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "JSON web token": r"\beyJ[A-Za-z0-9_-]{15,}\.eyJ[A-Za-z0-9_-]{15,}\.",
}


@pytest.fixture(scope="module")
def tracked():
    """Paths of the versioned files, relative to the root."""
    try:
        done = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                              cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True)
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("not a git checkout")
    return [name for name in done.stdout.split("\0") if name and (ROOT / name).is_file()]


@pytest.fixture(scope="module")
def texts(tracked):
    return {name: (ROOT / name).read_text(encoding="utf-8")
            for name in tracked if (ROOT / name).suffix not in BINARY}


# ---------------------------------------------------------------- nothing personal

def test_no_personal_file_is_versioned(tracked):
    personal = re.compile(r"^(me|out)/|(^|/)(seen\.jsonl|contacts\.db|\.env)$|\.(pdf|docx?|ttf)$", re.I)
    assert [name for name in tracked if personal.search(name)] == []


@pytest.mark.parametrize("path", ["me/PROFILE.md", "me/cvs/cv_x.py", "me/contacts.db", "me/seen.jsonl",
                                  "out/x.pdf", ".venv/x", "generator/fonts/segoeui.ttf",
                                  ".claude/settings.local.json"])
def test_personal_paths_are_ignored(tracked, path):
    done = subprocess.run(["git", "check-ignore", "-q", path], cwd=ROOT, check=False)
    assert done.returncode == 0


def test_the_skill_is_versioned(tracked):
    assert ".claude/skills/apply-to-jobs/SKILL.md" in tracked


@pytest.mark.parametrize("kind", SECRETS)
def test_no_secret_is_versioned(texts, kind):
    assert [name for name, text in texts.items() if re.search(SECRETS[kind], text)] == []


@pytest.mark.parametrize(("kind", "sample"), [
    ("GitHub token", "ghp_" + "a1" * 18),
    ("Anthropic or OpenAI key", "sk-" + "ant-" + "a1" * 20),
    ("AWS access key", "AKIA" + "A1" * 8),
    ("private key", "-----BEGIN " + "RSA PRIVATE KEY-----"),
])
def test_the_secret_patterns_do_match(kind, sample):
    assert re.search(SECRETS[kind], f'token = "{sample}"')


def test_every_email_is_a_made_up_one(texts):
    found = {(name, address) for name, text in texts.items()
             for address in re.findall(r"[\w.+-]+@[\w-]+(?:\.[a-z]{2,})+\b", text)}
    assert {(name, a) for name, a in found if not re.search(r"@([\w-]+\.)*example\.com$", a)} == set()


# ---------------------------------------------------------------- docs

def test_claude_and_agents_say_the_same(texts):
    """AGENTS.md is CLAUDE.md for other agents: only the title and the first line differ."""
    claude, agents = (texts[name].splitlines()[3:] for name in ("CLAUDE.md", "AGENTS.md"))
    assert claude == agents


def test_the_docs_link_to_files_that_exist(texts):
    broken = []
    for name in (n for n in texts if n.endswith(".md")):
        targets = re.findall(r"\]\(([^)\s]+)\)|(?:src|srcset|href)=\"([^\"]+)\"", texts[name])
        for target in (a or b for a, b in targets):
            if re.match(r"[a-z]+:|#", target):
                continue
            if not (ROOT / name).parent.joinpath(target.split("#")[0]).exists():
                broken.append((name, target))
    assert broken == []


def test_the_commands_in_the_docs_name_real_scripts(texts):
    """Catches a renamed script that the docs, or the skill, still call by its old name."""
    called = {(name, script) for name, text in texts.items() if name.endswith((".md", ".py"))
              for script in re.findall(r"\b((?:generator|jobs)/[\w/]+\.(?:py|js|json)|install\.py)\b", text)}
    assert called
    assert [(name, script) for name, script in called if not (ROOT / script).exists()] == []


def test_the_options_in_the_docs_exist(texts):
    commands = {(name, script, option) for name, text in texts.items() if name.endswith(".md")
                for script, rest in re.findall(r"python3? ([\w/]+\.py)([^`\n#]*)", text)
                for option in re.findall(r"(?<!\S)--[a-z-]+", rest)}
    assert len(commands) > 5
    # light_cv.py hands its options over to build_cv.py.
    source = {script: texts["generator/build_cv.py" if script.endswith("light_cv.py") else script]
              for _, script, _ in commands}
    assert [(n, s, o) for n, s, o in commands if f'"{o}"' not in source[s]] == []


# ---------------------------------------------------------------- the skill

@pytest.fixture(scope="module")
def skill(texts):
    """(folder, frontmatter, body) of the only SKILL.md."""
    (name, text), = ((n, t) for n, t in texts.items() if n.endswith("SKILL.md"))
    head = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    assert head, "SKILL.md has to start with a frontmatter block"
    fields = dict(line.split(": ", 1) for line in head[1].splitlines())
    return (ROOT / name).parent.name, fields, head[2]


def test_the_skill_name_matches_its_folder(skill):
    folder, fields, _ = skill
    assert fields["name"] == folder
    assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", folder)


def test_the_skill_description_can_be_parsed(skill):
    """An unquoted YAML value breaks on ': ' and ' #', and skills cap it at 1,024 characters."""
    description = skill[1]["description"]
    assert 0 < len(description) <= 1024
    if description[0] not in "\"'":
        assert not re.search(r": | #", description)


def test_the_skill_only_names_docs_that_exist(skill):
    """Files of me/ do not exist until the onboarding writes them."""
    named = set(re.findall(r"(?<![\w/])([A-Z]+\.md)\b", skill[2]))
    assert {"APPLYING.md", "ONBOARDING.md"} <= named
    assert [doc for doc in named if not (ROOT / doc).exists()] == []


def test_the_skill_finds_the_repo_from_its_own_folder(texts):
    """Its text says the repository is three folders above it."""
    name, = (n for n in texts if n.endswith("SKILL.md"))
    assert "${CLAUDE_SKILL_DIR}/../../.." in texts[name]
    assert (ROOT / name).parents[3] == ROOT
