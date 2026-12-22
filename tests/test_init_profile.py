"""The filters a new user starts with, for every field and region of presets.json."""

import json
import re
from urllib.parse import parse_qs, urlsplit

import paths
import pytest
from conftest import ROOT, load

PRESETS = json.loads((ROOT / "examples/presets.json").read_text(encoding="utf-8"))
FIELDS, REGIONS = PRESETS["fields"], PRESETS["regions"]

# Titles that share words with the field and are another job, or another level.
NOT_MINE = {
    "devops": ["DevOps Manager", "Software Engineer, Infrastructure", "Infrastructure Intern"],
    "backend": ["Backend Engineering Manager", "Frontend Software Engineer", "Embedded Software Engineer",
                "QA Software Engineer"],
    "frontend": ["Head of Frontend", "Full Stack Web Developer", "React Native Developer"],
    "fullstack": ["Director of Full Stack", "Mobile Software Engineer", "Software Engineer, ML"],
    "mobile": ["Mobile QA Engineer", "Mobile Marketing Specialist", "Android Test Engineer"],
    "data": ["Data Center Engineer", "Data Entry Clerk", "Head of Data Engineering"],
    "ml": ["AI Sales Engineer", "Machine Learning Intern", "AI Trainer"],
    "qa": ["QA Manager", "Manufacturing Quality Engineer", "Hardware Test Engineer"],
    "security": ["Security Guard", "Security Sales Engineer", "Director of Security"],
}

PLACES = {  # region -> (open to someone there, closed to them)
    "latam": (["Remote - LATAM", "Latin America", "Anywhere", "Remote"],
              ["Remote - US", "Berlin", "Austin"]),
    "north-america": (["Remote - US", "United States", "Toronto, Canada", "Remote (USA)", "Worldwide"],
                      ["Australia", "Remote - Europe", "Brussels", "LATAM", "Join us"]),
    "europe": (["Remote - Europe", "EMEA", "Remote (EU)", "Global"], ["Remote - US", "Reunion", "LATAM"]),
    "worldwide": (["Worldwide", "Anywhere", "Remote"], ["Remote - US", "Europe", "LATAM"]),
}


@pytest.fixture(scope="module")
def init_profile():
    return load("generator/init_profile.py")


def compiled(settings):
    return {k: re.compile(v, re.I) for k, v in settings["filters"].items() if k.endswith("_regex")}


def test_every_preset_is_covered_here():
    assert set(NOT_MINE) == set(FIELDS)
    assert set(PLACES) == set(REGIONS)


# ---------------------------------------------------------------- fields

@pytest.mark.parametrize("field", FIELDS)
def test_a_field_accepts_its_own_roles(init_profile, field):
    filters = compiled(init_profile.build_settings(field, "latam"))
    for role in FIELDS[field]["roles"]:
        for title in (role, f"Senior {role} (Remote)"):
            assert filters["role_regex"].search(title), title
            assert not filters["exclude_role_regex"].search(title), title


@pytest.mark.parametrize(("field", "title"), [(f, t) for f, titles in NOT_MINE.items() for t in titles])
def test_a_field_leaves_out_other_jobs(init_profile, field, title):
    filters = compiled(init_profile.build_settings(field, "latam"))
    assert not filters["role_regex"].search(title) or filters["exclude_role_regex"].search(title)


@pytest.mark.parametrize("field", FIELDS)
def test_the_analyzer_recognizes_the_roles_of_the_field(analyze, field):
    """own_roles and other_roles end up in the inventory analyze.py reads."""
    preset = FIELDS[field]
    for role in preset["roles"]:
        assert analyze._position(analyze.normalize(role), preset["own_roles"]) is not None, role
    assert not set(preset["own_roles"]) & set(preset["other_roles"])
    for alias in preset["own_roles"] + preset["other_roles"]:
        assert analyze.normalize(alias) == alias


@pytest.mark.parametrize("field", FIELDS)
def test_the_linkedin_searches_look_for_the_field(init_profile, field):
    settings = init_profile.build_settings(field, "europe")
    url = urlsplit(settings["linkedin"]["jobs_search_url"])
    query = parse_qs(url.query)
    assert url.hostname == "www.linkedin.com"
    assert query["f_TPR"] == ["r86400"]
    for role in FIELDS[field]["roles"]:
        assert role in query["keywords"][0]
    assert settings["linkedin"]["post_searches"]
    assert all(s.endswith("remote europe") for s in settings["linkedin"]["post_searches"])


# ---------------------------------------------------------------- regions

@pytest.mark.parametrize("region", REGIONS)
def test_a_region_opens_and_closes_the_right_places(init_profile, region):
    is_open = compiled(init_profile.build_settings("devops", region))["open_location_regex"]
    open_places, closed_places = PLACES[region]
    assert [p for p in open_places if not is_open.search(p)] == []
    assert [p for p in closed_places if is_open.search(p)] == []


