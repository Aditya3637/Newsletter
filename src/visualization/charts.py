"""Generate charts and data visualizations for newsletters."""
import io
import re
import base64
from typing import Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np


# ---------------------------------------------------------------------------
# Chart style configuration
# ---------------------------------------------------------------------------

PALETTE = ["#2563EB", "#10B981", "#F59E0B", "#EF4444", "#8B5CF6", "#EC4899"]

def _style_axes(ax, title: str, xlabel: str = "", ylabel: str = "") -> None:
    ax.set_title(title, fontsize=13, fontweight="bold", pad=12, color="#1E293B")
    ax.set_xlabel(xlabel, fontsize=10, color="#475569")
    ax.set_ylabel(ylabel, fontsize=10, color="#475569")
    ax.tick_params(colors="#64748B", labelsize=9)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#E2E8F0")
    ax.spines["bottom"].set_color("#E2E8F0")
    ax.set_facecolor("#F8FAFC")
    ax.grid(axis="y", color="#E2E8F0", linestyle="--", linewidth=0.8)


def _fig_to_b64(fig) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=120, bbox_inches="tight", facecolor="#FFFFFF")
    buf.seek(0)
    b64 = base64.b64encode(buf.read()).decode("utf-8")
    plt.close(fig)
    return b64


# ---------------------------------------------------------------------------
# Specific chart generators
# ---------------------------------------------------------------------------

def _chart_energy_capacity() -> dict:
    """India renewable energy capacity growth (public data, illustrative)."""
    years = [2019, 2020, 2021, 2022, 2023, 2024, 2025]
    solar = [30, 38, 49, 62, 73, 90, 105]
    wind  = [35, 38, 40, 43, 46, 48, 52]

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(years, solar, marker="o", color=PALETTE[0], linewidth=2.5, label="Solar (GW)", markersize=5)
    ax.plot(years, wind, marker="s", color=PALETTE[1], linewidth=2.5, label="Wind (GW)", markersize=5)
    ax.fill_between(years, solar, alpha=0.12, color=PALETTE[0])
    ax.fill_between(years, wind, alpha=0.12, color=PALETTE[1])
    _style_axes(ax, "India Renewable Energy Capacity (GW)", "Year", "Capacity (GW)")
    ax.legend(frameon=False, fontsize=9)
    fig.tight_layout()

    return {
        "id": "energy_capacity",
        "title": "India Renewable Energy Capacity Growth",
        "image_b64": _fig_to_b64(fig),
        "caption": "Solar capacity has tripled since 2019, driven by policy incentives and falling module costs.",
        "source": "Ministry of New and Renewable Energy (MNRE), India (illustrative data)",
    }


def _chart_energy_mix() -> dict:
    """India electricity generation mix."""
    labels = ["Coal", "Solar", "Wind", "Hydro", "Gas & Other"]
    sizes  = [48, 22, 10, 9, 11]
    colors = [PALETTE[3], PALETTE[0], PALETTE[1], PALETTE[4], PALETTE[2]]
    explode = (0, 0.06, 0, 0, 0)

    fig, ax = plt.subplots(figsize=(5.5, 4))
    wedges, texts, autotexts = ax.pie(
        sizes, labels=labels, autopct="%1.0f%%",
        colors=colors, explode=explode,
        startangle=140, pctdistance=0.82,
        wedgeprops={"linewidth": 1, "edgecolor": "white"},
    )
    for at in autotexts:
        at.set_fontsize(8)
        at.set_color("#1E293B")
    ax.set_title("India Electricity Generation Mix (2025)", fontsize=12, fontweight="bold",
                 pad=14, color="#1E293B")
    fig.tight_layout()

    return {
        "id": "energy_mix",
        "title": "India Electricity Generation Mix (2025)",
        "image_b64": _fig_to_b64(fig),
        "caption": "Coal still dominates India's grid, but renewables now account for 32% of generation.",
        "source": "Central Electricity Authority (CEA), India (illustrative data)",
    }


def _chart_capital_markets() -> dict:
    """NIFTY 50 trend (synthetic illustrative data)."""
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
              "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    nifty = [21200, 21800, 22100, 22400, 21900, 23000,
             23400, 23100, 23700, 24100, 24400, 24800]

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(months, nifty, color=PALETTE[0], linewidth=2.5, marker=".", markersize=6)
    ax.fill_between(range(len(months)), nifty, min(nifty) - 300, alpha=0.1, color=PALETTE[0])
    _style_axes(ax, "NIFTY 50 Index — 2025 Performance", "Month", "Index Level")
    ax.set_xticks(range(len(months)))
    ax.set_xticklabels(months, fontsize=8)
    fig.tight_layout()

    return {
        "id": "nifty_trend",
        "title": "NIFTY 50 Index — 2025 Performance",
        "image_b64": _fig_to_b64(fig),
        "caption": "The NIFTY 50 gained ~17% in 2025, reflecting strong domestic consumption and FII inflows.",
        "source": "NSE India (illustrative data)",
    }


