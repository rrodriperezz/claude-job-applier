"""Which profile is active: the user's me/ or the made-up candidate of examples/."""

import json
import sys

import paths
import pytest


def write_profile(me):
    me.mkdir()
    (me / "PROFILE.md").write_text("# Profile of Jane Doe\n", encoding="utf-8")
    (me / "settings.json").write_text(json.dumps({"owner": "Jäne"}, ensure_ascii=False), encoding="utf-8")
    (me / "inventory.py").write_text('NAME = "Jane Doe"\n', encoding="utf-8")


def test_examples_are_active_until_there_is_a_profile(sandbox):
    assert paths.active_dir() == paths.EXAMPLES
    assert paths.using_examples()


def test_a_me_folder_without_a_profile_does_not_count(sandbox):
    """seen.jsonl or a generated CV can create me/ before the onboarding does."""
    paths.seen_log().write_text("", encoding="utf-8")
    assert sandbox.me.is_dir()
    assert paths.using_examples()


def test_the_profile_in_me_takes_over(sandbox):
    write_profile(sandbox.me)
    assert paths.active_dir() == sandbox.me
    assert not paths.using_examples()
    assert paths.load_settings() == {"owner": "Jäne"}
    assert paths.load_inventory().NAME == "Jane Doe"


def test_settings_saved_by_notepad_load(sandbox):
    write_profile(sandbox.me)
    (sandbox.me / "settings.json").write_text('{"owner": "Jäne"}', encoding="utf-8-sig")
    assert paths.load_settings() == {"owner": "Jäne"}


@pytest.fixture
def broken(sandbox, monkeypatch):
    """A profile with only PROFILE.md. Error messages name files from the root."""
    monkeypatch.setattr(paths, "ROOT", sandbox.me.parent)
    write_profile(sandbox.me)
    (sandbox.me / "settings.json").unlink()
    (sandbox.me / "inventory.py").unlink()
    return sandbox.me


@pytest.mark.parametrize(("load", "name"), [
    (paths.load_settings, "me/settings.json"), (paths.load_inventory, "me/inventory.py")])
def test_a_half_made_profile_says_which_file_is_missing(broken, load, name):
    with pytest.raises(SystemExit, match=f"{name} is missing.*check_setup.py"):
        load()


def test_settings_with_a_typo_say_where(broken):
    (broken / "settings.json").write_text('{\n  "owner": "Jane",\n}', encoding="utf-8")
    with pytest.raises(SystemExit, match=r"me/settings.json is not valid JSON \(line [23]"):
        paths.load_settings()


def test_example_settings_and_inventory_load(sandbox):
    assert paths.load_settings()["candidate"]["email"] == "alex.example@example.com"
    assert paths.load_inventory().NAME == "Alex Example"


def test_data_modules_in_me_shadow_the_examples(sandbox):
    sandbox.me.mkdir()
    (sandbox.me / "cv_base.py").write_text('NAME = "Jane Doe"\n', encoding="utf-8")
    paths.enable_data_imports()
    import cv_base
    assert cv_base.NAME == "Jane Doe"


def test_data_imports_skip_missing_folders_and_do_not_pile_up(sandbox):
    paths.enable_data_imports()
    paths.enable_data_imports()
    assert sys.path.count(str(paths.EXAMPLES)) == 1
    assert str(sandbox.me) not in sys.path


def test_the_seen_log_creates_its_folder(sandbox):
    log = paths.seen_log()
    assert log.parent.is_dir()
    assert log.name == "seen.jsonl"
