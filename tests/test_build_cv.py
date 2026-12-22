"""The PDF renderer: what comes out of the file, not how it is drawn."""

import copy
from types import SimpleNamespace

import pypdfium2
import pytest
from PIL import Image

LAYOUTS = ["build", "build_ats", "build_pro"]

BASE = {
    "OUTPUT_FILE": "JaneDoeCV.pdf",
    "NAME": "Jane Doe",
    "HEADLINE": "Platform Engineer",
    "CONTACT": ["jane.doe@example.com", "Montevideo, Uruguay"],
    "SUMMARY": "Keeps <b>production</b> up.",
    "SKILLS": [("Kubernetes", 5), ("Linux &amp; Bash", 4)],
    "LANGUAGES": [("Spanish", "Native")],
    "ACTIVITIES": ["Local meetup organizer"],
    "EXPERIENCE": [
        {"title": "DevOps Engineer", "company": "Harbor Savings", "location": "Hybrid in Montevideo",
         "dates": "05/2023 – Present", "bullets": ["Cut deploys from 40 to 8 minutes."]},
        {"title": "Cloud Engineer", "company": "Northwind Hosting", "location": "",
         "dates": "03/2021 – 04/2023", "bullets": ["Ran 80 Linux servers."]},
    ],
    "EDUCATION": ["BSc in Information Systems, in progress"],
}


@pytest.fixture
def cv():
    """A CV data module; keyword arguments override its values."""
    return lambda **changes: SimpleNamespace(**{**copy.deepcopy(BASE), **changes})


def long_experience(jobs, bullets=6):
    return [{
        "title": f"Engineer {j}", "company": "Harbor Savings", "location": "Remote", "dates": "2020 – 2021",
        "bullets": [f"Job {j}, bullet {b}: shipped something useful." for b in range(bullets)],
    } for j in range(jobs)]


def pages(path):
    document = pypdfium2.PdfDocument(path)
    try:
        return len(document)
    finally:
        document.close()


def box(path, text):
    """(left, bottom, right, top) of the first character of `text` on the first page."""
    document = pypdfium2.PdfDocument(path)
    try:
        page = document[0].get_textpage()
        found = page.search(text).get_next()
        assert found, f"{text!r} is not on the page"
        return page.get_charbox(found[0])
    finally:
        document.close()


# ---------------------------------------------------------------- the three layouts

@pytest.mark.parametrize("layout", LAYOUTS)
def test_every_layout_keeps_all_the_content(build_cv, cv, pdf_text, layout):
    out, _ = getattr(build_cv, layout)(cv())
    text = pdf_text(out)
    for expected in ["Jane Doe", "Platform Engineer", "jane.doe@example.com", "Keeps production up.",
                     "Kubernetes", "Linux & Bash", "DevOps Engineer", "Harbor Savings", "05/2023 – Present",
                     "Cut deploys from 40 to 8 minutes.", "Northwind Hosting", "BSc in Information Systems",
                     "Spanish", "Native", "Local meetup organizer"]:
        assert expected in text


@pytest.mark.parametrize("layout", LAYOUTS)
def test_every_layout_fits_a_normal_cv_on_one_page(build_cv, cv, layout):
    out, _ = getattr(build_cv, layout)(cv())
    assert pages(out) == 1


def test_each_layout_writes_its_own_file(build_cv, cv, sandbox):
    for layout in LAYOUTS:
        getattr(build_cv, layout)(cv())
    assert {p.name for p in sandbox.out.iterdir()} == {
        "JaneDoeCV.pdf", "JaneDoeCV-ATS.pdf", "JaneDoeCV-Pro.pdf"}


def test_the_ats_file_name_can_be_set(build_cv, cv):
    out, _ = build_cv.build_ats(cv(OUTPUT_FILE_ATS="JaneDoe-CV-Platform.pdf"))
    assert out.endswith("JaneDoe-CV-Platform.pdf")


@pytest.mark.parametrize("layout", LAYOUTS)
def test_empty_optional_sections_leave_no_heading(build_cv, cv, pdf_text, layout):
    out, _ = getattr(build_cv, layout)(cv(SUMMARY="", LANGUAGES=[], ACTIVITIES=[]))
    text = pdf_text(out).lower()
    for heading in ["profile", "languages", "activities"]:
        assert heading not in text


# ---------------------------------------------------------------- the ATS layout

def test_ats_dates_sit_to_the_right_on_the_line_of_the_title(build_cv, cv):
    """The layout rule RECRUITING.md is built on."""
    out, _ = build_cv.build_ats(cv())
    for title, dates in [("DevOps Engineer", "05/2023"), ("Cloud Engineer", "03/2021")]:
        title_box, dates_box = box(out, title), box(out, dates)
        assert dates_box[0] > title_box[2] + 100
        assert abs(dates_box[1] - title_box[1]) < 3


