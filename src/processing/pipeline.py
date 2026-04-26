"""Orchestrates the full newsletter generation pipeline."""
import time
import traceback
from datetime import datetime

from src.ingestion.fetcher import fetch_articles
from src.ingestion.scraper import enrich_articles
from src.processing.ai_processor import (
    batch_summarize,
    extract_entities,
    generate_executive_summary,
    generate_analysis,
    generate_company_spotlight,
    generate_intro,
)
from src.template_engine.engine import assemble_newsletter
from src.visualization.charts import generate_topic_charts
from config import MAX_ARTICLES_TO_PROCESS, AUDIENCE_CONFIGS


def run_pipeline(job: dict, update_status) -> None:
    """
    Execute the full pipeline for *job*, calling update_status(msg, pct)
    at key stages. Mutates job["sections"] and job["charts"] in-place.
    """
    topic = job["topic"]
    audience_key = job.get("audience", "executive")
    region = job.get("region", "India")
    audience_cfg = AUDIENCE_CONFIGS.get(audience_key, AUDIENCE_CONFIGS["executive"])
    tone = audience_cfg["tone"]

    try:
        # ----- Stage 1: Fetch articles ----------------------------------------
        update_status("Searching for relevant articles…", 5)
        articles = fetch_articles(topic, region)
        if not articles:
            raise RuntimeError("No articles found for this topic. Try a broader search term.")
        update_status(f"Found {len(articles)} articles. Fetching full content…", 15)

        # ----- Stage 2: Scrape full content ------------------------------------
        articles = articles[:MAX_ARTICLES_TO_PROCESS + 5]
        articles = enrich_articles(articles)
        articles = articles[:MAX_ARTICLES_TO_PROCESS]

        if not articles:
            raise RuntimeError("Could not retrieve article content. Check network access.")
        update_status(f"Fetched content for {len(articles)} articles. Summarizing…", 25)

        # ----- Stage 3: AI summarization + quote extraction -------------------
        def _prog(i, total):
            pct = 25 + int((i / total) * 25)
            update_status(f"Summarizing article {i}/{total}…", pct)

        articles = batch_summarize(articles, topic, progress_cb=_prog)
        job["articles"] = articles
        update_status("Summaries complete. Extracting key entities…", 52)

        # ----- Stage 4: Entity extraction -------------------------------------
        combined_text = " ".join(a.get("content", "") for a in articles)
        entities = extract_entities(combined_text)
        job["entities"] = entities
        update_status("Generating analysis section…", 58)

        # ----- Stage 5: Generate newsletter sections --------------------------
        summaries = [a["summary"] for a in articles if a.get("summary")]
        analysis_text = generate_analysis(summaries, topic, audience_key, tone)
        update_status("Writing introduction…", 65)

        intro_text = generate_intro(summaries, topic, tone)
        update_status("Generating executive summary…", 70)

        exec_bullets = generate_executive_summary(summaries, topic)
        update_status("Creating company spotlights…", 74)

        # ----- Stage 6: Company spotlights ------------------------------------
        company_spotlights = []
        companies = entities.get("companies", [])[:3]
        for idx, company in enumerate(companies):
            # Find articles mentioning this company
            co_articles = [
                a for a in articles
                if company.lower() in (a.get("content", "") + a.get("title", "")).lower()
            ]
            context = " ".join(a.get("content", "")[:500] for a in co_articles[:3])
            if not context:
                context = combined_text[:800]

            spotlight_text = generate_company_spotlight(company, context, topic)
            co_quotes = []
            for a in co_articles[:2]:
                co_quotes.extend(a.get("quotes", []))
            company_spotlights.append({
                "company": company,
                "text": spotlight_text,
                "quotes": co_quotes[:1],
                "sources": [a["url"] for a in co_articles[:2]],
            })
            update_status(f"Spotlight: {company}…", 74 + idx * 3)

        job["company_spotlights"] = company_spotlights
        update_status("Generating charts…", 83)

        # ----- Stage 7: Charts ------------------------------------------------
        charts = generate_topic_charts(topic, articles)
        job["charts"] = charts
        update_status("Assembling newsletter…", 90)

        # ----- Stage 8: Assemble newsletter sections --------------------------
        sections = assemble_newsletter(
            topic=topic,
            audience_key=audience_key,
            articles=articles,
            summaries=summaries,
            exec_bullets=exec_bullets,
            intro_text=intro_text,
            analysis_text=analysis_text,
            company_spotlights=company_spotlights,
            charts=charts,
            region=region,
            nl_title=job.get("nl_title", ""),
            author_name=job.get("author_name", ""),
            brand_color=job.get("brand_color", "#2563EB"),
        )
        job["sections"] = sections
        job["generated_at"] = datetime.utcnow().isoformat()
        update_status("Newsletter ready!", 100)

    except Exception as exc:
        tb = traceback.format_exc()
        job["error"] = str(exc)
        job["traceback"] = tb
        update_status(f"Error: {exc}", -1)
        raise
