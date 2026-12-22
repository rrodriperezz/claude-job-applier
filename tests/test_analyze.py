"""The posting analyzer, against a small inventory of its own."""

import runpy
from types import SimpleNamespace

import pytest

TITLE = "Site Reliability Engineer\n"


def bullet(text, *tech):
    return {"text": text, "tech": list(tech)}


@pytest.fixture
def analyze(analyze, monkeypatch):
    inventory = SimpleNamespace(
        NAME="Jane Doe",
        EMAIL="jane.doe@example.com",
        PHONE="+1 555 0199",
        LINKEDIN="linkedin.com/in/jane-doe-demo/",
        LOCATION="Montevideo, Uruguay",
        ENGLISH_LEVEL="B2",
        LANGUAGES=[("English", "Advanced (B2)")],
        ACTIVITIES=[],
        EDUCATION=["BSc in Information Systems, in progress"],
        SUMMARY="Reliability engineer.",
        YEARS_IN_ROLE=4.8,
        MAX_YEARS_TO_APPLY=6,
        TECHNOLOGIES={
            "aws": (4, "AWS", ["aws", "ec2"]),
            "terraform": (4, "Terraform", ["terraform", "infrastructure as code"]),
            "kubernetes": (5, "Kubernetes", ["kubernetes", "k8s"]),
            "git": (5, "Git", ["git"]),
            "python": (4, "Python", ["python"]),
            "linux": (5, "Linux", ["linux"]),
            "docker": (4, "Docker", ["docker"]),
            "bash": (4, "Bash", ["bash"]),
            "sql": (3, "SQL", ["sql"]),
            "ansible": (3, "Ansible", ["ansible"]),
            "grafana": (4, "Grafana", ["grafana"]),
        },
        DEFAULT_SKILLS=["linux", "python", "docker", "aws", "terraform", "kubernetes", "git"],
        MISSING={"datadog": ["datadog"], "go": ["golang", " go "]},
        LIMITED={"serverless": ["lambda"]},
        LOCATION_BLOCKERS=[("on-site in Spain", ["madrid"])],
        GOOD_LOCATIONS=["remote", "latam"],
        FAR_COUNTRIES={"Canada": ["canada"]},
        OWN_ROLES=["site reliability", "sre", "devops"],
        OTHER_ROLES=["data engineer", "software engineer"],
        ENGLISH_BLOCKERS=["native english"],
        ENGLISH_WARNINGS=["c1 level"],
        JOBS=[{
            "title": "DevOps Engineer",
            "company": "Harbor Savings",
            "dates": "05/2023 – Present",
            "bullets": [
                bullet("Tuned Linux hosts.", "linux"),
                bullet("Moved apps to Kubernetes.", "kubernetes", "docker"),
                bullet("Wrote Terraform for AWS.", "terraform", "aws"),
                bullet("Scripted in Python.", "python"),
            ],
        }],
    )
    monkeypatch.setattr(analyze, "inv", inventory)
    return analyze


def keys(result):
    return [key for _, key, _, _ in result["found"]]


# ---------------------------------------------------------------- text matching

@pytest.mark.parametrize(("raw", "expected"), [
    ("Ingeniería  de\n\tDATOS", "ingenieria de datos"),
    ("Señor Résumé", "senor resume"),
    ("", ""),
])
def test_normalize_drops_case_accents_and_extra_space(analyze, raw, expected):
    assert analyze.normalize(raw) == expected


@pytest.mark.parametrize("text", ["we use github", "digital legit", "gitops"])
def test_a_short_alias_does_not_match_inside_a_word(analyze, text):
    assert analyze._position(text, ["git"]) is None


def test_a_short_alias_matches_as_a_word(analyze):
    assert analyze._position("ci with git, daily", ["git"]) == 8


def test_a_long_alias_matches_word_endings(analyze):
    assert analyze._position("running containers", ["container"]) == 8


def test_the_position_is_the_earliest_of_all_aliases(analyze):
    assert analyze._position("ec2 and then aws", ["aws", "ec2"]) == 0


def test_symbols_in_an_alias_are_literal(analyze):
    assert analyze._position("modern cpp", ["c++"]) is None
    assert analyze._position("modern c++", ["c++"]) == 7


