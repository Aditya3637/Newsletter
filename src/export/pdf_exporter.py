"""Export newsletter as a PDF using ReportLab."""
import io
import re
import base64
from datetime import datetime, timezone

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm, mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, HRFlowable,
    Image, PageBreak, KeepTogether, ListFlowable, ListItem,
)
from reportlab.platypus.flowables import HRFlowable
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT, TA_JUSTIFY
from reportlab.pdfbase import pdfmetrics


# ---------------------------------------------------------------------------
# Style definitions
# ---------------------------------------------------------------------------

BRAND_BLUE = colors.HexColor("#2563EB")
DARK = colors.HexColor("#1E293B")
MID_GRAY = colors.HexColor("#475569")
LIGHT_GRAY = colors.HexColor("#94A3B8")
BG_LIGHT = colors.HexColor("#EFF6FF")
WHITE = colors.white

PAGE_W, PAGE_H = A4
MARGIN = 2.2 * cm


def _build_styles():
    styles = getSampleStyleSheet()
    custom = {
        "NLTitle": ParagraphStyle(
            "NLTitle", fontSize=22, fontName="Helvetica-Bold",
            textColor=WHITE, alignment=TA_LEFT, spaceAfter=6,
            leading=26,
        ),
        "NLBrand": ParagraphStyle(
            "NLBrand", fontSize=9, fontName="Helvetica",
            textColor=colors.HexColor("#BFDBFE"),
            alignment=TA_LEFT, spaceAfter=4,
        ),
        "NLDate": ParagraphStyle(
            "NLDate", fontSize=9, fontName="Helvetica",
            textColor=colors.HexColor("#BFDBFE"), alignment=TA_LEFT,
        ),
        "SectionHeading": ParagraphStyle(
            "SectionHeading", fontSize=11, fontName="Helvetica-Bold",
            textColor=BRAND_BLUE, spaceBefore=14, spaceAfter=6,
            borderPadding=(0, 0, 4, 0),
        ),
        "NewsHeadline": ParagraphStyle(
            "NewsHeadline", fontSize=12, fontName="Helvetica-Bold",
            textColor=DARK, spaceBefore=10, spaceAfter=4,
        ),
        "BodyText": ParagraphStyle(
            "BodyText", fontSize=10, fontName="Helvetica",
            textColor=MID_GRAY, leading=15, spaceAfter=8,
            alignment=TA_JUSTIFY,
        ),
        "BulletItem": ParagraphStyle(
            "BulletItem", fontSize=10, fontName="Helvetica",
            textColor=MID_GRAY, leading=15, spaceAfter=4,
            leftIndent=10, bulletIndent=0,
        ),
        "QuoteText": ParagraphStyle(
            "QuoteText", fontSize=10, fontName="Helvetica-Oblique",
            textColor=BRAND_BLUE, leading=15, leftIndent=12,
            rightIndent=12, spaceAfter=4, spaceBefore=8,
        ),
        "QuoteCite": ParagraphStyle(
            "QuoteCite", fontSize=8, fontName="Helvetica",
            textColor=LIGHT_GRAY, leftIndent=12, spaceAfter=8,
        ),
        "SpotlightName": ParagraphStyle(
            "SpotlightName", fontSize=11, fontName="Helvetica-Bold",
            textColor=DARK, spaceBefore=8, spaceAfter=4,
        ),
        "Caption": ParagraphStyle(
            "Caption", fontSize=8, fontName="Helvetica-Oblique",
            textColor=LIGHT_GRAY, alignment=TA_CENTER, spaceAfter=8,
        ),
        "RefItem": ParagraphStyle(
            "RefItem", fontSize=8, fontName="Helvetica",
            textColor=LIGHT_GRAY, leading=12, spaceAfter=2,
        ),
        "AnalysisNote": ParagraphStyle(
            "AnalysisNote", fontSize=8, fontName="Helvetica-Oblique",
            textColor=LIGHT_GRAY, spaceAfter=8,
        ),
        "MetaSource": ParagraphStyle(
            "MetaSource", fontSize=8, fontName="Helvetica",
            textColor=LIGHT_GRAY, spaceAfter=6,
        ),
    }
    return custom


def _strip_html(text: str) -> str:
    return re.sub(r"<[^>]+>", "", text or "")


