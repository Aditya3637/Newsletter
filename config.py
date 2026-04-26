import os

# RSS sources by topic keyword mapping
RSS_SOURCES_BY_TOPIC = {
    "energy": [
        "https://economictimes.indiatimes.com/industry/energy/rss.cms",
        "https://www.business-standard.com/rss/energy-2.rss",
    ],
    "capital markets": [
        "https://economictimes.indiatimes.com/markets/rss.cms",
        "https://www.business-standard.com/rss/markets-106.rss",
    ],
    "technology": [
        "https://economictimes.indiatimes.com/tech/rss.cms",
        "https://www.business-standard.com/rss/technology-99.rss",
    ],
    "finance": [
        "https://economictimes.indiatimes.com/markets/rss.cms",
        "https://economictimes.indiatimes.com/industry/banking/finance/rss.cms",
    ],
    "startup": [
        "https://economictimes.indiatimes.com/tech/startups/rss.cms",
    ],
}

GOOGLE_NEWS_RSS_TEMPLATE = (
    "https://news.google.com/rss/search?q={query}"
    "&hl=en-IN&gl=IN&ceid=IN:en"
)

FALLBACK_SOURCES = [
    "https://economictimes.indiatimes.com/rssfeedstopstories.cms",
    "https://timesofindia.indiatimes.com/rssfeedstopstories.cms",
]

AUDIENCE_CONFIGS = {
    "executive": {
        "name": "Industry Executive",
        "description": "High-level insights, key metrics, minimal jargon",
        "icon": "👔",
        "tone": "concise, strategic, data-driven",
        "sections": [
            "header",
            "executive_summary",
            "top_news",
            "analysis",
            "company_spotlights",
            "data_charts",
            "references",
        ],
    },
    "professional": {
        "name": "Industry Professional",
        "description": "In-depth analysis, detailed summaries, expert commentary",
        "icon": "🔬",
        "tone": "detailed, technical, analytical",
        "sections": [
            "header",
            "intro",
            "news_deep_dive",
            "analysis",
            "company_spotlights",
            "data_charts",
            "references",
        ],
    },
    "general": {
        "name": "General Public",
        "description": "Accessible language, context, human-interest angles",
        "icon": "🌐",
        "tone": "approachable, explanatory, engaging",
        "sections": [
            "header",
            "lead_story",
            "key_highlights",
            "explainer",
            "company_spotlights",
            "data_charts",
            "references",
        ],
    },
}

ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
NEWSAPI_KEY = os.environ.get("NEWSAPI_KEY", "")

# Claude model configuration
SUMMARIZATION_MODEL = "claude-haiku-4-5-20251001"
ANALYSIS_MODEL = "claude-sonnet-4-6"

MAX_ARTICLES_TO_FETCH = 20
MAX_ARTICLES_TO_PROCESS = 10
SCRAPE_TIMEOUT = 10
REQUEST_TIMEOUT = 15

FETCH_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "application/rss+xml, application/xml, text/xml, */*",
}