# ---------------------------------------------------------------- what is found

def test_technologies_come_in_the_order_of_the_posting(analyze):
    result = analyze.analyze(TITLE + "Python first, then Terraform, Kubernetes and AWS. Remote.")
    assert keys(result) == ["python", "terraform", "kubernetes", "aws"]


def test_gaps_and_limited_experience_are_reported_apart(analyze):
    result = analyze.analyze(TITLE + "Kubernetes, Datadog and Lambda. Remote.")
    assert keys(result) == ["kubernetes"]
    assert result["gaps"] == ["datadog"]
    assert result["limited"] == ["serverless"]


def test_a_posting_with_nothing_in_common_scores_zero(analyze):
    result = analyze.analyze("Pastry Chef\nCroissants and coffee.")
    assert result["found"] == []
    assert result["score"] == 0


def test_an_empty_posting_scores_zero(analyze):
    assert analyze.analyze("")["score"] == 0


# ---------------------------------------------------------------- hard filters and notes

def test_a_place_the_candidate_cannot_work_from_blocks(analyze):
    assert analyze.analyze(TITLE + "On-site in Madrid.")["blockers"] == ["on-site in Spain"]


@pytest.mark.parametrize(("text", "blocks", "notes"), [
    ("3+ years of experience", False, False),
    ("5 years of experience", False, True),
    ("6+ years of experience", False, True),
    ("8 years of experience", True, False),
    ("8-10 years of experience", True, False),
    ("7 to 9 years of experience", True, False),
    ("al menos 8 años de experiencia", True, False),
    ("3-8 years of experience", False, False),
    ("3–8 years of experience", False, False),
    ("no years mentioned", False, False),
])
def test_years_asked(analyze, text, blocks, notes):
    """A range counts by its lower end; up to MAX_YEARS_TO_APPLY is only a note."""
    result = analyze.analyze(TITLE + text + ". Remote.")
    assert any("years" in b for b in result["blockers"]) is blocks
    assert any("years" in n for n in result["notes"]) is notes


def test_the_highest_requirement_counts(analyze):
    result = analyze.analyze(TITLE + "2 years of Python and 9 years of Linux. Remote.")
    assert result["blockers"] == ["asks for 9 years; you have 4.8"]


def test_native_english_blocks_and_c1_only_warns(analyze):
    native = analyze.analyze(TITLE + "Native English required. Remote.")
    assert any("English" in b for b in native["blockers"])
    c1 = analyze.analyze(TITLE + "English at C1 level. Remote.")
    assert c1["blockers"] == []
    assert any("C1" in n for n in c1["notes"])


def test_a_far_country_is_a_note_unless_the_job_is_remote(analyze):
    assert any("Canada" in n for n in analyze.analyze(TITLE + "Toronto, Canada")["notes"])
    assert analyze.analyze(TITLE + "Canada, remote in LATAM")["notes"] == []


# ---------------------------------------------------------------- score

def test_the_title_alone_decides_the_role_fit(analyze):
    body = "\nPython, AWS, Terraform, Linux, Docker and Kubernetes for our DevOps team. Remote."
    own = analyze.analyze("DevOps Engineer" + body)
    unknown = analyze.analyze("Wizard of Clouds" + body)
    other = analyze.analyze("Data Engineer" + body)
    assert own["score"] > unknown["score"] > other["score"] > 0
    assert "the title is a different role" in other["notes"]
    assert own["notes"] == unknown["notes"] == []


def test_the_own_role_wins_when_the_title_names_both(analyze):
    title = "Software Engineer, Site Reliability\nPython. Remote."
    assert "the title is a different role" not in analyze.analyze(title)["notes"]


def test_a_full_match_scores_ten(analyze):
    text = TITLE + "Python, AWS, Terraform, Linux, Docker, Kubernetes. Remote."
    assert analyze.analyze(text)["score"] == 10


@pytest.mark.parametrize("extra", ["Datadog", "Lambda", "On-site in Madrid", "Native English"])
def test_gaps_weak_areas_and_blockers_lower_the_score(analyze, extra):
    text = TITLE + "Python, AWS, Terraform, Linux, Docker, Kubernetes. Remote. "
    assert analyze.analyze(text + extra)["score"] < 10


