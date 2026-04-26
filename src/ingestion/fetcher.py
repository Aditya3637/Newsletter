"""Fetch articles from RSS feeds and Google News."""
import re
import time
import hashlib
import urllib.parse
from datetime import datetime, timezone
from typing import Optional
from xml.etree import ElementTree

import requests

from config import (
    RSS_SOURCES_BY_TOPIC,
    GOOGLE_NEWS_RSS_TEMPLATE,
    FALLBACK_SOURCES,
    FETCH_HEADERS,
    REQUEST_TIMEOUT,
    MAX_ARTICLES_TO_FETCH,
)


def _make_article(title: str, url: str, description: str, source: str, published: str) -> dict:
    return {
        "id": hashlib.md5(url.encode()).hexdigest()[:12],
        "title": title.strip(),
        "url": url.strip(),
        "description": _clean_html(description),
        "source": source,
        "published": published,
        "content": "",
        "summary": "",
        "quotes": [],
        "entities": [],
        "relevance_score": 0.0,
    }


def _clean_html(text: str) -> str:
    """Strip HTML tags from text."""
    if not text:
        return ""
    clean = re.sub(r"<[^>]+>", " ", text)
    clean = re.sub(r"\s+", " ", clean)
    return clean.strip()


def _parse_rss_xml(xml_text: str, source_name: str) -> list[dict]:
    """Parse RSS/Atom XML and return list of article dicts."""
    articles = []
    try:
        root = ElementTree.fromstring(xml_text)
    except ElementTree.ParseError:
        return articles

    ns = {"atom": "http://www.w3.org/2005/Atom"}

    # Handle both RSS 2.0 and Atom
    items = root.findall(".//item") or root.findall(".//atom:entry", ns)

    for item in items:
        def _text(tag: str) -> str:
            el = item.find(tag) or item.find(f"atom:{tag}", ns)
            return (el.text or "") if el is not None else ""

        title = _text("title")
        link_el = item.find("link") or item.find("atom:link", ns)
        if link_el is not None:
            url = link_el.text or link_el.get("href", "")
        else:
            url = ""

        description = _text("description") or _text("summary") or _text("content")
        pub_date = _text("pubDate") or _text("published") or _text("updated") or ""

        if title and url:
            articles.append(_make_article(title, url, description, source_name, pub_date))

    return articles


def _fetch_rss(url: str) -> list[dict]:
    """Fetch and parse a single RSS feed URL."""
    source_name = urllib.parse.urlparse(url).netloc.replace("www.", "")
    try:
        resp = requests.get(url, headers=FETCH_HEADERS, timeout=REQUEST_TIMEOUT)
        resp.raise_for_status()
        return _parse_rss_xml(resp.text, source_name)
    except Exception:
        return []


def _deduplicate(articles: list[dict]) -> list[dict]:
    """Remove duplicate articles by ID and similar titles."""
    seen_ids: set[str] = set()
    seen_titles: set[str] = set()
    unique = []
    for art in articles:
        title_key = re.sub(r"\W+", "", art["title"].lower())[:60]
        if art["id"] not in seen_ids and title_key not in seen_titles:
            seen_ids.add(art["id"])
            seen_titles.add(title_key)
            unique.append(art)
    return unique


def _filter_by_topic(articles: list[dict], topic: str) -> list[dict]:
    """Score articles by topic relevance and filter out irrelevant ones."""
    keywords = re.findall(r"\w+", topic.lower())
    stop_words = {"in", "of", "the", "and", "for", "a", "an", "to", "india", "indian"}
    keywords = [k for k in keywords if k not in stop_words and len(k) > 2]

    scored = []
    for art in articles:
        text = (art["title"] + " " + art["description"]).lower()
        score = sum(1 for kw in keywords if kw in text)
        if score > 0 or not keywords:
            art = dict(art)
            art["relevance_score"] = score / max(len(keywords), 1)
            scored.append(art)

    scored.sort(key=lambda x: x["relevance_score"], reverse=True)
    return scored


def fetch_articles(topic: str, region: str = "India", max_articles: int = MAX_ARTICLES_TO_FETCH) -> list[dict]:
    """
    Main entry point: fetch articles for a given topic.
    Uses Google News RSS + topic-specific feeds + fallback feeds.
    """
    all_articles: list[dict] = []

    # Google News RSS (most flexible, topic-aware)
    query = f"{topic} {region}"
    gn_url = GOOGLE_NEWS_RSS_TEMPLATE.format(query=urllib.parse.quote(query))
    gn_articles = _fetch_rss(gn_url)
    all_articles.extend(gn_articles)
    time.sleep(0.3)

    # Topic-specific RSS feeds
    topic_lower = topic.lower()
    for key, urls in RSS_SOURCES_BY_TOPIC.items():
        if key in topic_lower or any(w in key for w in topic_lower.split()):
            for url in urls:
                all_articles.extend(_fetch_rss(url))
                time.sleep(0.2)
            break

    # Fallback if we have too few articles
    if len(all_articles) < 5:
        for url in FALLBACK_SOURCES:
            all_articles.extend(_fetch_rss(url))
            time.sleep(0.2)

    # NewsAPI (optional, if key set)
    from config import NEWSAPI_KEY
    if NEWSAPI_KEY:
        try:
            api_url = (
                f"https://newsapi.org/v2/everything"
                f"?q={urllib.parse.quote(topic)}&language=en"
                f"&sortBy=publishedAt&pageSize=10"
                f"&apiKey={NEWSAPI_KEY}"
            )
            resp = requests.get(api_url, timeout=REQUEST_TIMEOUT)
            if resp.ok:
                data = resp.json()
                for art in data.get("articles", []):
                    all_articles.append(_make_article(
                        title=art.get("title", ""),
                        url=art.get("url", ""),
                        description=art.get("description", "") or art.get("content", ""),
                        source=art.get("source", {}).get("name", "NewsAPI"),
                        published=art.get("publishedAt", ""),
                    ))
        except Exception:
            pass

    deduped = _deduplicate(all_articles)
    filtered = _filter_by_topic(deduped, topic)
    result = filtered[:max_articles]

    # Fall back to demo data when network is unavailable or topic yields nothing
    import os
    demo_forced = os.environ.get("DEMO_MODE", "").lower() in ("1", "true", "yes")
    if not result or demo_forced:
        from src.ingestion.demo_data import get_demo_articles
        return get_demo_articles(topic)

    return result
