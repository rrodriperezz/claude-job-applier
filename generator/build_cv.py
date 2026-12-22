# -*- coding: utf-8 -*-
"""
Renders a CV PDF from a data module.

Usage (from the repo root or generator/):
    python generator/build_cv.py cv_base --ats        # one column, the layout to send
    python generator/build_cv.py cv_acme_sre --ats
    python generator/build_cv.py cv_base --pro        # sober one-column variant
    python generator/build_cv.py cv_base              # two columns with photo and stars
    python generator/build_cv.py --all --ats          # every cv_*.py of the active profile
    python generator/build_cv.py cv_base --ats --png  # also an image of each page, to look at it

Data modules are looked up in me/cvs/, me/ and examples/, in that order. PDFs
are written to out/.

Content lives in the data modules; only design lives here. Three renderers over
the SAME data module:
  build()      two columns with a colored band, photo and stars.
  build_ats()  one column, black on white, nothing vectorial. Two-column layouts
               are exactly what breaks many ATS parsers, and one column also
               scans best for humans (see RECRUITING.md).
  build_pro()  sober one column for the human reader: no photo or stars, skills
               grouped by area, typographic hierarchy instead of decoration.
"""

import glob
import importlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import paths  # noqa: E402

if __name__ == "__main__":
    paths.use_venv()

