"""Claude AI integration for all NLP processing tasks."""
import re
import json
import textwrap
from typing import Optional

import anthropic

from config import ANTHROPIC_API_KEY, SUMMARIZATION_MODEL, ANALYSIS_MODEL


def _get_client() -> anthropic.Anthropic:
    return anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)


def _call(model: str, system: str, user: str, max_tokens: int = 600) -> str:
    """Single Claude API call. Returns response text or empty string on error."""
    client = _get_client()
    msg = client.messages.create(
        model=model,
        max_tokens=max_tokens,
        system=system,
        messages=[{"role": "user", "content": user}],
    )
    return msg.content[0].text.strip() if msg.content else ""


# ---------------------------------------------------------------------------
# Article summarization
# ---------------------------------------------------------------------------

SUMMARIZE_SYSTEM = textwrap.dedent("""
    You are a professional news editor. Summarize the given article into
    2-3 crisp sentences (80-120 words) for an industry newsletter.
    Focus on: what happened, who is involved, why it matters.
    Write in third person, present-tense news style.
    Output ONLY the summary text, no preamble.
""").strip()


def summarize_article(title: str, content: str, topic: str) -> str:
    """Return a 2-3 sentence summary of the article."""
    user = f"Topic context: {topic}\n\nArticle title: {title}\n\nArticle content:\n{content[:3000]}"
    result = _call(SUMMARIZATION_MODEL, SUMMARIZE_SYSTEM, user, max_tokens=200)
    return result or _fallback_summary(content)


def _fallback_summary(content: str) -> str:
    """Simple extractive fallback – take first two sentences."""
    sentences = re.split(r"(?<=[.!?])\s+", content.strip())
    return " ".join(sentences[:2])


# ---------------------------------------------------------------------------
# Quote extraction
# ---------------------------------------------------------------------------

QUOTE_SYSTEM = textwrap.dedent("""
    You are a journalism assistant. Extract 1-2 notable quotes from the
    article that would work well in an industry newsletter.
    Rules:
    - Each quote must be from a named person (official, executive, analyst).
    - Each quote should be under 40 words.
    - Include the speaker name and title/affiliation when available.
    - Output as JSON array:
      [{"quote": "...", "speaker": "Name", "title": "Title/Affiliation", "source": "article"}]
    - If no quotable quotes exist, return [].
    Output ONLY the JSON array.
""").strip()


def extract_quotes(title: str, content: str) -> list[dict]:
    """Return a list of quote dicts extracted from the article."""
    user = f"Article title: {title}\n\nContent:\n{content[:3000]}"
    raw = _call(SUMMARIZATION_MODEL, QUOTE_SYSTEM, user, max_tokens=400)
    try:
        quotes = json.loads(raw)
        if isinstance(quotes, list):
            return [q for q in quotes if q.get("quote") and q.get("speaker")]
    except (json.JSONDecodeError, ValueError):
        pass
    # Fallback: regex search for quoted text + "said"
    return _regex_quote_extract(content)


def _regex_quote_extract(text: str) -> list[dict]:
    pattern = r'"([^"]{20,150})"\s*[,—–]\s*([A-Z][a-z]+ [A-Z][a-z]+(?:,\s*[^,\n]+)?)'
    matches = re.findall(pattern, text)
    results = []
    for quote, attribution in matches[:2]:
        parts = attribution.split(",", 1)
        results.append({
            "quote": quote.strip(),
            "speaker": parts[0].strip(),
            "title": parts[1].strip() if len(parts) > 1 else "",
            "source": "article",
        })
    return results


# ---------------------------------------------------------------------------
# Named entity extraction (companies + people)
# ---------------------------------------------------------------------------

NER_SYSTEM = textwrap.dedent("""
    You are a named-entity recognition tool. From the text, extract:
    1. Up to 5 key company/organization names.
    2. Up to 3 key people names with their roles.
    Output as JSON:
    {
      "companies": ["Company A", "Company B"],
      "people": [{"name": "...", "role": "..."}]
    }
    Output ONLY the JSON.
""").strip()


def extract_entities(combined_text: str) -> dict:
    """Extract companies and people from combined article text."""
    user = f"Text (multiple articles combined):\n{combined_text[:4000]}"
    raw = _call(SUMMARIZATION_MODEL, NER_SYSTEM, user, max_tokens=300)
    try:
        data = json.loads(raw)
        return {
            "companies": data.get("companies", [])[:5],
            "people": data.get("people", [])[:3],
        }
    except (json.JSONDecodeError, ValueError):
        return {"companies": [], "people": []}


# ---------------------------------------------------------------------------
# Executive summary bullets
# ---------------------------------------------------------------------------

EXEC_SUMMARY_SYSTEM = textwrap.dedent("""
    You are a senior analyst writing an executive newsletter.
    From the provided article summaries, produce exactly 5 bullet points
    (each under 25 words) highlighting the most critical developments.
    Format as:
    • [Bullet 1]
    • [Bullet 2]
    ...
    Output ONLY the 5 bullets.
""").strip()


def generate_executive_summary(summaries: list[str], topic: str) -> list[str]:
    """Return 5 executive-level bullet points from article summaries."""
    combined = "\n\n".join(f"- {s}" for s in summaries[:8])
    user = f"Newsletter topic: {topic}\n\nArticle summaries:\n{combined}"
    raw = _call(ANALYSIS_MODEL, EXEC_SUMMARY_SYSTEM, user, max_tokens=300)
    bullets = [line.lstrip("•-– ").strip() for line in raw.splitlines() if line.strip()]
    return bullets[:5] if bullets else summaries[:5]


