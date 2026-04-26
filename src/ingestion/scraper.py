"""Extract full article text from URLs using BeautifulSoup."""
import re

import requests
from bs4 import BeautifulSoup

from config import FETCH_HEADERS, SCRAPE_TIMEOUT

# Tags and classes that typically contain article body content
CONTENT_SELECTORS = [
    "article",
    '[itemprop="articleBody"]',
    ".article-body",
    ".article-content",
    ".story-body",
    ".entry-content",
    ".post-content",
    ".content-body",
    ".articletext",
    ".Normal",
    "main article",
    ".article__body",
    ".article-text",
    ".story-content",
]

NOISE_TAGS = {"script", "style", "nav", "header", "footer", "aside", "figure",
              "figcaption", "iframe", "noscript", "form", "button", "input"}


def _extract_content(soup: BeautifulSoup) -> str:
    """Try multiple strategies to extract the main article text."""
    # Remove noise elements
    for tag in soup.find_all(NOISE_TAGS):
        tag.decompose()

    # Try structured selectors
    for selector in CONTENT_SELECTORS:
        el = soup.select_one(selector)
        if el:
            text = el.get_text(separator=" ", strip=True)
            if len(text) > 200:
                return _clean_text(text)

    # Fallback: find the <div> with the most paragraph text
    best_div = None
    best_len = 0
    for div in soup.find_all(["div", "section"]):
        paras = div.find_all("p")
        text = " ".join(p.get_text(strip=True) for p in paras)
        if len(text) > best_len:
            best_len = len(text)
            best_div = text

    if best_div and best_len > 200:
        return _clean_text(best_div)

    # Last resort: all paragraphs on the page
    all_paras = " ".join(p.get_text(strip=True) for p in soup.find_all("p"))
    return _clean_text(all_paras) if len(all_paras) > 100 else ""


def _clean_text(text: str) -> str:
    """Normalize whitespace and remove residual noise."""
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"(Share this article|Subscribe now|Read more|Click here)[^\.\n]*", "", text, flags=re.IGNORECASE)
    return text.strip()


def scrape_article(url: str) -> str:
    """
    Fetch and return the main body text of an article at *url*.
    Returns empty string on failure.
    """
    try:
        resp = requests.get(
            url,
            headers=FETCH_HEADERS,
            timeout=SCRAPE_TIMEOUT,
            allow_redirects=True,
        )
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "lxml")
        content = _extract_content(soup)
        # Truncate to ~5000 chars to keep AI costs reasonable
        return content[:5000]
    except Exception:
        return ""


def enrich_articles(articles: list[dict], max_workers: int = 5) -> list[dict]:
    """
    Scrape full content for each article in the list.
    Fills in article["content"] in-place. Stops on failure silently.
    """
    import concurrent.futures

    def _scrape_one(art: dict) -> dict:
        if not art.get("content"):
            art["content"] = scrape_article(art["url"])
            # If scraping failed, use the RSS description as content
            if not art["content"] and art.get("description"):
                art["content"] = art["description"]
        return art

    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as ex:
        results = list(ex.map(_scrape_one, articles))

    # Drop articles with no usable content
    return [a for a in results if a.get("content") and len(a["content"]) > 80]