from reportlab.lib.colors import HexColor, black, white
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.platypus import (
    Flowable,
    Frame,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

# Section titles. A data module can override any of them with LABELS (for a CV in
# another language, for example); the rest fall back to these.
DEFAULT_LABELS = {
    "skills": "Skills",
    "languages": "Languages",
    "activities": "Activities",
    "experience": "Professional Experience",
    "education": "Education & Certifications",
    # Only build_ats() puts a heading over the summary; the others print it bare.
    "summary": "Profile",
    "skills_ats": "Technical Skills",
}


def _labels(data):
    labels = dict(DEFAULT_LABELS)
    labels.update(getattr(data, "LABELS", {}))
    return labels


# ------------------------------------------------------------------ design
WIDTH, HEIGHT = A4

ACCENT = HexColor("#367C78")     # top band
GREY = HexColor("#EBEBEE")       # left column background
INK = HexColor("#273A53")        # headings
TEXT = HexColor("#2E3A4A")       # body
MUTED = HexColor("#5A6879")      # secondary
RULE = HexColor("#D5D9DE")

BAND_HEIGHT = 58.5
COL_WIDTH = 199.0                # grey column
PHOTO_CX, PHOTO_CY_TOP, PHOTO_R = 102.5, 95.0, 47.5

LEFT_MARGIN = 20.0
LEFT_WIDTH = COL_WIDTH - 2 * LEFT_MARGIN + 6
LEFT_TOP = 180.0                 # where the left column text starts
RIGHT_X = 228.0
RIGHT_WIDTH = WIDTH - RIGHT_X - 28.0
RIGHT_TOP = 138.0                # where the right column flow starts
FOOTER = 26.0


def _register_fonts():
    """Segoe UI if available, then DejaVu Sans, then Helvetica.

    Segoe UI is looked up in generator/fonts/ (not versioned: its license does
    not allow redistribution) and in the Windows fonts folder. Changing the font
    changes the metrics, so the "fits on one page" check holds for the font the
    PDF was built with.

    Italics are optional: without them, <i> renders in the regular face.
    """
    def segoe(folder):
        return [os.path.join(folder, f) for f in
                ("segoeui.ttf", "segoeuib.ttf", "segoeuii.ttf", "segoeuiz.ttf")]

    dejavu = "/usr/share/fonts/truetype/dejavu/DejaVuSans"
    candidates = [
        segoe(os.path.join(HERE, "fonts")),
        segoe(r"C:\Windows\Fonts"),
        [dejavu + s + ".ttf" for s in ("", "-Bold", "-Oblique", "-BoldOblique")],
    ]
    for regular, bold, italic, bold_italic in candidates:
        if not (os.path.exists(regular) and os.path.exists(bold)):
            continue
        try:
            pdfmetrics.registerFont(TTFont("CV", regular))
            pdfmetrics.registerFont(TTFont("CV-Bold", bold))
            ita, bold_ita = "CV", "CV-Bold"
            if os.path.exists(italic):
                pdfmetrics.registerFont(TTFont("CV-Italic", italic))
                ita = "CV-Italic"
            if os.path.exists(bold_italic):
                pdfmetrics.registerFont(TTFont("CV-BoldItalic", bold_italic))
                bold_ita = "CV-BoldItalic"
        except Exception:
            continue
        # Without the family registered, reportlab silently renders <b> and <i>
        # in the regular face.
        pdfmetrics.registerFontFamily("CV", normal="CV", bold="CV-Bold",
                                      italic=ita, boldItalic=bold_ita)
        return "CV", "CV-Bold"
    return "Helvetica", "Helvetica-Bold"


F, FB = _register_fonts()

# ------------------------------------------------------------------ styles
S_NAME = ParagraphStyle("name", fontName=F, fontSize=19, leading=23, textColor=INK)
S_CONTACT = ParagraphStyle("contact", fontName=F, fontSize=8.3, leading=11, textColor=TEXT)
S_H_LEFT = ParagraphStyle("h_left", fontName=F, fontSize=14, leading=18, textColor=INK,
                          spaceBefore=10, spaceAfter=5)
S_SKILL = ParagraphStyle("skill", fontName=F, fontSize=8.0, leading=10, textColor=TEXT)
S_LANG = ParagraphStyle("lang", fontName=F, fontSize=8.3, leading=11, textColor=TEXT)
S_LANG_R = ParagraphStyle("lang_r", parent=S_LANG, alignment=TA_RIGHT)
S_ACT = ParagraphStyle("act", fontName=F, fontSize=8.3, leading=11.5, textColor=TEXT)

S_HEADLINE = ParagraphStyle("headline", fontName=FB, fontSize=15.5, leading=19, textColor=INK)
S_SUMMARY = ParagraphStyle("summary", fontName=F, fontSize=8.6, leading=12, textColor=MUTED)
S_H_RIGHT = ParagraphStyle("h_right", fontName=F, fontSize=11.5, leading=14, textColor=INK,
                           spaceBefore=2, spaceAfter=7)
S_TITLE = ParagraphStyle("title", fontName=FB, fontSize=9.3, leading=12, textColor=INK)
S_COMPANY = ParagraphStyle("company", fontName=F, fontSize=8.3, leading=11, textColor=MUTED)
S_DATES = ParagraphStyle("dates", fontName=F, fontSize=8.3, leading=11, textColor=MUTED,
                         alignment=TA_RIGHT)
S_BULLET = ParagraphStyle("bullet", fontName=F, fontSize=8.4, leading=11.2, textColor=TEXT,
                          leftIndent=9, bulletIndent=0, spaceAfter=2.4)
S_EDU = ParagraphStyle("edu", fontName=F, fontSize=8.5, leading=11.5, textColor=TEXT,
                       leftIndent=9, bulletIndent=0, spaceAfter=3)

# ---------------------------------------------------------- ATS styles
# One column, black on white, no graphics: what an ATS parser reads unambiguously.
S_ATS_NAME = ParagraphStyle("ats_name", fontName=FB, fontSize=16, leading=19,
                            textColor=black, spaceAfter=2)
S_ATS_HEADLINE = ParagraphStyle("ats_headline", fontName=F, fontSize=11.5, leading=14,
                                textColor=black, spaceAfter=4)
S_ATS_CONTACT = ParagraphStyle("ats_contact", fontName=F, fontSize=9.5, leading=12,
                               textColor=black, spaceAfter=10)
S_ATS_H = ParagraphStyle("ats_h", fontName=FB, fontSize=11, leading=14, textColor=black,
                         spaceBefore=10, spaceAfter=4)
S_ATS_BODY = ParagraphStyle("ats_body", fontName=F, fontSize=9.7, leading=13.5,
                            textColor=black, spaceAfter=4)
S_ATS_TITLE = ParagraphStyle("ats_title", fontName=FB, fontSize=10, leading=13,
                             textColor=black, spaceBefore=6)
S_ATS_BULLET = ParagraphStyle("ats_bullet", fontName=F, fontSize=9.7, leading=13.5,
                              textColor=black, leftIndent=10, spaceAfter=2)
S_ATS_PLACE = ParagraphStyle("ats_place", fontName=F, fontSize=9.2, leading=12,
                             textColor=MUTED, spaceAfter=3)

# ---------------------------------------------------------- PRO styles
# For the human recruiter who scans 40 CVs: hierarchy instead of decoration,
# technologies grouped and visible at the top, selectable text end to end (so
# also readable by an ATS).
S_PRO_NAME = ParagraphStyle("pro_name", fontName=FB, fontSize=17.5, leading=21,
                            textColor=INK)
S_PRO_HEADLINE = ParagraphStyle("pro_headline", fontName=F, fontSize=10.8, leading=13.5,
                                textColor=ACCENT, spaceBefore=1)
S_PRO_CONTACT = ParagraphStyle("pro_contact", fontName=F, fontSize=8.6, leading=11,
                               textColor=MUTED, spaceBefore=3)
S_PRO_H = ParagraphStyle("pro_h", fontName=FB, fontSize=9.4, leading=12,
                         textColor=INK, spaceBefore=7, spaceAfter=0)
S_PRO_BODY = ParagraphStyle("pro_body", fontName=F, fontSize=8.8, leading=11.7,
                            textColor=TEXT)
S_PRO_TITLE = ParagraphStyle("pro_title", fontName=FB, fontSize=9.6, leading=12,
                             textColor=INK)
S_PRO_COMPANY = ParagraphStyle("pro_company", fontName=F, fontSize=8.7, leading=11,
                               textColor=MUTED)
S_PRO_DATES = ParagraphStyle("pro_dates", fontName=F, fontSize=8.6, leading=11,
                             textColor=MUTED, alignment=TA_RIGHT)
S_PRO_BULLET = ParagraphStyle("pro_bullet", fontName=F, fontSize=8.75, leading=11.4,
                              textColor=TEXT, leftIndent=10, bulletIndent=0,
                              spaceAfter=1.8)
S_PRO_SKILL_K = ParagraphStyle("pro_skill_k", fontName=FB, fontSize=8.6, leading=11.3,
                               textColor=INK)
S_PRO_SKILL_V = ParagraphStyle("pro_skill_v", fontName=F, fontSize=8.6, leading=11.3,
                               textColor=TEXT)


class Stars(Flowable):
    """Row of 5 stars; the first `filled` are solid."""

    def __init__(self, filled, total=5, size=4.2, gap=9.0):
        Flowable.__init__(self)
        self.filled, self.total, self.size, self.gap = filled, total, size, gap
        self.width = gap * total
        self.height = size * 2 + 1

    def _points(self, cx, cy, r):
        import math
        pts = []
        for i in range(10):
            ang = math.pi / 2 + i * math.pi / 5
            rad = r if i % 2 == 0 else r * 0.42
            pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
        return pts

    def draw(self):
        c = self.canv
        for i in range(self.total):
            cx = self.gap * i + self.gap / 2
            cy = self.height / 2
            p = c.beginPath()
            pts = self._points(cx, cy, self.size)
            p.moveTo(*pts[0])
            for x, y in pts[1:]:
                p.lineTo(x, y)
            p.close()
            if i < self.filled:
                c.setFillColor(INK)
                c.setStrokeColor(INK)
                c.drawPath(p, stroke=0, fill=1)
            else:
                c.setStrokeColor(INK)
                c.setLineWidth(0.5)
                c.drawPath(p, stroke=1, fill=0)


class Rule(Flowable):
    """Horizontal separator line."""

    def __init__(self, width, color=RULE, thickness=0.6, above=6, below=6):
        Flowable.__init__(self)
        self.width, self.color, self.thickness = width, color, thickness
        self.above, self.below = above, below
        self.height = above + below

    def draw(self):
        self.canv.setStrokeColor(self.color)
        self.canv.setLineWidth(self.thickness)
        self.canv.line(0, self.below, self.width, self.below)


class CircularPhoto(Flowable):
    """Photo clipped to a circle with a thin ring. For the --ats header."""

    def __init__(self, path, diameter, ring=RULE):
        Flowable.__init__(self)
        self.path, self.ring = path, ring
        self.width = self.height = diameter

    def draw(self):
        c, r = self.canv, self.width / 2
        c.saveState()
        p = c.beginPath()
        p.circle(r, r, r)
        c.clipPath(p, stroke=0, fill=0)
        c.drawImage(self.path, 0, 0, self.width, self.height,
                    preserveAspectRatio=True, anchor="c", mask="auto")
        c.restoreState()
        c.setStrokeColor(self.ring)
        c.setLineWidth(0.8)
        c.circle(r, r, r, stroke=1, fill=0)


def _photo_path(name):
    """A photo file named in a data module, looked up next to the data modules."""
    for d in paths.DATA_DIRS:
        candidate = d / name
        if candidate.exists():
            return str(candidate)
    return None


def _out_path(name):
    paths.OUT.mkdir(exist_ok=True)
    return str(paths.OUT / name)


def _background(c, data):
    """Colored band, grey column and circular photo."""
    c.setFillColor(GREY)
    c.rect(0, 0, COL_WIDTH, HEIGHT - BAND_HEIGHT, stroke=0, fill=1)

    c.setFillColor(ACCENT)
    c.rect(0, HEIGHT - BAND_HEIGHT, WIDTH, BAND_HEIGHT, stroke=0, fill=1)

    cy = HEIGHT - PHOTO_CY_TOP
    c.setFillColor(white)
    c.circle(PHOTO_CX, cy, PHOTO_R + 4.5, stroke=0, fill=1)
    photo = _photo_path(getattr(data, "PHOTO", "photo.png"))
    if photo:
        c.saveState()
        p = c.beginPath()
        p.circle(PHOTO_CX, cy, PHOTO_R)
        c.clipPath(p, stroke=0, fill=0)
        c.drawImage(photo, PHOTO_CX - PHOTO_R, cy - PHOTO_R,
                    2 * PHOTO_R, 2 * PHOTO_R, mask="auto")
        c.restoreState()


def _left_column(data):
    lb = _labels(data)
    f = [Paragraph(data.NAME, S_NAME), Spacer(1, 7)]
    for line in data.CONTACT:
        f.append(Paragraph(line, S_CONTACT))
        f.append(Spacer(1, 4.5))

    f.append(Paragraph(lb["skills"], S_H_LEFT))
    for label, n in data.SKILLS:
        t = Table([[Paragraph(label, S_SKILL), Stars(n)]],
                  colWidths=[LEFT_WIDTH - 48, 48])
        t.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (0, 0), 7),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        f.append(t)

    if data.LANGUAGES:
        f.append(Paragraph(lb["languages"], S_H_LEFT))
        rows = [[Paragraph(a, S_LANG), Paragraph(b, S_LANG_R)] for a, b in data.LANGUAGES]
        t = Table(rows, colWidths=[LEFT_WIDTH * 0.5, LEFT_WIDTH * 0.5])
        t.setStyle(TableStyle([
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 1),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        f.append(t)

    if data.ACTIVITIES:
        f.append(Paragraph(lb["activities"], S_H_LEFT))
        for a in data.ACTIVITIES:
            f.append(Paragraph(a, S_ACT))
            f.append(Spacer(1, 4))
    return f


def _right_column(data):
    lb = _labels(data)
    f = []
    if getattr(data, "SUMMARY", ""):
        f.append(Paragraph(data.SUMMARY, S_SUMMARY))
        f.append(Spacer(1, 12))

    f.append(Paragraph(lb["experience"], S_H_RIGHT))
    for i, e in enumerate(data.EXPERIENCE):
        head = Table(
            [[Paragraph(e["title"], S_TITLE), Paragraph(e["dates"], S_DATES)],
             [Paragraph(e["company"], S_COMPANY), ""]],
            colWidths=[RIGHT_WIDTH * 0.63, RIGHT_WIDTH * 0.37],
        )
        head.setStyle(TableStyle([
            ("SPAN", (0, 1), (1, 1)),          # the company uses the full width
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
        ]))
        f.append(head)
        f.append(Spacer(1, 5))
        for b in e["bullets"]:
            f.append(Paragraph(b, S_BULLET, bulletText="\u2022"))
        if i < len(data.EXPERIENCE) - 1:
            f.append(Spacer(1, 9))

    f.append(Rule(RIGHT_WIDTH, above=10, below=10))
    f.append(Paragraph(lb["education"], S_H_RIGHT))
    for item in data.EDUCATION:
        f.append(Paragraph(item, S_EDU, bulletText="\u2022"))
    return f


def build(data, out=None):
    """Two-column layout. Returns (path, warnings)."""
    out = out or _out_path(data.OUTPUT_FILE)
    c = rl_canvas.Canvas(out, pagesize=A4)
    c.setTitle(f"{data.NAME} - CV")
    c.setAuthor(data.NAME)
    c.setSubject(data.HEADLINE)

    _background(c, data)

    # Headline at the top of the right column. If it wraps to two lines, the
    # right column starts lower so it does not crowd the headline.
    p = Paragraph(data.HEADLINE, S_HEADLINE)
    _, th = p.wrap(RIGHT_WIDTH, 100)
    headline_base = HEIGHT - 92 - th
    p.drawOn(c, RIGHT_X, headline_base)
    right_top = min(headline_base - 22, HEIGHT - RIGHT_TOP)

    left = Frame(LEFT_MARGIN, FOOTER, LEFT_WIDTH, HEIGHT - LEFT_TOP - FOOTER,
                 leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    right = Frame(RIGHT_X, FOOTER, RIGHT_WIDTH, right_top - FOOTER,
                  leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)

    rest_l = _add(left, _left_column(data), c)
    rest_r = _add(right, _right_column(data), c)
    c.save()

    warnings = []
    if rest_l:
        warnings.append(f"left column: {len(rest_l)} element(s) did not fit")
    if rest_r:
        warnings.append(f"right column: {len(rest_r)} element(s) did not fit")
    return out, warnings


def build_ats(data, out=None):
    """One column, plain text, safe for an ATS. The layout to send.

    Same data module as build(): no content is invented or dropped here, only
    the layout changes. The SKILLS stars are dropped (a vector graphic with no
    text means nothing to a parser) and the labels remain, which is what an ATS
    matches against the posting.

    Optional settings in the data module:

      OUTPUT_FILE_ATS     PDF file name. The default "-ATS" suffix looks odd
                          when a recruiter opens the attachment.
      ATS_SCALE           factor over ALL font sizes, e.g. 0.9. The way to win
                          back a page without cutting content. Leading and
                          spacing scale too, so proportions hold.
      ATS_PHOTO           image file next to the data modules, clipped to a
                          circle at the top right. No photo without it.
      ATS_PHOTO_DIAMETER  diameter in points (default 72), scaled by ATS_SCALE.
      ATS_SKILL_GROUPS    list of (area, "tech · tech"): one line per area
                          instead of a single strip of labels.

    Returns (path, pages).
    """
    out = out or _out_path(
        getattr(data, "OUTPUT_FILE_ATS", None)
        or data.OUTPUT_FILE.replace(".pdf", "-ATS.pdf")
    )
    k = float(getattr(data, "ATS_SCALE", 1.0))
    lb = _labels(data)

    def S(style):
        """Copy of the style with everything scaled by k (identity when k == 1)."""
        if k == 1.0:
            return style
        return ParagraphStyle(
            f"{style.name}_k", parent=style,
            fontSize=style.fontSize * k,
            leading=style.leading * k,
            spaceBefore=style.spaceBefore * k,
            spaceAfter=style.spaceAfter * k,
        )

    s_name, s_headline, s_contact = S(S_ATS_NAME), S(S_ATS_HEADLINE), S(S_ATS_CONTACT)
    s_h, s_body, s_title, s_bullet = S(S_ATS_H), S(S_ATS_BODY), S(S_ATS_TITLE), S(S_ATS_BULLET)
    s_dates = ParagraphStyle("ats_dates_k", parent=s_title, alignment=TA_RIGHT,
                             spaceBefore=0)
    s_place = S(S_ATS_PLACE)
    # Left and right margins (44 + 44) plus the 6 pt inner padding per side that
    # SimpleDocTemplate gives its frame. Without subtracting that padding, the
    # tables (photo header, title/dates row) overflow 6 pt to the left.
    USABLE = WIDTH - 88.0 - 12.0

    doc = SimpleDocTemplate(
        out, pagesize=A4,
        leftMargin=44, rightMargin=44, topMargin=40, bottomMargin=40,
        title=f"{data.NAME} - CV", author=data.NAME,
    )
    header = [
        Paragraph(data.NAME, s_name),
        Paragraph(data.HEADLINE, s_headline),
        Paragraph(" | ".join(data.CONTACT), s_contact),
    ]
    photo = getattr(data, "ATS_PHOTO", None)
    photo = _photo_path(photo) if photo else None
    if photo:
        # Top right, level with the name: it does not cross the eye's path
        # (current title -> dates on the right).
        d = float(getattr(data, "ATS_PHOTO_DIAMETER", 72)) * k
        t = Table([[header, CircularPhoto(photo, d)]],
                  colWidths=[USABLE - d - 14, d + 14])
        t.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN", (1, 0), (1, 0), "RIGHT"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ]))
        story = [t]
    else:
        story = header

    if getattr(data, "SUMMARY", ""):
        story.append(Paragraph(lb["summary"].upper(), s_h))
        story.append(Paragraph(data.SUMMARY, s_body))

    story.append(Paragraph(lb["skills_ats"].upper(), s_h))
    groups = getattr(data, "ATS_SKILL_GROUPS", None)
    if groups:
        for area, techs in groups:
            story.append(Paragraph(f'<font name="{FB}">{area}:</font> {techs}', s_bullet))
    else:
        story.append(Paragraph(" · ".join(label for label, _ in data.SKILLS), s_body))

    story.append(Paragraph(lb["experience"].upper(), s_h))
    for e in data.EXPERIENCE:
        # Title and company on the left, dates on the RIGHT, same line. Not
        # aesthetics: the Ladders eye-tracking study (2018, 7.4 s average scan)
        # shows recruiters read title and company, then glance right for dates.
        # If the dates sit below, that glance finds nothing.
        row = Table(
            [[Paragraph(f"{e['title']} — {e['company']}", s_title),
              Paragraph(e["dates"], s_dates)]],
            colWidths=[USABLE * 0.66, USABLE * 0.34],
        )
        row.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 6 * k),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ]))
        story.append(row)
        # Location and work mode on their own line, in grey: context, not a scan
        # target, and it competes with the title if it is black.
        if e.get("location"):
            story.append(Paragraph(e["location"], s_place))
        for b in e["bullets"]:
            story.append(Paragraph(f"- {b}", s_bullet))

    story.append(Paragraph(lb["education"].upper(), s_h))
    for item in data.EDUCATION:
        story.append(Paragraph(f"- {item}", s_bullet))

    if data.LANGUAGES:
        story.append(Paragraph(lb["languages"].upper(), s_h))
        story.append(Paragraph(" | ".join(f"{a}: {b}" for a, b in data.LANGUAGES), s_body))

    if data.ACTIVITIES:
        story.append(Paragraph(lb["activities"].upper(), s_h))
        for a in data.ACTIVITIES:
            story.append(Paragraph(f"- {a}", s_bullet))

    doc.build(story)
    pages = doc.page
    if pages > 1:
        print(f"WARNING: the CV takes {pages} pages. Lower ATS_SCALE in the data "
              f"module, or cut content.")
    return out, pages