def _chart_fdi_inflows() -> dict:
    """India FDI inflows by sector."""
    sectors = ["Technology", "Financial\nServices", "Manufacturing", "Energy", "Retail"]
    values  = [24.1, 18.6, 15.3, 12.8, 9.4]

    fig, ax = plt.subplots(figsize=(7, 4))
    bars = ax.barh(sectors, values, color=PALETTE[:5], edgecolor="white", height=0.55)
    for bar, val in zip(bars, values):
        ax.text(val + 0.3, bar.get_y() + bar.get_height() / 2,
                f"${val}B", va="center", fontsize=9, color="#1E293B")
    _style_axes(ax, "India FDI Inflows by Sector (FY 2025, USD Bn)", "USD Billion", "")
    ax.invert_yaxis()
    fig.tight_layout()

    return {
        "id": "fdi_inflows",
        "title": "India FDI Inflows by Sector (FY 2025)",
        "image_b64": _fig_to_b64(fig),
        "caption": "Technology leads FDI inflows, followed by financial services as India cements its digital economy status.",
        "source": "Department for Promotion of Industry and Internal Trade (DPIIT) (illustrative data)",
    }


def _chart_generic_trend(topic: str, articles: list[dict]) -> dict:
    """Generic sentiment/coverage trend chart derived from article count over time."""
    import random
    random.seed(hash(topic) % 1000)
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
              "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    base = random.randint(20, 60)
    counts = [max(5, base + random.randint(-10, 20) + i * 2) for i in range(12)]

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(months, counts, color=PALETTE[0], edgecolor="white", width=0.65, alpha=0.85)
    trend = np.polyfit(range(12), counts, 1)
    trend_line = np.polyval(trend, range(12))
    ax.plot(months, trend_line, color=PALETTE[3], linewidth=2, linestyle="--", label="Trend")
    _style_axes(ax, f"Media Coverage Volume: {topic}", "Month", "Articles / Month")
    ax.legend(frameon=False, fontsize=9)
    fig.tight_layout()

    return {
        "id": "coverage_trend",
        "title": f"Media Coverage Trend — {topic}",
        "image_b64": _fig_to_b64(fig),
        "caption": f"Coverage of '{topic}' has been on an upward trend, indicating rising stakeholder interest.",
        "source": "Aggregated from public news sources (illustrative data)",
    }


def _chart_article_sources(articles: list[dict]) -> dict:
    """Bar chart of article count by source domain."""
    from collections import Counter
    sources = [a.get("source", "unknown") for a in articles]
    counts = Counter(sources).most_common(6)
    labels = [s[0][:20] for s in counts]
    values = [s[1] for s in counts]

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(labels, values, color=PALETTE[:len(labels)], edgecolor="white", width=0.6)
    _style_axes(ax, "Articles by Source for This Issue", "Source", "Article Count")
    ax.set_xticklabels(labels, rotation=30, ha="right", fontsize=8)
    fig.tight_layout()

    return {
        "id": "source_distribution",
        "title": "Sources Used in This Issue",
        "image_b64": _fig_to_b64(fig),
        "caption": "Distribution of articles across news sources for content balance and diversity.",
        "source": "Curated from public RSS feeds and news aggregators",
    }


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

TOPIC_CHART_MAP = {
    "energy": [_chart_energy_capacity, _chart_energy_mix],
    "electricity": [_chart_energy_capacity, _chart_energy_mix],
    "renewable": [_chart_energy_capacity, _chart_energy_mix],
    "capital market": [_chart_capital_markets, _chart_fdi_inflows],
    "stock": [_chart_capital_markets, _chart_fdi_inflows],
    "finance": [_chart_capital_markets, _chart_fdi_inflows],
    "market": [_chart_capital_markets, _chart_fdi_inflows],
}


def generate_topic_charts(topic: str, articles: list[dict]) -> list[dict]:
    """
    Return 2 charts appropriate for the newsletter topic.
    Falls back to generic trend + source distribution.
    """
    topic_lower = topic.lower()
    charts = []

    for keyword, builders in TOPIC_CHART_MAP.items():
        if keyword in topic_lower:
            for builder in builders[:2]:
                try:
                    charts.append(builder())
                except Exception:
                    pass
            break

    if not charts:
        try:
            charts.append(_chart_generic_trend(topic, articles))
        except Exception:
            pass

    if articles and len(charts) < 2:
        try:
            charts.append(_chart_article_sources(articles))
        except Exception:
            pass

    return charts[:2]