def test_ats_reads_top_to_bottom_in_one_column(build_cv, cv):
    out, _ = build_cv.build_ats(cv())
    order = ["Jane Doe", "PROFILE", "TECHNICAL SKILLS", "PROFESSIONAL EXPERIENCE", "Harbor Savings",
             "Northwind Hosting", "EDUCATION", "LANGUAGES", "ACTIVITIES"]
    heights = [box(out, text)[1] for text in order]
    assert heights == sorted(heights, reverse=True)


def test_ats_overflow_warns_and_reports_the_pages(build_cv, cv, capsys):
    out, reported = build_cv.build_ats(cv(EXPERIENCE=long_experience(9)))
    assert reported == pages(out) == 2
    assert "WARNING: the CV takes 2 pages" in capsys.readouterr().out


def test_ats_scale_wins_the_page_back_without_cutting_content(build_cv, cv, pdf_text, capsys):
    crowded = {"EXPERIENCE": long_experience(5)}
    out, reported = build_cv.build_ats(cv(**crowded))
    assert reported == 2
    left, bottom, right, top = box(out, "Jane Doe")
    capsys.readouterr()
    out, reported = build_cv.build_ats(cv(**crowded, ATS_SCALE=0.75))
    assert reported == 1
    assert "WARNING" not in capsys.readouterr().out
    assert "Job 4, bullet 5" in pdf_text(out)
    scaled = box(out, "Jane Doe")
    assert scaled[3] - scaled[1] == pytest.approx((top - bottom) * 0.75, rel=0.05)


def test_ats_skills_can_be_grouped(build_cv, cv, pdf_text):
    out, _ = build_cv.build_ats(cv(ATS_SKILL_GROUPS=[("Cloud", "AWS · Terraform")]))
    text = pdf_text(out)
    assert "Cloud: AWS · Terraform" in text
    assert "Kubernetes" not in text


def test_pro_skills_can_be_grouped(build_cv, cv, pdf_text):
    out, _ = build_cv.build_pro(cv(SKILL_GROUPS=[("Cloud", "AWS · Terraform")]))
    assert "Kubernetes" not in pdf_text(out)
    assert "AWS · Terraform" in pdf_text(out)


# ---------------------------------------------------------------- labels

@pytest.mark.parametrize("layout", LAYOUTS)
def test_labels_translate_the_headings(build_cv, cv, pdf_text, layout):
    labels = {"experience": "Experiencia", "education": "Formación &amp; cursos"}
    out, _ = getattr(build_cv, layout)(cv(LABELS=labels))
    text = pdf_text(out).lower()
    assert "experiencia" in text
    assert "formación & cursos" in text
    assert "professional experience" not in text
    assert "languages" in text, "labels not overridden keep the default"


# ---------------------------------------------------------------- photo

def images(path):
    document = pypdfium2.PdfDocument(path)
    try:
        return sum(1 for _ in document[0].get_objects(filter=[pypdfium2.raw.FPDF_PAGEOBJ_IMAGE]))
    finally:
        document.close()


@pytest.fixture
def photo(sandbox):
    sandbox.me.mkdir()
    Image.new("RGB", (40, 40), "teal").save(sandbox.me / "face.png")
    return "face.png"


def test_a_photo_next_to_the_data_modules_is_drawn(build_cv, cv, photo):
    assert images(build_cv.build_ats(cv(ATS_PHOTO=photo))[0]) == 1
    assert images(build_cv.build(cv(PHOTO=photo))[0]) == 1


def test_no_photo_or_a_missing_one_is_fine(build_cv, cv, pdf_text):
    assert images(build_cv.build_ats(cv())[0]) == 0
    out, _ = build_cv.build_ats(cv(ATS_PHOTO="nope.png"))
    assert images(out) == 0
    assert "Jane Doe" in pdf_text(out)


# ---------------------------------------------------------------- command line

MODULE = "\n".join(f"{key} = {value!r}" for key, value in BASE.items())
OVERFLOW = f"\nEXPERIENCE = {long_experience(14)!r}\n"


@pytest.fixture
def module(sandbox):
    """Writes a data module to me/cvs/."""
    def write(name, extra=""):
        folder = sandbox.me / "cvs"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{name}.py").write_text(f"{MODULE}\n{extra}\n", encoding="utf-8")
        return name
    return write


@pytest.mark.parametrize(("flag", "suffix"), [("--ats", "-ATS"), ("--pro", "-Pro"), (None, "")])
def test_a_module_that_fits_does_not_exit(build_cv, module, sandbox, capsys, flag, suffix):
    build_cv.main([a for a in (module("cv_ok"), flag) if a])
    assert (sandbox.out / f"JaneDoeCV{suffix}.pdf").exists()
    assert "WARNING" not in capsys.readouterr().out


