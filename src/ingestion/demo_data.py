"""Demo/fallback article data for environments without network access.
Set DEMO_MODE=1 to force demo data, or it activates automatically when
the live fetch returns 0 articles.
"""

DEMO_ARTICLES = {
    "default": [
        {
            "id": "demo001",
            "title": "India's Renewable Energy Capacity Surpasses 200 GW Milestone",
            "url": "https://example.com/energy-milestone",
            "source": "Economic Times",
            "published": "2026-04-20T09:00:00Z",
            "content": (
                "India's total installed renewable energy capacity crossed the 200 GW milestone "
                "this week, marking a significant step toward the government's target of 500 GW "
                "of non-fossil fuel capacity by 2030. Solar power led the surge, accounting for "
                "nearly 110 GW of the total, while wind energy contributed 55 GW. The Ministry "
                "of New and Renewable Energy (MNRE) confirmed the figures at a press conference "
                "in New Delhi. 'This is a testament to India's resolve in the global clean energy "
                "transition,' said Pralhad Joshi, Union Minister for New and Renewable Energy. "
                "Analysts expect the pace of additions to accelerate further in FY 2027 as "
                "several large utility-scale projects reach commissioning."
            ),
            "summary": (
                "India's renewable energy capacity crossed 200 GW, with solar at 110 GW and "
                "wind at 55 GW — a landmark on the path to the 500 GW 2030 target."
            ),
            "quotes": [
                {
                    "quote": "This is a testament to India's resolve in the global clean energy transition.",
                    "speaker": "Pralhad Joshi",
                    "title": "Union Minister for New and Renewable Energy",
                    "source": "example.com",
                }
            ],
            "entities": [],
            "relevance_score": 1.0,
        },
        {
            "id": "demo002",
            "title": "Adani Green Energy Secures ₹12,000 Cr Financing for 2 GW Solar Project",
            "url": "https://example.com/adani-solar-financing",
            "source": "Business Standard",
            "published": "2026-04-19T10:30:00Z",
            "content": (
                "Adani Green Energy Limited (AGEL) has secured project financing of ₹12,000 crore "
                "for its upcoming 2 GW solar park in Rajasthan. The financing comprises a mix of "
                "domestic bank loans and green bonds issued to institutional investors. AGEL CEO "
                "Vneet Jaain stated: 'This financing underscores the confidence global and "
                "domestic capital markets have in India's renewable energy story.' The project is "
                "expected to be commissioned by Q3 2027 and will power approximately 1.5 million "
                "homes. This brings AGEL's total pipeline to over 20 GW, reinforcing its position "
                "as India's largest renewable energy developer by capacity."
            ),
            "summary": (
                "Adani Green Energy secured ₹12,000 crore to finance a 2 GW Rajasthan solar park, "
                "bringing its total pipeline to 20 GW as global investors back India's clean energy push."
            ),
            "quotes": [
                {
                    "quote": "This financing underscores the confidence global and domestic capital markets have in India's renewable energy story.",
                    "speaker": "Vneet Jaain",
                    "title": "CEO, Adani Green Energy",
                    "source": "example.com",
                }
            ],
            "entities": [],
            "relevance_score": 0.9,
        },
        {
            "id": "demo003",
            "title": "NTPC Launches 1,500 MW Offshore Wind Tender for Gujarat Coast",
            "url": "https://example.com/ntpc-offshore-wind",
            "source": "Mint",
            "published": "2026-04-18T08:15:00Z",
            "content": (
                "State-run NTPC Ltd has floated a tender for India's largest offshore wind project, "
                "targeting 1,500 MW of capacity along the Gujarat coastline. The tender, issued "
                "through NTPC Renewable Energy Ltd (NREL), is expected to attract global offshore "
                "wind developers including Orsted, Vestas, and domestic players. The project would "
                "be the first commercial-scale offshore wind installation in India. NTPC Chairman "
                "Gurdeep Singh said: 'Offshore wind is the next frontier for India's energy "
                "transition, and NTPC is committed to leading this development.' The government "
                "has set a target of 30 GW of offshore wind capacity by 2030."
            ),
            "summary": (
                "NTPC launched India's largest offshore wind tender for 1,500 MW off the Gujarat "
                "coast, targeting a 30 GW offshore wind goal by 2030."
            ),
            "quotes": [
                {
                    "quote": "Offshore wind is the next frontier for India's energy transition, and NTPC is committed to leading this development.",
                    "speaker": "Gurdeep Singh",
                    "title": "Chairman, NTPC",
                    "source": "example.com",
                }
            ],
            "entities": [],
            "relevance_score": 0.88,
        },
        {
            "id": "demo004",
            "title": "India Introduces Production-Linked Incentive Scheme for Green Hydrogen",
            "url": "https://example.com/green-hydrogen-pli",
            "source": "Financial Express",
            "published": "2026-04-17T11:00:00Z",
            "content": (
                "The Indian government unveiled a Production-Linked Incentive (PLI) scheme worth "
                "₹19,744 crore aimed at boosting domestic green hydrogen production. The scheme "
                "targets production of 5 million tonnes of green hydrogen annually by 2030. "
                "Under the scheme, manufacturers will receive incentives tied to the volume of "
                "green hydrogen produced using renewable electricity. The National Green Hydrogen "
                "Mission, launched in 2023, is now backed by this expanded financial commitment. "
                "Deepak Bagla, CEO of Invest India, called it 'a turning point for India's "
                "decarbonization ambitions and its aspirations to become a global green hydrogen hub.'"
            ),
            "summary": (
                "India's new ₹19,744 crore PLI scheme targets 5 million tonnes of annual green "
                "hydrogen production by 2030, strengthening the National Green Hydrogen Mission."
            ),
            "quotes": [
                {
                    "quote": "A turning point for India's decarbonization ambitions and its aspirations to become a global green hydrogen hub.",
                    "speaker": "Deepak Bagla",
                    "title": "CEO, Invest India",
                    "source": "example.com",
                }
            ],
            "entities": [],
            "relevance_score": 0.85,
        },
        {
            "id": "demo005",
            "title": "Tata Power Expands EV Charging Network to 1,000 Cities Ahead of Schedule",
            "url": "https://example.com/tata-ev-charging",
            "source": "The Hindu Business Line",
            "published": "2026-04-16T09:45:00Z",
            "content": (
                "Tata Power has expanded its EV charging network to cover 1,000 cities across "
                "India — 18 months ahead of its original schedule. The network now has over "
                "100,000 charging points, making it the largest EV charging infrastructure in "
                "South Asia. The company plans to double this capacity by 2028 by integrating "
                "solar-powered charging hubs in Tier-2 and Tier-3 cities. Praveer Sinha, MD & CEO "
                "of Tata Power, said: 'EV charging infrastructure is as critical as the vehicles "
                "themselves. We are ensuring India leapfrogs into a clean mobility future.' "
                "The expansion aligns with the government's FAME III scheme incentives."
            ),
            "summary": (
                "Tata Power's EV charging network now covers 1,000 cities with 100,000 charging "
                "points — 18 months ahead of schedule — targeting doubling capacity by 2028."
            ),
            "quotes": [
                {
                    "quote": "EV charging infrastructure is as critical as the vehicles themselves. We are ensuring India leapfrogs into a clean mobility future.",
                    "speaker": "Praveer Sinha",
                    "title": "MD & CEO, Tata Power",
                    "source": "example.com",
                }
            ],
            "entities": [],
            "relevance_score": 0.82,
        },
    ]
}


def get_demo_articles(topic: str) -> list[dict]:
    """Return demo articles, lightly customized to the topic."""
    import copy
    articles = copy.deepcopy(DEMO_ARTICLES["default"])
    # Adjust titles to match the topic if it's not energy-related
    topic_lower = topic.lower()
    energy_keywords = {"energy", "solar", "wind", "renewable", "power", "electricity"}
    if not any(kw in topic_lower for kw in energy_keywords):
        for art in articles:
            art["title"] = art["title"].replace("Energy", topic.title()).replace("Solar", topic.title())
    return articles
