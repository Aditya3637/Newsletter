"""Assembles newsletter sections from processed content."""
import re
from datetime import datetime, timezone

from src.template_engine.templates import get_template
from config import AUDIENCE_CONFIGS


def _esc(text: str) -> str:
    """Minimal HTML escaping for inline text values."""
    return (text or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _para(text: str) -> str:
    """Wrap paragraphs in <p> tags."""
    paragraphs = [p.strip() for p in re.split(r"\n{2,}", text.strip()) if p.strip()]
    if not paragraphs:
        return f"<p>{_esc(text)}</p>"
    return "".join(f"<p>{_esc(p)}</p>" for p in paragraphs)


def _build_quote_html(quote: dict) -> str:
    attribution = _esc(quote.get("speaker", ""))
    if quote.get("title"):
        attribution += f", <em>{_esc(quote['title'])}</em>"
    return (
        f'<blockquote class="pull-quote">'
        f'<p>"{_esc(quote["quote"])}"</p>'
        f'<cite>— {attribution}</cite>'
        f"</blockquote>"
    )


# ---------------------------------------------------------------------------
# Section builders
# ---------------------------------------------------------------------------

def _build_header(
    topic: str,
    audience_key: str,
    region: str,
    nl_title: str = "",
    author_name: str = "",
    brand_color: str = "#2563EB",
) -> str:
    cfg = AUDIENCE_CONFIGS.get(audience_key, AUDIENCE_CONFIGS["executive"])
    issue_date = datetime.now(timezone.utc).strftime("%B %d, %Y")
    audience_label = cfg["name"]
    display_title = nl_title or f"{topic} — Insights"
    author_line = f'<span class="nl-author">By {_esc(author_name)}</span>' if author_name else ""
    return (
        f'<div class="nl-header" style="--brand-color:{_esc(brand_color)}">'
        f'<div class="nl-brand">AI Newsletter Creator</div>'
        f'<h1 class="nl-title">{_esc(display_title)}</h1>'
        f'<div class="nl-meta">'
        f'<span class="nl-date">{issue_date}</span>'
        f'<span class="nl-audience">{audience_label} Edition</span>'
        f'<span class="nl-region">{_esc(region)}</span>'
        f"{author_line}"
        f"</div></div>"
    )


def _build_executive_summary(exec_bullets: list[str]) -> str:
    items = "".join(f"<li>{_esc(b)}</li>" for b in exec_bullets)
    return (
        f'<div class="exec-summary">'
        f"<ul class=\"exec-bullets\">{items}</ul>"
        f"</div>"
    )


def _build_top_news(articles: list[dict], max_items: int = 3) -> str:
    html = []
    for art in articles[:max_items]:
        quotes_html = "".join(_build_quote_html(q) for q in art.get("quotes", [])[:1])
        source_link = (
            f'<a href="{_esc(art["url"])}" target="_blank" rel="noopener" class="source-link">'
            f'{_esc(art.get("source", "Source"))}</a>'
        )
        html.append(
            f'<article class="news-item">'
            f'<h3 class="news-headline">{_esc(art["title"])}</h3>'
            f'<p class="news-summary">{_esc(art.get("summary", ""))}</p>'
            f"{quotes_html}"
            f'<div class="news-meta">Source: {source_link} · {_esc(art.get("published", "")[:16])}</div>'
            f"</article>"
        )
    return "\n".join(html)


def _build_news_deep_dive(articles: list[dict], max_items: int = 5) -> str:
    html = []
    for art in articles[:max_items]:
        quotes_html = "".join(_build_quote_html(q) for q in art.get("quotes", [])[:2])
        source_link = (
            f'<a href="{_esc(art["url"])}" target="_blank" rel="noopener" class="source-link">'
            f'{_esc(art.get("source", "Source"))}</a>'
        )
        html.append(
            f'<article class="news-item deep">'
            f'<h3 class="news-headline">{_esc(art["title"])}</h3>'
            f'<p class="news-summary">{_esc(art.get("summary", ""))}</p>'
            f"{quotes_html}"
            f'<div class="news-meta">Source: {source_link} · {_esc(art.get("published", "")[:16])}</div>'
            f"</article>"
        )
    return "\n".join(html)


def _build_lead_story(articles: list[dict], summaries: list[str]) -> str:
    """Lead story for general audience – first article with context."""
    art = articles[0] if articles else {}
    quotes_html = "".join(_build_quote_html(q) for q in art.get("quotes", [])[:1])
    extra = f'<p class="context-note">{_esc(summaries[1])}</p>' if len(summaries) > 1 else ""
    return (
        f'<div class="lead-story">'
        f'<h2 class="lead-headline">{_esc(art.get("title", ""))}</h2>'
        f'<p class="lead-summary">{_esc(art.get("summary", ""))}</p>'
        f"{quotes_html}{extra}"
        f'<a href="{_esc(art.get("url","#"))}" class="read-more" target="_blank">Read full story →</a>'
        f"</div>"
    )


def _build_key_highlights(exec_bullets: list[str]) -> str:
    items = "".join(
        f'<li class="highlight-item"><span class="highlight-num">{i+1}</span>'
        f'<span>{_esc(b)}</span></li>'
        for i, b in enumerate(exec_bullets)
    )
    return f'<ol class="highlights-list">{items}</ol>'


def _build_explainer(intro_text: str) -> str:
    return _para(intro_text)


def _build_intro(intro_text: str) -> str:
    return _para(intro_text)


def _build_analysis(analysis_text: str) -> str:
    html = _para(analysis_text)
    return (
        f'<div class="analysis-section">'
        f'<div class="analysis-label">AI-Assisted Analysis — Please review before publishing</div>'
        f"{html}"
        f"</div>"
    )


def _build_company_spotlights(spotlights: list[dict]) -> str:
    html = []
    for sp in spotlights:
        quotes_html = "".join(_build_quote_html(q) for q in sp.get("quotes", [])[:1])
        html.append(
            f'<div class="spotlight-card">'
            f'<h3 class="spotlight-name">{_esc(sp["company"])}</h3>'
            f'<p class="spotlight-text">{_esc(sp.get("text", ""))}</p>'
            f"{quotes_html}"
            f"</div>"
        )
    return "\n".join(html) if html else "<p>No company spotlights available for this topic.</p>"


def _build_data_charts(charts: list[dict]) -> str:
    if not charts:
        return "<p>Chart data not available for this topic.</p>"
    html = []
    for chart in charts:
        html.append(
            f'<figure class="chart-figure">'
            f'<img src="data:image/png;base64,{chart["image_b64"]}" '
            f'alt="{_esc(chart["title"])}" class="chart-img"/>'
            f'<figcaption><strong>{_esc(chart["title"])}</strong> — {_esc(chart.get("caption",""))}'
            f'<br/><small>Source: {_esc(chart.get("source",""))}</small></figcaption>'
            f"</figure>"
        )
    return "\n".join(html)


def _build_references(articles: list[dict]) -> str:
    refs = []
    for i, art in enumerate(articles):
        refs.append(
            f'<li value="{i+1}">'
            f'<a href="{_esc(art["url"])}" target="_blank" rel="noopener">'
            f'{_esc(art["title"])}</a> — {_esc(art.get("source",""))} '
            f'({_esc(art.get("published","")[:10])})</li>'
        )
    return f'<ol class="references-list">{chr(10).join(refs)}</ol>'


# ---------------------------------------------------------------------------
# Main assembler
# ---------------------------------------------------------------------------

def assemble_newsletter(
    topic: str,
    audience_key: str,
    articles: list[dict],
    summaries: list[str],
    exec_bullets: list[str],
    intro_text: str,
    analysis_text: str,
    company_spotlights: list[dict],
    charts: list[dict],
    region: str = "India",
    nl_title: str = "",
    author_name: str = "",
    brand_color: str = "#2563EB",
) -> list[dict]:
    """
    Merge generated content into template section specs and return
    a list of section dicts with .html_content populated.
    """
    template_specs = get_template(audience_key)
    sections = []

    builders = {
        "header": lambda: _build_header(topic, audience_key, region, nl_title, author_name, brand_color),
        "executive_summary": lambda: _build_executive_summary(exec_bullets),
        "top_news": lambda: _build_top_news(articles),
        "news_deep_dive": lambda: _build_news_deep_dive(articles),
        "lead_story": lambda: _build_lead_story(articles, summaries),
        "key_highlights": lambda: _build_key_highlights(exec_bullets),
        "explainer": lambda: _build_explainer(intro_text),
        "intro": lambda: _build_intro(intro_text),
        "analysis": lambda: _build_analysis(analysis_text),
        "company_spotlights": lambda: _build_company_spotlights(company_spotlights),
        "data_charts": lambda: _build_data_charts(charts),
        "references": lambda: _build_references(articles),
    }

    for spec in template_specs:
        builder = builders.get(spec["type"])
        content = builder() if builder else "<p>Content not available.</p>"
        section = dict(spec)
        section["html_content"] = content
        section["source_urls"] = [a["url"] for a in articles[:5]]
        sections.append(section)

    return sections