@pytest.mark.parametrize("flag", ["--ats", "--pro", None])
def test_png_draws_the_page_next_to_the_pdf(build_cv, module, sandbox, flag):
    build_cv.main([a for a in (module("cv_ok"), flag, "--png") if a])
    pdf, = sandbox.out.glob("*.pdf")
    with Image.open(pdf.with_suffix(".png")) as image:
        assert image.height > image.width > 800
        assert len(image.convert("L").getcolors()) > 1, "the page is not blank"


def test_png_writes_one_image_per_page(build_cv, module, sandbox):
    build_cv.main([module("cv_long", OVERFLOW), "--ats", "--png"])
    images = sorted(p.name for p in sandbox.out.glob("*.png"))
    assert images[:2] == ["JaneDoeCV-ATS-1.png", "JaneDoeCV-ATS-2.png"]


@pytest.mark.parametrize("args", [["--pro"], []])
def test_overflow_exits_with_1(build_cv, module, capsys, args):
    with pytest.raises(SystemExit) as stop:
        build_cv.main([module("cv_long", OVERFLOW), *args])
    assert stop.value.code == 1
    assert "WARNING" in capsys.readouterr().out


def test_ats_overflow_only_warns(build_cv, module, capsys):
    """Documented in CLAUDE.md: the page count has to be read from the output."""
    build_cv.main([module("cv_long", OVERFLOW), "--ats"])
    out = capsys.readouterr().out
    assert "WARNING" in out
    assert "pages)" in out


@pytest.mark.parametrize("extra", [None, "import a_module_that_does_not_exist"])
def test_a_module_that_cannot_be_imported_exits_with_2(build_cv, module, capsys, extra):
    name = module("cv_broken", extra) if extra else "cv_nowhere"
    with pytest.raises(SystemExit) as stop:
        build_cv.main([name, "--ats"])
    assert stop.value.code == 2
    assert name in capsys.readouterr().out


def test_a_module_without_stars_goes_to_the_pro_layout(build_cv, module, sandbox):
    extra = 'del SKILLS\nSKILL_GROUPS = [("Cloud", "AWS")]'
    build_cv.main([module("cv_groups", extra), "--ats"])
    assert [p.name for p in sandbox.out.iterdir()] == ["JaneDoeCV-Pro.pdf"]


def test_a_path_works_as_a_module_name(build_cv, module, sandbox):
    module("cv_ok")
    build_cv.main(["me/cvs/cv_ok.py", "--ats"])
    assert (sandbox.out / "JaneDoeCV-ATS.pdf").exists()


def test_all_builds_the_active_profile_only(build_cv, module, sandbox, capsys):
    module("cv_one", 'OUTPUT_FILE = "one.pdf"')
    module("cv_two", 'OUTPUT_FILE = "two.pdf"')
    (sandbox.me / "PROFILE.md").write_text("# Jane Doe", encoding="utf-8")
    build_cv.main(["--ats", "--all"])
    assert {p.name for p in sandbox.out.iterdir()} == {"one-ATS.pdf", "two-ATS.pdf"}


def test_without_arguments_it_builds_the_example_base_cv(build_cv, sandbox, pdf_text):
    build_cv.main(["--ats"])
    assert "Alex Example" in pdf_text(next(sandbox.out.iterdir()))


# ---------------------------------------------------------------- as a user runs it

def test_the_example_cvs_build_on_one_page(repo):
    done = repo.run("generator/build_cv.py", "--all", "--ats")
    assert done.returncode == 0, done.stderr
    assert done.stdout.count("(1 page)") == len(list((repo.root / "examples").glob("cv_*.py")))


def test_a_name_the_console_cannot_print_does_not_break_the_build(repo):
    base = (repo.root / "examples/cv_base.py").read_text(encoding="utf-8")
    (repo.root / "examples/cv_base.py").write_text(
        base + '\nNAME = "Łucja Żak"\nOUTPUT_FILE_ATS = "ŁucjaŻak-CV.pdf"\n', encoding="utf-8")
    done = repo.run("generator/build_cv.py", "cv_base", "--ats", PYTHONIOENCODING="cp1252")
    assert done.returncode == 0, done.stderr
    assert "(1 page)" in done.stdout


def test_the_light_cv_embeds_no_font(repo, pdf_text):
    done = repo.run("generator/light_cv.py", "cv_base", "--ats")
    assert done.returncode == 0, done.stderr
    pdf = next(repo.out.glob("*.pdf"))
    assert b"FontFile" not in pdf.read_bytes()
    assert pdf.stat().st_size < 12_000
    assert "Alex Example" in pdf_text(pdf)