PRO_MARGIN = 42.0
PRO_WIDTH = WIDTH - 2 * PRO_MARGIN


def _pro_heading(text):
    """Section heading: uppercase plus a thin rule right under it."""
    return [Paragraph(text.upper(), S_PRO_H),
            Rule(PRO_WIDTH, color=ACCENT, thickness=0.8, above=2, below=3.2)]


def build_pro(data, out=None):
    """Sober one column for the human recruiter.

    If the data module defines SKILL_GROUPS, a list of (area, "tech, tech"), it
    prints them grouped, which is how a recruiter searches; otherwise it falls
    back to SKILLS, joined by a middle dot, without the stars.

    Returns (path, pages).
    """
    out = out or _out_path(data.OUTPUT_FILE.replace(".pdf", "-Pro.pdf"))
    lb = _labels(data)
    doc = SimpleDocTemplate(
        out, pagesize=A4,
        leftMargin=PRO_MARGIN, rightMargin=PRO_MARGIN, topMargin=34, bottomMargin=28,
        title=f"{data.NAME} - CV", author=data.NAME, subject=data.HEADLINE,
    )

    f = [Paragraph(data.NAME, S_PRO_NAME),
         Paragraph(data.HEADLINE, S_PRO_HEADLINE),
         Paragraph(" &nbsp;·&nbsp; ".join(data.CONTACT), S_PRO_CONTACT),
         Rule(PRO_WIDTH, color=RULE, thickness=0.7, above=7, below=1)]

    if getattr(data, "SUMMARY", ""):
        f.append(Paragraph(data.SUMMARY, S_PRO_BODY))

    f += _pro_heading(lb["skills"])
    groups = getattr(data, "SKILL_GROUPS", None)
    if groups:
        rows = [[Paragraph(area, S_PRO_SKILL_K), Paragraph(value, S_PRO_SKILL_V)]
                for area, value in groups]
        t = Table(rows, colWidths=[112, PRO_WIDTH - 112])
        t.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (0, 0), 8),
            ("RIGHTPADDING", (1, 0), (1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3.2),
        ]))
        f.append(t)
    else:
        f.append(Paragraph(" · ".join(s for s, _ in data.SKILLS), S_PRO_BODY))

    f += _pro_heading(lb["experience"])
    for i, e in enumerate(data.EXPERIENCE):
        head = Table(
            [[Paragraph(e["title"], S_PRO_TITLE), Paragraph(e["dates"], S_PRO_DATES)],
             [Paragraph(e["company"], S_PRO_COMPANY), ""]],
            colWidths=[PRO_WIDTH * 0.66, PRO_WIDTH * 0.34],
        )
        head.setStyle(TableStyle([
            ("SPAN", (0, 1), (1, 1)),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
        ]))
        f.append(head)
        f.append(Spacer(1, 3.5))
        for b in e["bullets"]:
            f.append(Paragraph(b, S_PRO_BULLET, bulletText="•"))
        if i < len(data.EXPERIENCE) - 1:
            f.append(Spacer(1, 6))

    f += _pro_heading(lb["education"])
    for item in data.EDUCATION:
        f.append(Paragraph(item, S_PRO_BULLET, bulletText="•"))

    # Languages and activities share one row to save height.
    if data.LANGUAGES or data.ACTIVITIES:
        langs = " · ".join(f"<b>{a}:</b> {b}" for a, b in data.LANGUAGES)
        acts = " · ".join(data.ACTIVITIES)
        f += _pro_heading(f"{lb['languages']} / {lb['activities']}" if acts else lb["languages"])
        parts = [p for p in (langs, acts) if p]
        f.append(Paragraph(" &nbsp;|&nbsp; ".join(parts), S_PRO_BODY))

    doc.build(f)
    return out, doc.page


