"""Newsletter template definitions per audience type."""

# Each template defines an ordered list of section specs.
# "type" maps to an assembly function in engine.py.

TEMPLATES = {
    "executive": [
        {
            "id": "header",
            "type": "header",
            "title": "Newsletter Header",
            "page": 1,
            "editable": False,
        },
        {
            "id": "executive_summary",
            "type": "executive_summary",
            "title": "Executive Summary",
            "page": 1,
            "editable": True,
            "description": "5 bullet-point highlights for time-pressed executives.",
        },
        {
            "id": "top_news",
            "type": "top_news",
            "title": "Top Developments",
            "page": 2,
            "editable": True,
            "description": "3 major news items with summaries and attributed quotes.",
        },
        {
            "id": "analysis",
            "type": "analysis",
            "title": "Analyst's Corner",
            "page": 3,
            "editable": True,
            "description": "In-depth analysis of key trends and implications.",
        },
        {
            "id": "company_spotlights",
            "type": "company_spotlights",
            "title": "Industry Spotlights",
            "page": 4,
            "editable": True,
            "description": "Key companies and their latest innovations.",
        },
        {
            "id": "data_charts",
            "type": "data_charts",
            "title": "Data & Trends",
            "page": 5,
            "editable": False,
            "description": "Charts and key statistics.",
        },
        {
            "id": "references",
            "type": "references",
            "title": "Sources & References",
            "page": 5,
            "editable": False,
        },
    ],

    "professional": [
        {
            "id": "header",
            "type": "header",
            "title": "Newsletter Header",
            "page": 1,
            "editable": False,
        },
        {
            "id": "intro",
            "type": "intro",
            "title": "Editor's Note",
            "page": 1,
            "editable": True,
            "description": "Brief editorial introduction to this issue's themes.",
        },
        {
            "id": "news_deep_dive",
            "type": "news_deep_dive",
            "title": "In-Depth Coverage",
            "page": 2,
            "editable": True,
            "description": "Detailed summaries of 4-5 key stories with analysis.",
        },
        {
            "id": "analysis",
            "type": "analysis",
            "title": "Industry Analysis",
            "page": 3,
            "editable": True,
            "description": "Expert commentary on sector trends and outlook.",
        },
        {
            "id": "company_spotlights",
            "type": "company_spotlights",
            "title": "Company Watch",
            "page": 4,
            "editable": True,
            "description": "Profiling key organizations and their recent moves.",
        },
        {
            "id": "data_charts",
            "type": "data_charts",
            "title": "Data Visualization",
            "page": 5,
            "editable": False,
        },
        {
            "id": "references",
            "type": "references",
            "title": "References",
            "page": 5,
            "editable": False,
        },
    ],

    "general": [
        {
            "id": "header",
            "type": "header",
            "title": "Newsletter Header",
            "page": 1,
            "editable": False,
        },
        {
            "id": "lead_story",
            "type": "lead_story",
            "title": "This Week's Headline",
            "page": 1,
            "editable": True,
            "description": "The most important story, explained for everyone.",
        },
        {
            "id": "key_highlights",
            "type": "key_highlights",
            "title": "What You Need to Know",
            "page": 2,
            "editable": True,
            "description": "5 easy-to-understand takeaways from the week.",
        },
        {
            "id": "explainer",
            "type": "explainer",
            "title": "Background & Context",
            "page": 3,
            "editable": True,
            "description": "Why this topic matters — explained simply.",
        },
        {
            "id": "company_spotlights",
            "type": "company_spotlights",
            "title": "Who's Making News",
            "page": 4,
            "editable": True,
            "description": "Key organizations and what they're doing.",
        },
        {
            "id": "data_charts",
            "type": "data_charts",
            "title": "By the Numbers",
            "page": 5,
            "editable": False,
        },
        {
            "id": "references",
            "type": "references",
            "title": "Further Reading",
            "page": 5,
            "editable": False,
        },
    ],
}


def get_template(audience: str) -> list[dict]:
    return TEMPLATES.get(audience, TEMPLATES["executive"])
