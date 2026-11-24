"""Render branded Strategic Business Planning reports."""
from html import escape
from io import BytesIO
from textwrap import shorten

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, SimpleDocTemplate

from .strategic import TITLES, edition

NAVY = colors.HexColor("#172B44")
TEAL = colors.HexColor("#156D67")
TEXT = colors.HexColor("#243247")
STYLES = {
    "title": ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=23, leading=27,
                            textColor=NAVY, spaceAfter=8),
    "meta": ParagraphStyle("meta", fontSize=10, leading=14, textColor=TEXT, spaceAfter=14),
    "heading": ParagraphStyle("heading", fontName="Helvetica-Bold", fontSize=11, leading=14,
                              textColor=TEAL, spaceBefore=9, spaceAfter=4, keepWithNext=True),
    "summary": ParagraphStyle("summary", fontSize=11, leading=15, textColor=TEXT, spaceAfter=5),
    "body": ParagraphStyle("body", fontSize=10, leading=14, textColor=TEXT,
                           spaceAfter=5, splitLongWords=True),
}


def render(report, kind, mode, revision=None):
    groups = edition(report, kind, mode)
    target = BytesIO()
    document = SimpleDocTemplate(target, pagesize=letter, topMargin=63, bottomMargin=57,
                                 leftMargin=48, rightMargin=48, title=TITLES[kind],
                                 author="Smart Web Advisors")
    metadata = f"{report['business_name']} · {mode.capitalize()} edition"
    if revision:
        metadata += f" · v{revision['version']} · {revision['status'].capitalize()}"
    story = [paragraph(TITLES[kind], "title"), paragraph(metadata, "meta")]
    for title, lines in groups:
        story.append(paragraph(title, "heading"))
        for line in lines:
            # Bound the single-page edition while retaining the complete consultant export.
            if mode == "leadership":
                line = shorten(line.replace(" | ", " · "), width=245, placeholder=" …")
            story.append(paragraph(line, "summary" if mode == "leadership" else "body"))
    if mode == "leadership":
        story.append(paragraph("See the consultant edition for all entries and source detail.", "meta"))
    document.build(story, onFirstPage=page_frame, onLaterPages=page_frame)
    if mode == "leadership" and document.page != 1:
        raise ValueError("Leadership PDF exceeds one page")
    return target.getvalue()


def paragraph(text, style):
    return Paragraph(escape(text), STYLES[style])


def page_frame(canvas, document):
    width, height = letter
    canvas.saveState()
    canvas.setFillColor(NAVY)
    canvas.rect(0, height - 43, width, 43, fill=1, stroke=0)
    canvas.setFillColor(colors.white)
    canvas.setFont("Helvetica-Bold", 10)
    canvas.drawString(48, height - 27, "SMART WEB ADVISORS")
    canvas.setFont("Helvetica", 9)
    canvas.drawRightString(width - 48, height - 27, "BUSINESS GROWTH ADVISOR")
    canvas.setStrokeColor(TEAL)
    canvas.line(48, 43, width - 48, 43)
    canvas.setFillColor(TEXT)
    canvas.setFont("Helvetica", 9)
    canvas.drawString(48, 29, "Strategic Business Planning")
    canvas.drawRightString(width - 48, 29, f"{document.page}")
    canvas.restoreState()
