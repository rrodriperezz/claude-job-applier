"""seen.py and contacts.py, run from the command line like the skill does."""

import json
from datetime import date

import pytest

SEEN = "jobs/linkedin/seen.py"
CONTACTS = "jobs/linkedin/contacts.py"


# ---------------------------------------------------------------- seen.py

def seen_rows(repo):
    lines = (repo.me / "seen.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines]


def test_seen_logs_a_posting(repo):
    done = repo.run(SEEN, "4001", "sent", "cv_acme_sre", "Señal: pidió USD 4,000", "linkedin-posts")
    assert done.returncode == 0, done.stderr
    assert seen_rows(repo) == [{
        "id": "4001", "date": date.today().isoformat(), "state": "sent", "cv": "cv_acme_sre",
        "note": "Señal: pidió USD 4,000", "source": "linkedin-posts"}]


def test_seen_without_a_cv_or_a_source(repo):
    repo.run(SEEN, "4001", "discarded", "", "On-site")
    row, = seen_rows(repo)
    assert row["cv"] is None
    assert "source" not in row


def test_seen_appends_and_refuses_duplicates(repo):
    repo.run(SEEN, "4001", "pending", "", "first")
    repo.run(SEEN, "4002", "sent", "", "second")
    again = repo.run(SEEN, "4001", "sent", "", "third")
    assert again.returncode == 1
    assert "already logged" in again.stderr
    assert [(r["id"], r["note"]) for r in seen_rows(repo)] == [("4001", "first"), ("4002", "second")]


def test_seen_explains_itself_when_arguments_are_missing(repo):
    done = repo.run(SEEN, "4001", "sent")
    assert done.returncode == 1
    assert "seen.py <id>" in done.stderr
    assert not (repo.me / "seen.jsonl").exists()


def test_seen_rejects_an_unknown_state(repo):
    done = repo.run(SEEN, "4001", "snet", "", "typo")
    assert done.returncode == 1
    assert "snet" in done.stderr
    assert "discarded" in done.stderr


# ---------------------------------------------------------------- contacts.py

CONTACT = {"id": "post-1", "author": "Sam Sample", "post_url": "https://www.example.com/post-1",
           "channel": "dm", "role": "SRE", "company": "Acme Cloud", "place": "Remote", "message": "Hi Sam"}


@pytest.fixture
def contacts(repo, tmp_path):
    """Runs contacts.py; `add` takes the objects instead of a file."""
    def run(command, *args, **env):
        if command == "add":
            path = tmp_path / "new.json"
            path.write_text(json.dumps(args[0]), encoding="utf-8")
            args = [path]
        return repo.run(CONTACTS, command, *args, **env)
    return run


def test_contacts_are_added_once(contacts):
    second = {**CONTACT, "id": "post-2", "author": "Kim Sample"}
    assert "1 new, 0 already there" in contacts("add", CONTACT).stdout
    assert "1 new, 1 already there" in contacts("add", [CONTACT, second]).stdout
    pending = contacts("pending").stdout
    assert "2 pending" in pending
    assert "Sam Sample" in pending
    assert "Kim Sample" in pending


def test_adding_again_does_not_reset_the_state(contacts):
    contacts("add", CONTACT)
    contacts("mark", "post-1", "written")
    contacts("add", CONTACT)
    assert "0 pending" in contacts("pending").stdout


def test_show_prints_the_whole_card(contacts):
    contacts("add", CONTACT)
    card = contacts("show", "post-1").stdout
    assert "message: Hi Sam" in card
    assert f"date: {date.today().isoformat()}" in card
    assert "state: pending" in card


def test_marking_takes_a_contact_off_the_list(contacts):
    contacts("add", CONTACT)
    assert "ok" in contacts("mark", "post-1", "replied").stdout
    assert "0 pending" in contacts("pending").stdout
    assert "state: replied" in contacts("show", "post-1").stdout


def test_unknown_ids_and_states_are_errors(contacts):
    contacts("add", CONTACT)
    assert contacts("show", "post-9").returncode == 1
    bad_state = contacts("mark", "post-1", "maybe")
    assert bad_state.returncode == 1
    assert "written" in bad_state.stderr
    unknown = contacts("mark", "post-9", "written")
    assert unknown.returncode == 1
    assert "no such id" in unknown.stderr


@pytest.mark.parametrize("field", ["id", "author", "post_url", "channel"])
def test_an_incomplete_contact_is_an_error_not_a_duplicate(contacts, field):
    incomplete = {k: v for k, v in CONTACT.items() if k != field}
    done = contacts("add", [{**CONTACT, "id": "post-2"}, incomplete])
    assert done.returncode == 1
    assert field in done.stderr
    assert "Traceback" not in done.stderr
    assert "0 pending" in contacts("pending").stdout, "nothing is stored halfway"


def test_a_post_with_emoji_prints_on_any_console(contacts):
    contacts("add", {**CONTACT, "author": "Sam 🚀", "message": "Hola 👋"})
    for command in (["pending"], ["show", "post-1"]):
        done = contacts(*command, PYTHONIOENCODING="cp1252")
        assert done.returncode == 0, done.stderr


def test_contacts_explains_itself(contacts):
    done = contacts("dance")
    assert done.returncode == 1
    assert "contacts.py pending" in done.stderr