# ---------------------------------------------------------------------------
# Analysis / opinion section
# ---------------------------------------------------------------------------

ANALYSIS_SYSTEM = textwrap.dedent("""
    You are an expert industry analyst writing the "Analysis & Commentary"
    section of a professional newsletter. Based on the provided news summaries,
    write 3 substantial paragraphs (total ~350-450 words) that:
    1. Identify the overarching trend or theme.
    2. Explain the implications for businesses and policy.
    3. Offer a forward-looking perspective.
    Tone: {tone}.
    Label this section clearly but do NOT repeat the label in the body.
    Use concrete examples from the summaries where possible.
    Output ONLY the analysis text (plain paragraphs, no markdown headers).
""").strip()


def generate_analysis(summaries: list[str], topic: str, audience: str, tone: str) -> str:
    """Generate a 3-paragraph analysis section."""
    combined = "\n\n".join(f"{i+1}. {s}" for i, s in enumerate(summaries[:8]))
    system = ANALYSIS_SYSTEM.format(tone=tone)
    user = f"Topic: {topic}\nTarget audience: {audience}\n\nNews summaries:\n{combined}"
    return _call(ANALYSIS_MODEL, system, user, max_tokens=600)


# ---------------------------------------------------------------------------
# Company spotlight
# ---------------------------------------------------------------------------

SPOTLIGHT_SYSTEM = textwrap.dedent("""
    You are writing a concise "Company Spotlight" paragraph for a newsletter.
    Given the company name, its mentions from recent articles, and the
    newsletter topic, write 3-4 sentences that:
    - State what the company does in this sector.
    - Highlight their most recent notable initiative or product.
    - Include one specific data point or quote if available in the context.
    Write in a crisp, factual, newsletter-appropriate style.
    Output ONLY the paragraph text.
""").strip()


def generate_company_spotlight(company: str, context: str, topic: str) -> str:
    """Generate a spotlight paragraph for a named company."""
    user = f"Company: {company}\nNewsletter topic: {topic}\nContext from articles:\n{context[:1500]}"
    return _call(ANALYSIS_MODEL, SPOTLIGHT_SYSTEM, user, max_tokens=200)


# ---------------------------------------------------------------------------
# Intro / lead story section
# ---------------------------------------------------------------------------

INTRO_SYSTEM = textwrap.dedent("""
    You are a skilled newsletter editor. Write a compelling 2-paragraph
    introduction (80-120 words total) for a newsletter on the given topic.
    The intro should hook the reader, mention 2-3 key themes from the
    summaries, and set up the rest of the newsletter.
    Tone: {tone}.
    Output ONLY the intro paragraphs.
""").strip()


def generate_intro(summaries: list[str], topic: str, tone: str) -> str:
    """Generate newsletter introduction text."""
    combined = "\n".join(f"- {s}" for s in summaries[:5])
    system = INTRO_SYSTEM.format(tone=tone)
    user = f"Topic: {topic}\n\nKey summaries:\n{combined}"
    return _call(ANALYSIS_MODEL, system, user, max_tokens=250)


# ---------------------------------------------------------------------------
# Batch summarization with progress callback
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# Custom / freeform section content generation
# ---------------------------------------------------------------------------

CUSTOM_SECTION_SYSTEM = textwrap.dedent("""
    You are a professional newsletter editor. Rewrite or improve the
    provided newsletter section content according to the user's instructions.
    Preserve the original meaning and key facts. Keep the same general
    structure (paragraphs, bullets, or quotes as appropriate).
    Tone: {tone}.
    Output ONLY the revised content as plain paragraphs (no markdown headers,
    no preamble like "Here is the revised…").
""").strip()


def regenerate_section(
    section_type: str,
    current_content: str,
    topic: str,
    audience: str,
    tone: str,
    summaries: list[str],
    instructions: str = "",
) -> str:
    """
    Re-generate a newsletter section using AI.
    *instructions* is optional free-text from the user (e.g. "make it shorter").
    """
    if section_type == "analysis":
        extra = f"\nUser instruction: {instructions}" if instructions else ""
        return generate_analysis(summaries, topic, audience, tone) + extra

    if section_type in ("intro", "explainer"):
        return generate_intro(summaries, topic, tone)

    if section_type in ("executive_summary", "key_highlights"):
        bullets = generate_executive_summary(summaries, topic)
        return "\n".join(f"• {b}" for b in bullets)

    # Generic rewrite for any other section type
    system = CUSTOM_SECTION_SYSTEM.format(tone=tone)
    base = "\n".join(f"- {s}" for s in summaries[:5])
    user = (
        f"Newsletter topic: {topic}\nAudience: {audience}\n"
        f"Section type: {section_type}\n"
        f"Recent article summaries:\n{base}\n\n"
        f"Current section content (HTML):\n{current_content[:2000]}\n"
        + (f"\nUser instruction: {instructions}" if instructions else "")
    )
    return _call(ANALYSIS_MODEL, system, user, max_tokens=700)


# ---------------------------------------------------------------------------
# Batch summarization with progress callback
# ---------------------------------------------------------------------------

def batch_summarize(articles: list[dict], topic: str, progress_cb=None) -> list[dict]:
    """
    Summarize and extract quotes for all articles.
    progress_cb(i, total) called after each article.
    """
    total = len(articles)
    for i, art in enumerate(articles):
        if not art.get("summary"):
            art["summary"] = summarize_article(art["title"], art["content"], topic)
        if not art.get("quotes"):
            art["quotes"] = extract_quotes(art["title"], art["content"])
        if progress_cb:
            progress_cb(i + 1, total)
    return articles