@pytest.mark.parametrize("region", REGIONS)
def test_no_region_is_open_and_closed_at_once(init_profile, region):
    settings = init_profile.build_settings("devops", region)
    is_open = compiled(settings)["open_location_regex"]
    assert [r for r in settings["filters"]["closed_regions"] if is_open.search(r)] == []


def test_a_place_opens_with_and_without_accents(init_profile):
    is_open = compiled(init_profile.build_settings("data", "latam", ["Medellín"]))["open_location_regex"]
    assert is_open.search("Medellín, Colombia")
    assert is_open.search("Hybrid in Medellin")
    assert not is_open.search("Medford, Oregon")


def test_a_short_place_does_not_open_words_that_contain_it(init_profile):
    is_open = compiled(init_profile.build_settings("data", "latam", ["US", "Lima"]))["open_location_regex"]
    assert is_open.search("Remote, US")
    assert is_open.search("Lima, Peru")
    assert not is_open.search("Sydney, Australia")
    assert not is_open.search("Berlin. Join us!")
    assert not is_open.search("Limassol, Cyprus")


def test_the_country_of_the_user_is_never_a_closed_region(init_profile):
    settings = init_profile.build_settings("data", "worldwide", ["India"])
    assert "india" not in settings["filters"]["closed_regions"]
    assert "us" in settings["filters"]["closed_regions"]


# ---------------------------------------------------------------- the settings file

def test_no_value_of_the_example_candidate_is_left(init_profile):
    settings = init_profile.build_settings("backend", "latam", ["Colombia"])
    example = json.loads((ROOT / "examples/settings.json").read_text(encoding="utf-8"))
    assert set(settings["candidate"]) == set(example["candidate"])
    assert not any(settings["candidate"].values())
    assert settings["cv_upload_filename"] == ""
    assert settings["auto_submit"] is None, "the user has to decide"
    text = json.dumps(settings)
    for value in [*example["candidate"].values(), example["salary"]["remote"], "Uruguay", "Montevideo"]:
        assert value not in text


def test_it_creates_me_and_prints_what_goes_in_the_inventory(init_profile, run_main, sandbox):
    out = run_main(init_profile, "--field", "backend", "--region", "latam", "--place", "Bogotá").out
    settings = json.loads((sandbox.me / "settings.json").read_text(encoding="utf-8"))
    assert settings["targets"]["roles"] == FIELDS["backend"]["roles"]
    assert "bogotá" in settings["filters"]["open_location_regex"]
    assert (sandbox.me / "cvs").is_dir()
    assert (sandbox.me / "seen.jsonl").read_text(encoding="utf-8") == ""
    assert f"OWN_ROLES = {FIELDS['backend']['own_roles']!r}" in out
    assert paths.using_examples(), "the example stays active until there is a PROFILE.md"


def test_running_it_again_keeps_what_the_user_has(init_profile, run_main, sandbox):
    sandbox.me.mkdir()
    (sandbox.me / "settings.json").write_text('{"mine": 1}', encoding="utf-8")
    (sandbox.me / "seen.jsonl").write_text('{"id": "1"}\n', encoding="utf-8")
    out = run_main(init_profile, "--field", "data").out
    assert "already exists" in out
    assert (sandbox.me / "settings.json").read_text(encoding="utf-8") == '{"mine": 1}'
    assert (sandbox.me / "seen.jsonl").read_text(encoding="utf-8") == '{"id": "1"}\n'


def test_list_and_no_arguments_show_the_choices(repo):
    listed = repo.run("generator/init_profile.py", "--list")
    assert listed.returncode == 0
    for name in [*FIELDS, *REGIONS]:
        assert name in listed.stdout
    nothing = repo.run("generator/init_profile.py")
    assert nothing.returncode == 2
    assert not repo.me.exists()


def test_an_unknown_field_is_an_error(repo):
    done = repo.run("generator/init_profile.py", "--field", "astronaut")
    assert done.returncode == 2
    assert not repo.me.exists()


def test_it_runs_before_installing_anything(repo):
    done = repo.run("generator/init_profile.py", "--field", "qa", "--place", "Łódź",
                    packages=False, PYTHONIOENCODING="cp1252")
    assert done.returncode == 0, done.stderr
    assert (repo.me / "settings.json").exists()


def test_after_it_only_the_personal_answers_are_missing(repo):
    repo.run("generator/init_profile.py", "--field", "frontend")
    done = repo.run("generator/check_setup.py")
    assert done.returncode == 1
    assert "candidate is missing" in done.stdout
    assert "auto_submit" in done.stdout
    assert "filters is missing" not in done.stdout
    assert "linkedin is missing" not in done.stdout