def test_the_score_never_goes_below_zero(analyze):
    result = analyze.analyze("Data Engineer\nMadrid. Native English. 12 years. Git, Datadog, Lambda.")
    assert len(result["blockers"]) == 3
    assert result["score"] == 0


def test_language_of_the_posting(analyze):
    english = TITLE + "You will work with our team and the skills required are listed here."
    spanish = "Ingeniero DevOps\nBuscamos una persona con experiencia en Linux y Docker."
    assert analyze.analyze(english)["english"] is True
    assert analyze.analyze(spanish)["english"] is False


# ---------------------------------------------------------------- the drafted CV

JOB = {"bullets": [bullet(f"b{i}", tech) for i, tech in
                   enumerate(["sql", "aws", "git", "aws", "linux", "python", "bash", "docker"])]}


def test_bullets_that_match_are_picked_in_the_order_of_the_bank(analyze):
    picked = analyze.pick_bullets(JOB, ["docker", "python", "linux", "aws"], minimum=4, maximum=5)
    assert picked == ["b1", "b3", "b4", "b5", "b7"]


def test_with_few_matches_the_first_bullets_are_used(analyze):
    assert analyze.pick_bullets(JOB, ["docker"], minimum=4, maximum=3) == ["b0", "b1", "b2"]


def draft(analyze, text, slug="acme", headline="SRE"):
    path = analyze.write_module(slug, headline, analyze.analyze(text))
    return path, SimpleNamespace(**runpy.run_path(str(path)))


def test_the_draft_is_a_valid_module_in_me(analyze, sandbox):
    path, cv = draft(analyze, TITLE + "Terraform, Kubernetes, Datadog. On-site in Madrid.")
    assert path == sandbox.me / "cvs" / "cv_acme.py"
    assert (cv.NAME, cv.HEADLINE) == ("Jane Doe", "SRE")
    assert "jane.doe@example.com" in cv.CONTACT
    assert cv.OUTPUT_FILE_ATS == "JaneDoe-CV-acme.pdf"
    assert cv.EXPERIENCE[0]["company"] == "Harbor Savings"
    assert "review before sending" in cv.__doc__
    assert "on-site in Spain" in cv.__doc__


def test_gaps_are_noted_in_the_draft_and_never_claimed(analyze):
    _, cv = draft(analyze, TITLE + "Datadog and Kubernetes. Remote.")
    assert "Missing (left out of the CV): datadog" in cv.__doc__
    claimed = repr([cv.SKILLS, cv.SUMMARY, cv.EXPERIENCE, cv.HEADLINE])
    assert "datadog" not in claimed.lower()


def test_skills_lead_with_the_posting_and_top_up_to_six(analyze):
    _, cv = draft(analyze, TITLE + "Grafana, Python and Linux. Remote.")
    labels = [label for label, _ in cv.SKILLS]
    assert labels[:3] == ["Grafana", "Python", "Linux"]
    assert len(labels) == len(set(labels)) == 6


def test_skills_are_capped(analyze):
    everything = "Python, AWS, Terraform, Linux, Docker, Kubernetes, Git, Bash, SQL, Ansible, Grafana"
    _, cv = draft(analyze, TITLE + everything)
    assert [label for label, _ in cv.SKILLS] == ["Python", "AWS", "Terraform", "Linux", "Docker",
                                                 "Kubernetes", "Git", "Bash", "SQL"]


# ---------------------------------------------------------------- command line

@pytest.fixture
def posting(tmp_path):
    def write(text, name="acme_sre.txt", encoding="utf-8"):
        path = tmp_path / "postings" / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(text, encoding=encoding)
        return path
    return write


def test_report_only_writes_nothing(analyze, run_main, posting, sandbox):
    out = run_main(analyze, posting(TITLE + "Kubernetes and Datadog. Remote."), "--report-only").out
    assert "=== acme_sre" in out
    assert "Covers (1): kubernetes" in out
    assert "Missing: datadog" in out
    assert not sandbox.me.exists()
    assert not sandbox.out.exists()