def _split_paragraphs(html: str) -> list[str]:
    paras = re.split(r"</?p[^>]*>|<br\s*/?>", html)
    return [_strip_html(p).strip() for p in paras if _strip_html(p).strip()]


def _parse_list_items(html: str) -> list[str]:
    items = re.findall(r"<li[^>]*>(.*?)</li>", html, re.DOTALL)
    return [_strip_html(i).strip() for i in items if _strip_html(i).strip()]


def _b64_to_image(b64str: str, max_width: float, max_height: float) -> Image | None:
    try:
        data = base64.b64decode(b64str)
        img = Image(io.BytesIO(data))
        w, h = img.imageWidth, img.imageHeight
        ratio = min(max_width / w, max_height / h, 1.0)
        img.drawWidth = w * ratio
        img.drawHeight = h * ratio
        return img
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Header canvas callback
# ---------------------------------------------------------------------------

def _header_canvas(canvas, doc, topic: str, issue_date: str):
    canvas.saveState()
    canvas.setFillColor(colors.HexColor("#1E3A5F"))
    canvas.rect(0, PAGE_H - 7 * cm, PAGE_W, 7 * cm, fill=True, stroke=False)
    # gradient overlay rectangle
    canvas.setFillColor(colors.HexColor("#2563EB"))
    canvas.setFillAlpha(0.4)
    canvas.rect(PAGE_W * 0.5, PAGE_H - 7 * cm, PAGE_W * 0.5, 7 * cm, fill=True, stroke=False)
    canvas.setFillAlpha(1.0)
    # Brand text
    canvas.setFillColor(colors.HexColor("#BFDBFE"))
    canvas.setFont("Helvetica", 8)
    canvas.drawString(MARGIN, PAGE_H - 2 * cm, "AI NEWSLETTER CREATOR")
    # Title
    canvas.setFillColor(WHITE)
    canvas.setFont("Helvetica-Bold", 20)
    title_text = f"{topic} — Insights"
    canvas.drawString(MARGIN, PAGE_H - 3.5 * cm, title_text[:55])
    # Date
    canvas.setFillColor(colors.HexColor("#BFDBFE"))
    canvas.setFont("Helvetica", 9)
    canvas.drawString(MARGIN, PAGE_H - 4.8 * cm, issue_date)
    canvas.restoreState()


