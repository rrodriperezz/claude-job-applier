"""The data files of the repo: company lists, the example profile and its settings."""

import json
import re
from collections import Counter
from urllib.parse import urlsplit

import paths
import pytest
from conftest import ROOT

ATS_WITH_A_READER = {"greenhouse", "ashby", "lever", "workable"}
OTHER_ATS = {"bamboohr", "eightfold", "hiringroom", "manatal", "own-site", "recruitee", "recruiterflow",
             "smartrecruiters", "teamtailor"}


def read_json(relative):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def repeated(values):
    return [value for value, times in Counter(values).items() if times > 1]


# ---------------------------------------------------------------- company lists

def test_companies_have_what_watch_needs():
    companies = read_json("jobs/boards/companies.json")
    assert companies
    for company in companies:
        assert set(company) == {"name", "ats", "slug"}, company
        assert all(isinstance(v, str) and v == v.strip() and v for v in company.values()), company
        assert company["ats"] in ATS_WITH_A_READER, company
        assert not re.search(r"[/?#]", company["slug"]), company


def test_no_company_board_is_listed_twice():
    boards = [(c["ats"], c["slug"].lower()) for c in read_json("jobs/boards/companies.json")]
    assert repeated(boards) == []


def test_agencies_are_well_formed():
    agencies = read_json("jobs/boards/agencies.json")
    assert repeated(a["name"].lower() for a in agencies) == []
    for agency in agencies:
        assert set(agency) == {"name", "careers_page", "ats", "slug", "slug_verified", "talent_pool_url",
                               "hires_in", "needs_account"}, agency
        assert agency["hires_in"] in {"uruguay", "latam", "some-countries", "unknown"}, agency
        assert agency["needs_account"] in {"yes", "no", "unknown"}, agency
        assert agency["ats"] is None or agency["ats"] in ATS_WITH_A_READER | OTHER_ATS, agency
        assert isinstance(agency["slug_verified"], bool), agency
        if agency["slug_verified"]:
            assert agency["ats"], agency
            assert agency["slug"], agency
        for url in (agency["careers_page"], agency["talent_pool_url"]):
            assert url is None or urlsplit(url).scheme == "https", agency


# ---------------------------------------------------------------- example settings

@pytest.fixture
def filters():
    raw = read_json("examples/settings.json")["filters"]
    return {name: re.compile(pattern, re.I) for name, pattern in raw.items() if name.endswith("_regex")}


@pytest.mark.parametrize(("title", "wanted"), [
    ("Senior DevOps Engineer", True),
    ("SRE", True),
    ("Site Reliability Engineer (LATAM)", True),
    ("Cloud Infrastructure Architect", True),
    ("Engineering Manager, DevOps", False),
    ("Full-Stack Software Engineer", False),
    ("Account Executive", False),
    ("Dressage Trainer", False),
])
def test_example_role_filters(filters, title, wanted):
    kept = filters["role_regex"].search(title) and not filters["exclude_role_regex"].search(title)
    assert bool(kept) is wanted


@pytest.mark.parametrize(("place", "wanted"), [
    ("Remote", True), ("Remote - LATAM", True), ("Montevideo, Uruguay", True), ("Anywhere", True),
    ("Remote - Germany", False), ("New York, NY", False),
])
def test_example_location_filter(filters, place, wanted):
    assert bool(filters["open_location_regex"].search(place)) is wanted


def test_the_example_search_url_is_a_linkedin_job_search():
    url = urlsplit(read_json("examples/settings.json")["linkedin"]["jobs_search_url"])
    assert url.hostname == "www.linkedin.com"
    assert url.path.startswith("/jobs/")


# ---------------------------------------------------------------- example profile

@pytest.fixture
def inventory(sandbox):
    return paths.load_inventory()


def test_every_technology_named_in_the_inventory_exists(inventory):
    named = set(inventory.DEFAULT_SKILLS)
    for job in inventory.JOBS:
        for bullet in job["bullets"]:
            named |= set(bullet["tech"])
    assert named <= set(inventory.TECHNOLOGIES)


def test_aliases_can_match_a_normalized_posting(inventory, analyze):
    """The posting is lowercase and without accents: any other alias never matches."""
    aliases = [a for _, _, names in inventory.TECHNOLOGIES.values() for a in names]
    for group in (inventory.MISSING, inventory.LIMITED, inventory.FAR_COUNTRIES):
        aliases += [a for names in group.values() for a in names]
    aliases += [a for _, names in inventory.LOCATION_BLOCKERS for a in names]
    aliases += [*inventory.GOOD_LOCATIONS, *inventory.OWN_ROLES, *inventory.OTHER_ROLES,
                *inventory.ENGLISH_BLOCKERS, *inventory.ENGLISH_WARNINGS]
    assert [a for a in aliases if analyze.normalize(a) != a] == []


def test_nothing_is_both_known_and_missing(inventory):
    known = {a for _, _, names in inventory.TECHNOLOGIES.values() for a in names}
    missing = {a.strip() for names in inventory.MISSING.values() for a in names}
    assert known & missing == set()


def test_levels_go_from_one_to_five(inventory):
    assert {level for level, _, _ in inventory.TECHNOLOGIES.values()} <= {1, 2, 3, 4, 5}


def test_the_example_posting_shows_a_good_match_with_gaps(analyze):
    """It is the first thing a new user runs: it has to show what the tool does."""
    posting = (paths.EXAMPLES / "postings/acme_sre.txt").read_text(encoding="utf-8")
    result = analyze.analyze(posting)
    assert result["score"] >= 7
    assert result["blockers"] == []
    assert "datadog" in result["gaps"]
    assert result["english"]
