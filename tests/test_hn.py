"""Hacker News "Who is hiring?", with a made-up thread. Default settings: DevOps, LATAM."""

import json
import re

import paths
import pytest
from conftest import load

SEARCH, ITEMS = "/search_by_date", "/items/"
OPEN_JOB = "Acme Cloud | DevOps Engineer | REMOTE (Worldwide)"


@pytest.fixture
def thread(hn, web, run_main):
    """Runs hn.py over a thread with these comments (id -> HTML text)."""
    def run(comments, *args):
        web[SEARCH] = {"hits": [
            {"title": "Ask HN: Who wants to be hired? (January 2026)", "objectID": "9",
             "created_at": "2026-01-02"},
            {"title": "Ask HN: Who is hiring? (January 2026)", "objectID": "8", "created_at": "2026-01-02"},
            {"title": "Ask HN: Who is hiring? (December 2025)", "objectID": "7", "created_at": "2025-12-01"}]}
        web[ITEMS] = {"children": [{"id": id_, "text": text} for id_, text in comments.items()]}
        return run_main(hn, *args).out
    return run


def test_it_reads_the_latest_hiring_thread(thread, web):
    out = thread({1: OPEN_JOB})
    assert web.requested[-1].endswith("/items/8")
    assert "January 2026" in out


def test_a_month_can_be_chosen(thread, web):
    thread({1: OPEN_JOB}, "--month", "2025-12")
    assert web.requested[-1].endswith("/items/7")


def test_a_month_without_a_thread_is_an_error(thread):
    with pytest.raises(SystemExit, match="not found"):
        thread({}, "--month", "2019-01")


@pytest.mark.parametrize("text", [
    OPEN_JOB,
    "Acme | SRE | Remote, LATAM",
    "Acme | Site Reliability Engineer | Fully remote",
    "Acme | Platform Engineer | Remote",
    "Acme | New York | SRE | Remote<p>We hire anywhere in the Americas.",
])
def test_open_remote_jobs_of_the_role_are_listed(thread, text):
    assert "hn-1 " in thread({1: text})


@pytest.mark.parametrize("text", [
    "Acme | DevOps Engineer | Onsite in Berlin",
    "Acme | Accountant | REMOTE (Worldwide)",
    "Acme | DevOps Engineer | Remote (US only)",
    "Acme | DevOps Engineer | Remote, USA only",
    "Acme | DevOps Engineer | Remote in Europe only",
    "Acme | DevOps Engineer | Remote<p>US-based only, sorry.",
    "Acme | DevOps Engineer | Remote<p>You must reside in the United States.",
    "Acme | DevOps Engineer | Remote (US)",
    "",
    None,
])
def test_everything_else_is_left_out(thread, text):
    out = thread({1: text})
    assert "hn-1 " not in out
    assert "0 matching comments" in out


@pytest.mark.parametrize(("region", "place", "wanted"), [
    ("north-america", [], {"us", "world"}),
    ("latam", ["US"], {"us", "world", "latam"}),
    ("europe", [], {"eu", "world"}),
    ("latam", ["Uruguay"], {"latam", "world"}),
])
def test_the_region_of_the_user_decides_what_is_open(sandbox, web, run_main, region, place, wanted):
    settings = load("generator/init_profile.py").build_settings("devops", region, place)
    sandbox.me.mkdir()
    (sandbox.me / "PROFILE.md").write_text("# Jane Doe", encoding="utf-8")
    (sandbox.me / "settings.json").write_text(json.dumps(settings), encoding="utf-8")
    web[SEARCH] = {"hits": [{"title": "Ask HN: Who is hiring?", "objectID": "8", "created_at": "2026-01-02"}]}
    web[ITEMS] = {"children": [
        {"id": "us", "text": "Acme | SRE | Remote (US only)<p>Come and join us!"},
        {"id": "eu", "text": "Acme | SRE | London, UK | Remote (Europe only)<p>Come and join us!"},
        {"id": "latam", "text": "Acme | SRE | Remote | LATAM<p>Come and join us!"},
        {"id": "world", "text": "Acme | SRE | Remote (Worldwide)<p>Come and join us!"}]}
    out = run_main(load("jobs/boards/hn.py")).out
    assert {name for name in ("us", "eu", "latam", "world") if f"hn-{name} " in out} == wanted


def test_emails_and_links_are_extracted(thread):
    out = thread({
        1: OPEN_JOB + "<p>Write to jobs [at] example [dot] com or hr@example.com",
        2: OPEN_JOB + '<p>Apply: <a href="https:&#x2F;&#x2F;jobs.example.com&#x2F;1" rel="nofollow">here</a>',
    })
    assert "jobs [at] example [dot] com" in out
    assert "hr@example.com" in out
    assert "https://jobs.example.com/1" in out


def test_an_email_at_the_end_of_a_sentence_has_no_dot(thread):
    out = thread({1: OPEN_JOB + "<p>Send your CV to hr@jobs.example.com. Thanks!"})
    assert re.search(r"email: hr@jobs\.example\.com\s", out)


def test_the_headline_is_the_first_line_without_markup(thread):
    out = thread({1: "<i>Acme</i> &amp; Co | SRE | Remote (Global)<p>Second paragraph"})
    assert "Acme & Co | SRE | Remote (Global)\n" in out
    assert "Second paragraph" not in out


def test_seen_comments_are_hidden_unless_asked_for(thread):
    paths.seen_log().write_text(json.dumps({"id": "hn-1"}) + "\n", encoding="utf-8")
    comments = {1: OPEN_JOB, 2: OPEN_JOB}
    hidden = thread(comments)
    assert "hn-1 " not in hidden
    assert "hn-2 " in hidden
    assert "hn-1 " in thread(comments, "--all")
