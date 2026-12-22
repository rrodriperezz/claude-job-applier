# -*- coding: utf-8 -*-
"""
Prints the text of a CV, to build a profile from it.

    python generator/read_cv.py path/to/cv.pdf      # also .docx, .txt and .md
"""

import os
import sys
import xml.etree.ElementTree as ET
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import paths  # noqa: E402

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def read_docx(path):
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    lines = []
    for paragraph in root.iter(f"{W}p"):
        parts = []
        for node in paragraph.iter():
            if node.tag == f"{W}t":
                parts.append(node.text or "")
            elif node.tag in (f"{W}tab", f"{W}br"):
                parts.append(" ")
        lines.append("".join(parts))
    return "\n".join(lines)


def read_pdf(path):
    import pypdfium2
    doc = pypdfium2.PdfDocument(path)
    try:
        return "\n".join(page.get_textpage().get_text_range() for page in doc)
    finally:
        doc.close()


def read_cv(path):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".docx":
        return read_docx(path)
    if ext == ".pdf":
        return read_pdf(path)
    if ext in (".txt", ".md"):
        with open(path, encoding="utf-8-sig", errors="replace") as fh:
            return fh.read()
    raise ValueError(f"unsupported file type {ext or '(none)'}: use PDF, DOCX, TXT or MD, "
                     "or paste the text")


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    path = os.path.expanduser(sys.argv[1])
    if not os.path.isfile(path):
        sys.exit(f"no such file: {path}")
    if path.lower().endswith(".pdf"):
        paths.use_venv()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        text = read_cv(path)
    except Exception as err:
        sys.exit(f"could not read {path}: {err}")
    if not text.strip():
        sys.exit(f"{path} has no text in it (a scan?): paste the text instead")
    print(text)


if __name__ == "__main__":
    main()
