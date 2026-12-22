"""Company job boards, with made-up answers from the four public APIs."""

import json
import urllib.error
from datetime import datetime, timedelta, timezone

import paths
import pytest
from conftest import load

GREENHOUSE = "https://boards-api.greenhouse.io/v1/boards/{}/jobs"
ASHBY = "https://api.ashbyhq.com/posting-api/job-board/{}"
LEVER = "https://api.lever.co/v0/postings/{}?mode=json"
WORKABLE = "https://apply.workable.com/api/v1/widget/accounts/{}"


def days_ago(n):
    return (datetime.now(timezone.utc) - timedelta(days=n)).date().isoformat()


def gh_job(id_, title, place="Remote - LATAM", updated=None):
    return {"id": id_, "title": title, "location": {"name": place},
            "updated_at": f"{updated or days_ago(1)}T09:00:00-05:00",
            "absolute_url": f"https://boards.example.com/jobs/{id_}"}


# ---------------------------------------------------------------- one reader per ATS

def test_greenhouse(watch, web):
    web[GREENHOUSE.format("acme")] = {"jobs": [gh_job(4110962009, "SRE", "LATAM", "2026-01-15")]}
    assert list(watch.greenhouse("acme")) == [{
        "id": "gh-acme-4110962009", "title": "SRE", "place": "LATAM", "date": "2026-01-15",
        "url": "https://boards.example.com/jobs/4110962009"}]


def test_greenhouse_without_a_location(watch, web):
    web[GREENHOUSE.format("acme")] = {"jobs": [{**gh_job(1, "SRE"), "location": None}]}
    assert next(watch.greenhouse("acme"))["place"] == ""


def test_ashby_joins_every_location_and_quotes_the_slug(watch, web):
    web[ASHBY.format("Acme%20Cloud")] = {"jobs": [{
        "id": "0a1b2c3d-1111-2222-3333-444455556666", "title": "SRE", "location": "Lisbon",
        "secondaryLocations": [{"location": "Montevideo"}, {"location": "Bogota"}],
        "publishedAt": "2026-01-15T10:00:00Z", "jobUrl": "https://boards.example.com/a"}]}
    job, = watch.ashby("Acme Cloud")
    assert job["place"] == "Lisbon / Montevideo / Bogota"
    assert job["id"] == "ashby-Acme Cloud-0a1b2c3d"
    assert job["date"] == "2026-01-15"


def test_ashby_accepts_missing_optional_fields(watch, web):
    web[ASHBY.format("acme")] = {"jobs": [{
        "id": "0a1b2c3d", "title": "SRE", "location": "Remote", "secondaryLocations": None,
        "publishedAt": None, "jobUrl": "https://boards.example.com/a"}]}
    job, = watch.ashby("acme")
    assert (job["place"], job["date"]) == ("Remote", "")


def test_lever_turns_milliseconds_into_a_date(watch, web):
    created = datetime(2026, 1, 15, 23, 30, tzinfo=timezone.utc).timestamp() * 1000
    posting = {"id": "9f8e7d6c-aaaa", "text": "SRE", "createdAt": created,
               "hostedUrl": "https://boards.example.com/l"}
    web[LEVER.format("acme")] = [
        {**posting, "categories": {"location": "Remote", "allLocations": ["Remote", "Lima"]}},
        {**posting, "categories": {"location": "Quito"}},
        {**posting, "categories": None},
    ]
    jobs = list(watch.lever("acme"))
    assert [j["place"] for j in jobs] == ["Remote / Lima", "Quito", ""]
    assert jobs[0]["id"] == "lever-acme-9f8e7d6c"
    assert jobs[0]["date"] == "2026-01-15"


def test_workable_merges_the_copies_of_a_job_per_country(watch, web):
    job = {"shortcode": "ABC123", "title": "SRE", "published_on": "2026-01-15"}
    web[WORKABLE.format("acme")] = {"jobs": [
        {**job, "country": "Uruguay"}, {**job, "country": "Peru"}, {**job, "country": "Peru"},
        {"shortcode": "XYZ789", "title": "Cloud Engineer", "country": None, "published_on": None}]}
    first, second = watch.workable("acme")
    assert first["place"] == "Uruguay / Peru"
    assert first["id"] == "workable-acme-ABC123"
    assert first["url"] == "https://apply.workable.com/acme/j/ABC123/"
    assert (second["place"], second["date"]) == ("", "")


# ---------------------------------------------------------------- which companies

@pytest.fixture
def boards(watch, monkeypatch, tmp_path):
    """Replaces companies.json and agencies.json."""
    def write(companies, agencies=None):
        folder = tmp_path / "boards"
        folder.mkdir(exist_ok=True)
        (folder / "companies.json").write_text(json.dumps(companies), encoding="utf-8")
        if agencies is not None:
            (folder / "agencies.json").write_text(json.dumps(agencies), encoding="utf-8")
        monkeypatch.setattr(watch, "HERE", folder)
    return write


ACME = {"name": "Acme Cloud", "ats": "greenhouse", "slug": "acme"}
GONE = {"name": "Gone Inc", "ats": "lever", "slug": "gone"}


def test_agencies_count_only_with_a_verified_slug_and_a_known_ats(watch, boards):
    boards([ACME], [
        {"name": "Good Agency", "ats": "lever", "slug": "good", "slug_verified": True},
        {"name": "Unverified", "ats": "lever", "slug": "maybe", "slug_verified": False},
        {"name": "Other ATS", "ats": "teamtailor", "slug": "other", "slug_verified": True},
        {"name": "Acme again", "ats": "greenhouse", "slug": "acme", "slug_verified": True},
    ])
    assert sorted(c["slug"] for c in watch.companies()) == ["acme", "good"]


