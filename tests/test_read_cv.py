"""Getting the text out of the CV a new user sends."""

import zipfile

import pytest

SCRIPT = "generator/read_cv.py"
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def docx(path, body):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml",
                   f'<?xml version="1.0"?><w:document xmlns:w="{W}"><w:body>{body}</w:body></w:document>')
    return path


def test_docx_keeps_paragraphs_runs_tabs_and_tables(repo, tmp_path):
    cv = docx(tmp_path / "Mi currículum.docx", """
        <w:p><w:r><w:t>Jane </w:t></w:r><w:r><w:t>Doe</w:t></w:r></w:p>
        <w:p><w:r><w:t>DevOps Engineer</w:t><w:tab/><w:t>2021 – 2023</w:t></w:r></w:p>
        <w:tbl><w:tr><w:tc><w:p><w:r><w:t>Diseñé pipelines</w:t></w:r></w:p></w:tc></w:tr></w:tbl>""")
    done = repo.run(SCRIPT, cv)
    assert done.returncode == 0, done.stderr
    assert done.stdout.split("\n")[:3] == ["Jane Doe", "DevOps Engineer 2021 – 2023", "Diseñé pipelines"]


def test_a_docx_needs_no_packages(repo, tmp_path):
    cv = docx(tmp_path / "cv.docx", "<w:p><w:r><w:t>Jane Doe</w:t></w:r></w:p>")
    assert "Jane Doe" in repo.run(SCRIPT, cv, packages=False).stdout


def test_pdf(repo):
    repo.run("generator/build_cv.py", "cv_base", "--ats")
    pdf = next(repo.out.glob("*.pdf"))
    done = repo.run(SCRIPT, pdf)
    assert done.returncode == 0, done.stderr
    assert "Alex Example" in done.stdout
    assert "Example Bank" in done.stdout


@pytest.mark.parametrize(("name", "encoding"), [
    ("cv.txt", "utf-8"), ("cv.TXT", "utf-8-sig"), ("cv.md", "utf-8")])
def test_plain_text(repo, tmp_path, name, encoding):
    (tmp_path / name).write_text("Jane Doe\nDiseñé pipelines 🚀", encoding=encoding)
    done = repo.run(SCRIPT, tmp_path / name, PYTHONIOENCODING="cp1252")
    assert done.stdout.strip() == "Jane Doe\nDiseñé pipelines 🚀"


@pytest.mark.parametrize(("name", "content", "message"), [
    ("cv.odt", b"text", "unsupported file type .odt"),
    ("cv", b"text", "unsupported file type"),
    ("cv.docx", b"not a zip", "could not read"),
    ("cv.pdf", b"not a pdf", "could not read"),
    ("cv.txt", b" \n ", "paste the text"),
])
def test_what_cannot_be_read_is_explained(repo, tmp_path, name, content, message):
    (tmp_path / name).write_bytes(content)
    done = repo.run(SCRIPT, tmp_path / name)
    assert done.returncode == 1
    assert message in done.stderr
    assert "Traceback" not in done.stderr
    assert done.stdout == ""


def test_a_docx_without_text_asks_for_it(repo, tmp_path):
    done = repo.run(SCRIPT, docx(tmp_path / "scan.docx", "<w:p/>"))
    assert done.returncode == 1
    assert "paste the text" in done.stderr


def test_a_missing_file_or_argument_is_explained(repo, tmp_path):
    assert "no such file" in repo.run(SCRIPT, tmp_path / "nope.pdf").stderr
    assert "read_cv.py path/to/cv.pdf" in repo.run(SCRIPT).stderr