def test_the_report_shows_every_section(analyze, run_main, posting):
    text = "Data Engineer\nBuscamos experiencia en Linux y Lambda en Madrid."
    out = run_main(analyze, posting(text), "--report-only").out
    assert "posting not in English" in out
    assert "on-site in Spain" in out
    assert "different role" in out
    assert "Limited experience: serverless" in out


def test_a_posting_becomes_a_module_and_a_pdf(analyze, run_main, posting, sandbox):
    out = run_main(analyze, posting(TITLE + "Kubernetes and Terraform. Remote."), "--slug", "acme").out
    assert (sandbox.me / "cvs" / "cv_acme.py").exists()
    assert (sandbox.out / "JaneDoe-CV-acme.pdf").exists()
    assert "(1 page)" in out


@pytest.mark.parametrize("title", ["R&D Engineer", "SRE <Platform & Cloud>", "DevOps &amp; SRE"])
def test_symbols_in_the_title_survive_into_the_pdf(analyze, run_main, posting, sandbox, title, pdf_text):
    run_main(analyze, posting(title + "\nKubernetes. Remote."), "--slug", "symbols")
    expected = title.replace("&amp;", "&")
    assert expected in pdf_text(sandbox.out / "JaneDoe-CV-symbols.pdf")


def test_the_headline_can_be_chosen(analyze, run_main, posting, sandbox):
    run_main(analyze, posting(TITLE + "Linux."), "--slug", "h", "--headline", "Platform Engineer")
    module = runpy.run_path(str(sandbox.me / "cvs" / "cv_h.py"))
    assert module["HEADLINE"] == "Platform Engineer"


def test_a_file_name_with_dots_and_spaces_works(analyze, run_main, posting, sandbox):
    run_main(analyze, posting(TITLE + "Linux.", name="acme sre v1.2.txt"))
    assert len(list((sandbox.me / "cvs").glob("cv_*.py"))) == 1
    assert len(list(sandbox.out.glob("*.pdf"))) == 1


def test_a_posting_saved_by_notepad_keeps_a_clean_headline(analyze, run_main, posting, sandbox):
    run_main(analyze, posting(TITLE + "Linux.", encoding="utf-8-sig"), "--slug", "bom")
    module = runpy.run_path(str(sandbox.me / "cvs" / "cv_bom.py"))
    assert module["HEADLINE"] == "Site Reliability Engineer"


@pytest.mark.parametrize("text", ["", "  \n\n"])
def test_an_empty_posting_is_an_error_message_not_a_crash(analyze, run_main, posting, capsys, text):
    with pytest.raises(SystemExit) as stop:
        run_main(analyze, posting(text))
    assert stop.value.code == 2
    assert "empty" in capsys.readouterr().err


def test_a_posting_that_is_not_there_is_an_error_message(analyze, run_main, capsys, tmp_path):
    with pytest.raises(SystemExit) as stop:
        run_main(analyze, tmp_path / "nope.txt")
    assert stop.value.code == 2
    assert "nope.txt" in capsys.readouterr().err


def test_a_posting_or_a_batch_is_required(analyze, run_main):
    with pytest.raises(SystemExit) as stop:
        run_main(analyze)
    assert stop.value.code == 2


def test_a_batch_is_ranked_and_only_details_what_is_not_blocked(analyze, run_main, posting):
    folder = posting(TITLE + "Python, AWS, Terraform, Linux, Docker, Kubernetes. Remote.", "best.txt").parent
    posting(TITLE + "Python. Remote.", "weak.txt")
    posting(TITLE + "Python, AWS, Terraform, Linux, Docker. Madrid.", "blocked.txt")
    posting("not a posting", "notes.md")
    out = run_main(analyze, "--batch", folder).out
    ranking, detail = out.split("Detail of the ones not blocked:")
    assert "3 postings" in ranking
    assert ranking.index("best.txt") < ranking.index("blocked.txt") < ranking.index("weak.txt")
    assert ranking.count("BLOCKED") == 1
    assert "=== best.txt" in detail
    assert "=== blocked.txt" not in detail