def _add(frame, flowables, c):
    """Puts the flowables in the frame; returns the ones that did not fit."""
    pending = list(flowables)
    frame.addFromList(pending, c)
    return pending


def write_png(pdf):
    """Renders each page next to the PDF. Returns the paths."""
    import pypdfium2
    doc = pypdfium2.PdfDocument(pdf)
    base = os.path.splitext(pdf)[0]
    written = []
    try:
        for i, page in enumerate(doc, start=1):
            path = f"{base}.png" if len(doc) == 1 else f"{base}-{i}.png"
            page.render(scale=1.5).to_pil().save(path)
            written.append(path)
    finally:
        doc.close()
    return written


def _requested_modules(argv):
    if argv and argv[0] == "--all":
        d = paths.active_dir()
        names = sorted({os.path.splitext(os.path.basename(p))[0]
                        for folder in (d / "cvs", d)
                        for p in glob.glob(str(folder / "cv_*.py"))})
        return names or ["cv_base"]
    if argv:
        return [os.path.splitext(os.path.basename(a))[0] for a in argv]
    return ["cv_base"]


def main(argv):
    # File names carry the name of the candidate: a Windows console in cp1252 would
    # crash on the letters it lacks.
    sys.stdout.reconfigure(errors="replace")
    ats = "--ats" in argv
    pro = "--pro" in argv
    png = "--png" in argv
    argv = [a for a in argv if a not in ("--ats", "--pro", "--png")]
    paths.enable_data_imports()

    warned = False
    for name in _requested_modules(argv):
        try:
            mod = importlib.import_module(name)
        except ImportError as err:
            print(f"Cannot import data module '{name}': {err}")
            sys.exit(2)

        # build_ats() reads SKILLS: without them the module goes to --pro.
        if ats and hasattr(mod, "SKILLS"):
            out, pages = build_ats(mod)
            print(f"PDF written: {out} ({pages} page{'s' if pages > 1 else ''})")
            if png:
                print("Image written: " + ", ".join(write_png(out)))
            continue

        # A module that only defines SKILL_GROUPS cannot be drawn with the
        # two-column layout (it needs the stars), so it goes to --pro.
        if pro or not hasattr(mod, "SKILLS"):
            out, pages = build_pro(mod)
            print(f"PDF written: {out} ({pages} page{'s' if pages > 1 else ''})")
            if png:
                print("Image written: " + ", ".join(write_png(out)))
            if pages > 1:
                warned = True
                print(f"  WARNING: {pages} pages. Cut content in {name}.py.")
            continue

        out, warnings = build(mod)
        print(f"PDF written: {out}")
        if png:
            print("Image written: " + ", ".join(write_png(out)))
        if warnings:
            warned = True
            print("  WARNING: the content does not fit on one page:")
            for w in warnings:
                print(f"   - {w}")
            print(f"  Cut bullets or skills in {name}.py.")
    if warned:
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1:])