def test_the_agencies_file_is_optional(watch, boards):
    boards([ACME])
    assert watch.companies() == [ACME]


# ---------------------------------------------------------------- the listing

@pytest.fixture
def listing(watch, boards, web, run_main):
    """Runs watch.py over one Greenhouse board and returns what it printed."""
    def run(jobs, *args):
        boards([ACME])
        web[GREENHOUSE.format("acme")] = {"jobs": jobs}
        return run_main(watch, *args).out
    return run


def test_only_open_jobs_of_the_role_are_listed(listing):
    out = listing([
        gh_job(1001, "Senior DevOps Engineer"),
        gh_job(1002, "Site Reliability Engineer", "Remote"),
        gh_job(1003, "Platform Engineer", ""),
        gh_job(1004, "DevOps Manager"),
        gh_job(1005, "Accountant"),
        gh_job(1006, "Cloud Engineer", "Berlin, Germany"),
        gh_job(1007, "Cloud Engineer", "Remote - US only"),
    ])
    assert [n for n in range(1001, 1008) if f"gh-acme-{n}" in out] == [1001, 1002, 1003]
    assert "Acme Cloud" in out
    assert "https://boards.example.com/jobs/1001" in out


def test_newest_first(listing):
    out = listing([gh_job(1, "DevOps A", updated="2026-01-01"), gh_job(2, "DevOps B", updated="2026-03-01"),
                   gh_job(3, "DevOps C", updated="2026-02-01")])
    assert out.index("DevOps B") < out.index("DevOps C") < out.index("DevOps A")


def test_days_keeps_the_recent_ones(listing):
    jobs = [gh_job(1, "DevOps new", updated=days_ago(2)), gh_job(2, "DevOps old", updated=days_ago(30))]
    out = listing(jobs, "--days", 7)
    assert "DevOps new" in out
    assert "DevOps old" not in out
    assert "DevOps old" in listing(jobs)


def test_seen_jobs_are_hidden_unless_asked_for(listing):
    paths.seen_log().write_text(json.dumps({"id": "gh-acme-1001", "note": ""}) + "\n\n", encoding="utf-8")
    jobs = [gh_job(1001, "DevOps seen"), gh_job(1002, "DevOps unseen")]
    out = listing(jobs)
    assert "DevOps seen" not in out
    assert "DevOps unseen" in out
    assert "DevOps seen" in listing(jobs, "--all")


def test_a_job_applied_to_through_linkedin_is_recognized(listing, sandbox):
    """Logged with LinkedIn's id: the board id only shows up in a note or a CV docstring."""
    cvs = sandbox.me / "cvs"
    cvs.mkdir(parents=True)
    (cvs / "cv_acme.py").write_text('"""Posting: https://boards.example.com/jobs/4110962009"""',
                                    encoding="utf-8")
    log = {"id": "38881", "note": "same as greenhouse 4110962010"}
    paths.seen_log().write_text(json.dumps(log) + "\n", encoding="utf-8")
    out = listing([gh_job(4110962009, "DevOps in a CV"), gh_job(4110962010, "DevOps in a note"),
                   gh_job(4110962011, "DevOps new")])
    assert "DevOps new" in out
    assert "DevOps in a" not in out


def test_the_user_settings_decide_the_role(sandbox, web, run_main, monkeypatch):
    """The same board for someone in another field and region."""
    settings = paths.load_settings()
    settings["filters"] |= {"role_regex": "data (engineer|analyst)", "exclude_role_regex": "junior",
                            "open_location_regex": "spain|madrid"}
    sandbox.me.mkdir()
    (sandbox.me / "PROFILE.md").write_text("# Jane Doe", encoding="utf-8")
    (sandbox.me / "settings.json").write_text(json.dumps(settings), encoding="utf-8")
    watch = load("jobs/boards/watch.py")
    monkeypatch.setattr(watch, "companies", lambda: [ACME])
    web[GREENHOUSE.format("acme")] = {"jobs": [
        gh_job(1, "Data Engineer", "Madrid"), gh_job(2, "Junior Data Engineer", "Madrid"),
        gh_job(3, "Data Analyst", "Remote - LATAM"), gh_job(4, "DevOps Engineer", "Madrid")]}
    out = run_main(watch).out
    assert [n for n in range(1, 5) if f"gh-acme-{n}" in out] == [1]


def test_a_board_that_is_down_does_not_stop_the_rest(watch, boards, web, run_main):
    boards([ACME, GONE])
    web[GREENHOUSE.format("acme")] = {"jobs": [gh_job(1001, "DevOps Engineer")]}
    web[LEVER.format("gone")] = urllib.error.URLError("not found")
    done = run_main(watch)
    assert "DevOps Engineer" in done.out
    assert "1 jobs; 2 boards" in done.err
    assert "no answer from: gone" in done.err


def test_probe_reports_each_slug(watch, boards, web, run_main):
    boards([ACME, GONE])
    web[GREENHOUSE.format("acme")] = {"jobs": [gh_job(1, "Accountant"), gh_job(2, "SRE")]}
    web[LEVER.format("gone")] = urllib.error.URLError("not found")
    acme, gone = run_main(watch, "--probe").out.splitlines()
    assert acme.startswith("ok")
    assert "2 jobs" in acme
    assert gone.startswith("FAIL")
    assert "gone" in gone
