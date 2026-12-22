"""The gate the skill runs before every session, as the skill runs it."""

import json

import pytest
from conftest import PROFILE_FILES

SCRIPT = "generator/check_setup.py"


def edit(path, old, new):
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new), encoding="utf-8")


def change_settings(repo, change):
    path = repo.me / "settings.json"
    settings = json.loads(path.read_text(encoding="utf-8"))
    change(settings)
    path.write_text(json.dumps(settings), encoding="utf-8")


def test_a_fresh_clone_needs_onboarding(repo):
    done = repo.run(SCRIPT)
    assert done.returncode == 1
    assert "NEEDS ONBOARDING" in done.stdout
    for name in PROFILE_FILES:
        assert f"me/{name}" in done.stdout


def test_before_installing_it_says_so(repo):
    done = repo.run(SCRIPT, packages=False)
    assert done.returncode == 1
    assert "NEEDS INSTALL" in done.stdout
    assert "install.py" in done.stdout


def test_a_complete_profile_is_ready(complete_profile):
    done = complete_profile.run(SCRIPT)
    assert done.returncode == 0, done.stdout
    assert "READY" in done.stdout


@pytest.mark.parametrize("name", PROFILE_FILES)
def test_one_missing_file_is_enough_to_stop(complete_profile, name):
    (complete_profile.me / name).unlink()
    done = complete_profile.run(SCRIPT)
    assert done.returncode == 1
    assert f"me/{name}" in done.stdout


def test_values_copied_from_the_example_are_caught(complete_profile):
    edit(complete_profile.me / "inventory.py", "Harbor Savings", "Example Bank")
    done = complete_profile.run(SCRIPT)
    assert done.returncode == 1
    assert "me/inventory.py" in done.stdout
    assert "Example Bank" in done.stdout


def test_open_questions_are_caught(complete_profile):
    edit(complete_profile.me / "PROFILE.md", "## Contact", "TODO: ask for the dates\n\n## Contact")
    done = complete_profile.run(SCRIPT)
    assert done.returncode == 1
    assert "TODO" in done.stdout


def test_broken_settings_are_reported_not_raised(complete_profile):
    (complete_profile.me / "settings.json").write_text("{not json", encoding="utf-8")
    done = complete_profile.run(SCRIPT)
    assert done.returncode == 1
    assert "me/settings.json" in done.stdout
    assert "Traceback" not in done.stderr


@pytest.mark.parametrize(("section", "key"), [
    ("candidate", "email"), ("targets", "roles"), ("linkedin", "jobs_search_url"), ("filters", "role_regex")])
def test_an_empty_setting_is_named(complete_profile, section, key):
    change_settings(complete_profile, lambda s: s[section].update({key: ""}))
    done = complete_profile.run(SCRIPT)
    assert done.returncode == 1
    line, = (x for x in done.stdout.splitlines() if section in x)
    assert key in line


def test_one_salary_figure_is_enough(complete_profile):
    """Someone who only wants local jobs has no remote salary."""
    empty = dict.fromkeys(["remote", "english_posting", "local_net", "local_gross"], "")
    change_settings(complete_profile, lambda s: s["salary"].update(empty))
    done = complete_profile.run(SCRIPT)
    assert done.returncode == 1
    assert "salary" in done.stdout
    change_settings(complete_profile, lambda s: s["salary"].update(local_net="UYU 1/month"))
    assert complete_profile.run(SCRIPT).returncode == 0


def test_a_filter_that_does_not_compile_is_reported(complete_profile):
    change_settings(complete_profile, lambda s: s["filters"].update(role_regex="devops|(sre"))
    done = complete_profile.run(SCRIPT)
    assert done.returncode == 1
    assert "role_regex" in done.stdout
    assert "Traceback" not in done.stderr


def test_example_values_only_count_as_whole_words(complete_profile):
    """A real employer can contain the name of a made-up one."""
    edit(complete_profile.me / "inventory.py", "Northwind Hosting", "CloudCorp")
    assert complete_profile.run(SCRIPT).returncode == 0


@pytest.mark.parametrize("value", [None, "yes"])
def test_auto_submit_has_to_be_decided(complete_profile, value):
    """Whether to send without asking is the user's call: no default stands in for it."""
    change_settings(complete_profile, lambda s: s.update(auto_submit=value))
    done = complete_profile.run(SCRIPT)
    assert done.returncode == 1
    assert "auto_submit" in done.stdout


def test_auto_submit_off_is_a_valid_answer(complete_profile):
    change_settings(complete_profile, lambda s: s.update(auto_submit=False))
    assert complete_profile.run(SCRIPT).returncode == 0


def test_an_inventory_that_does_not_load_is_reported(complete_profile):
    (complete_profile.me / "inventory.py").write_text("NAME = ", encoding="utf-8")
    done = complete_profile.run(SCRIPT)
    assert done.returncode == 1
    assert "me/inventory.py" in done.stdout
    assert "Traceback" not in done.stderr


def test_a_base_cv_that_does_not_build_is_reported(complete_profile):
    edit(complete_profile.me / "cv_base.py", "SKILLS = [", "SKILLS = undefined_name + [")
    done = complete_profile.run(SCRIPT)
    assert done.returncode == 1
    assert "me/cv_base.py" in done.stdout


def test_a_base_cv_over_one_page_is_reported(complete_profile):
    with open(complete_profile.me / "cv_base.py", "a", encoding="utf-8") as fh:
        fh.write("\nEXPERIENCE = EXPERIENCE * 5\n")
    done = complete_profile.run(SCRIPT)
    assert done.returncode == 1
    assert "one page" in done.stdout