def _footer_canvas(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#E2E8F0"))
    canvas.line(MARGIN, 1.8 * cm, PAGE_W - MARGIN, 1.8 * cm)
    canvas.setFillColor(LIGHT_GRAY)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(MARGIN, 1.2 * cm,
                      "AI-assisted content. Please verify facts before publishing.")
    canvas.drawRightString(PAGE_W - MARGIN, 1.2 * cm, f"Page {doc.page}")
    canvas.restoreState()


# ---------------------------------------------------------------------------
# Section content → flowable converters
# ---------------------------------------------------------------------------

def _flowables_for_section(section: dict, styles: dict) -> list:
    sid = section.get("id", "")
    title = section.get("title", "")
    html = section.get("html_content", "")
    flowables = []

    if sid == "header":
        return []  # header handled by canvas callback

    # Section heading
    flowables.append(
        Paragraph(title.upper(), styles["SectionHeading"])
    )
    flowables.append(
        HRFlowable(width="100%", thickness=1.5, color=BRAND_BLUE, spaceAfter=8)
    )

    if sid in ("executive_summary", "key_highlights"):
        items = _parse_list_items(html)
        for item in items:
            flowables.append(Paragraph(f"• {item}", styles["BulletItem"]))

    elif sid in ("top_news", "news_deep_dive"):
        articles_html = re.split(r'<article[^>]*>', html)[1:]
        for art_html in articles_html:
            h3_match = re.search(r"<h3[^>]*>(.*?)</h3>", art_html, re.DOTALL)
            headline = _strip_html(h3_match.group(1)) if h3_match else ""
            summary_match = re.search(r'class="news-summary"[^>]*>(.*?)</p>', art_html, re.DOTALL)
            summary = _strip_html(summary_match.group(1)) if summary_match else ""
            source_match = re.search(r'class="source-link"[^>]*>(.*?)</a>', art_html, re.DOTALL)
            source = _strip_html(source_match.group(1)) if source_match else ""

            if headline:
                flowables.append(Paragraph(headline, styles["NewsHeadline"]))
            if summary:
                flowables.append(Paragraph(summary, styles["BodyText"]))

            # Quotes
            quotes = re.findall(
                r'<blockquote[^>]*>.*?<p>"(.*?)"</p>.*?<cite>—\s*(.*?)</cite>',
                art_html, re.DOTALL
            )
            for quote_text, cite_text in quotes:
                flowables.append(Paragraph(f'"{_strip_html(quote_text)}"', styles["QuoteText"]))
                flowables.append(Paragraph(f"— {_strip_html(cite_text)}", styles["QuoteCite"]))

            if source:
                flowables.append(Paragraph(f"Source: {source}", styles["MetaSource"]))
            flowables.append(Spacer(1, 4 * mm))

    elif sid == "analysis":
        note = "AI-Assisted Analysis — Please review before publishing"
        flowables.append(Paragraph(note, styles["AnalysisNote"]))
        for para in _split_paragraphs(html):
            if para and para != note:
                flowables.append(Paragraph(para, styles["BodyText"]))

    elif sid in ("intro", "explainer", "lead_story"):
        paras = _split_paragraphs(html)
        for para in paras:
            flowables.append(Paragraph(para, styles["BodyText"]))

    elif sid == "company_spotlights":
        cards = re.split(r'<div class="spotlight-card">', html)[1:]
        for card_html in cards:
            name_match = re.search(r'<h3[^>]*>(.*?)</h3>', card_html, re.DOTALL)
            name = _strip_html(name_match.group(1)) if name_match else ""
            text_match = re.search(r'<p class="spotlight-text"[^>]*>(.*?)</p>', card_html, re.DOTALL)
            text = _strip_html(text_match.group(1)) if text_match else ""
            if name:
                flowables.append(Paragraph(name, styles["SpotlightName"]))
            if text:
                flowables.append(Paragraph(text, styles["BodyText"]))
            flowables.append(Spacer(1, 3 * mm))

    elif sid == "data_charts":
        figures = re.findall(
            r'<img src="data:image/png;base64,([^"]+)"[^>]*/?>.*?<figcaption>(.*?)</figcaption>',
            html, re.DOTALL
        )
        for b64, caption_html in figures:
            img = _b64_to_image(b64, PAGE_W - 2 * MARGIN, 10 * cm)
            if img:
                flowables.append(img)
                flowables.append(Paragraph(_strip_html(caption_html), styles["Caption"]))
                flowables.append(Spacer(1, 4 * mm))

    elif sid == "references":
        ref_items = re.findall(r'<li[^>]*>(.*?)</li>', html, re.DOTALL)
        for i, item in enumerate(ref_items, 1):
            text = _strip_html(item)
            # Remove embedded URL from display
            text = re.sub(r'https?://\S+', '', text).strip()
            flowables.append(Paragraph(f"{i}. {text}", styles["RefItem"]))

    else:
        for para in _split_paragraphs(html):
            flowables.append(Paragraph(para, styles["BodyText"]))

    flowables.append(Spacer(1, 6 * mm))
    return flowables


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def export_pdf(job: dict) -> bytes:
    """Render newsletter to PDF and return bytes."""
    topic = job.get("topic", "Newsletter")
    issue_date = datetime.now(timezone.utc).strftime("%B %d, %Y")
    sections = job.get("sections", [])
    styles = _build_styles()

    buf = io.BytesIO()

    def _on_page(canvas, doc):
        _header_canvas(canvas, doc, topic, issue_date)
        _footer_canvas(canvas, doc)

    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=7.5 * cm,
        bottomMargin=2.5 * cm,
        title=f"{topic} — Newsletter",
        author="AI Newsletter Creator",
    )

    story = []
    for i, section in enumerate(sections):
        flowables = _flowables_for_section(section, styles)
        if flowables:
            story.extend(flowables)
        # Page break between major pages
        if section.get("page", 1) != sections[min(i + 1, len(sections) - 1)].get("page", 1):
            story.append(PageBreak())

    doc.build(story, onFirstPage=_on_page, onLaterPages=_on_page)
    buf.seek(0)
    return buf.read()
