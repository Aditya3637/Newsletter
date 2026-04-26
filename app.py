"""Flask application — AI-Powered Newsletter Creator."""
import json
import os
import queue
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from flask import (
    Flask,
    Response,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
    url_for,
)

from config import AUDIENCE_CONFIGS

app = Flask(__name__)
app.secret_key = "nl-creator-secret-2026"

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)

# In-memory job store  {job_id: job_dict}
_jobs: dict[str, dict] = {}
_jobs_lock = threading.Lock()

# Per-job SSE queues  {job_id: Queue}
_sse_queues: dict[str, queue.Queue] = {}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_job(job_id: str) -> dict | None:
    with _jobs_lock:
        return _jobs.get(job_id)


def _update_job(job_id: str, **kwargs) -> None:
    with _jobs_lock:
        if job_id in _jobs:
            _jobs[job_id].update(kwargs)


def _push_sse(job_id: str, msg: str, pct: int) -> None:
    q = _sse_queues.get(job_id)
    if q:
        q.put({"message": msg, "progress": pct})


def _run_pipeline_thread(job_id: str) -> None:
    """Worker thread that executes the full pipeline for a job."""
    from src.processing.pipeline import run_pipeline

    job = _get_job(job_id)
    if not job:
        return

    def _status(msg: str, pct: int) -> None:
        status = "error" if pct < 0 else ("done" if pct >= 100 else "processing")
        _update_job(job_id, status=status, status_message=msg, progress=max(pct, 0))
        _push_sse(job_id, msg, max(pct, 0))

    try:
        _update_job(job_id, status="processing")
        run_pipeline(job, _status)
        _update_job(job_id, status="done", progress=100)
        _save_job(job_id)
    except Exception as exc:
        _update_job(job_id, status="error", status_message=str(exc))
        _push_sse(job_id, f"Error: {exc}", 0)
    finally:
        # Signal SSE stream to close after a short delay
        q = _sse_queues.get(job_id)
        if q:
            q.put(None)  # sentinel


# ---------------------------------------------------------------------------
# Persistence helpers
# ---------------------------------------------------------------------------

def _save_job(job_id: str) -> None:
    """Persist a completed job to DATA_DIR/<job_id>.json."""
    job = _get_job(job_id)
    if not job:
        return
    path = DATA_DIR / f"{job_id}.json"
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(job, f, ensure_ascii=False, default=str)
    except Exception:
        pass


def _load_job(job_id: str) -> dict | None:
    """Load a job from disk if not in memory."""
    path = DATA_DIR / f"{job_id}.json"
    if not path.exists():
        return None
    try:
        with open(path, encoding="utf-8") as f:
            job = json.load(f)
        with _jobs_lock:
            _jobs[job_id] = job
        return job
    except Exception:
        return None


def _get_job_or_load(job_id: str) -> dict | None:
    """Return job from memory, falling back to disk."""
    job = _get_job(job_id)
    if job:
        return job
    return _load_job(job_id)


def _list_saved_jobs() -> list[dict]:
    """Return summary dicts for all persisted jobs, newest first."""
    summaries = []
    for p in sorted(DATA_DIR.glob("*.json"), key=lambda x: x.stat().st_mtime, reverse=True):
        try:
            with open(p, encoding="utf-8") as f:
                j = json.load(f)
            summaries.append({
                "id": j["id"],
                "topic": j.get("topic", ""),
                "audience": j.get("audience", ""),
                "region": j.get("region", ""),
                "status": j.get("status", ""),
                "created_at": j.get("created_at", ""),
                "section_count": len(j.get("sections", [])),
                "article_count": len(j.get("articles", [])),
            })
        except Exception:
            pass
    return summaries


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    return render_template("index.html", audiences=AUDIENCE_CONFIGS)


@app.route("/generate", methods=["POST"])
def generate():
    topic = (request.form.get("topic") or "").strip()
    audience = request.form.get("audience", "executive")
    region = (request.form.get("region") or "India").strip()
    time_range = request.form.get("time_range", "7d")
    nl_title = (request.form.get("nl_title") or topic).strip()
    author_name = (request.form.get("author_name") or "").strip()
    brand_color = (request.form.get("brand_color") or "#2563EB").strip()

    if not topic:
        return redirect(url_for("index"))
    if audience not in AUDIENCE_CONFIGS:
        audience = "executive"

    job_id = str(uuid.uuid4())[:8]
    job = {
        "id": job_id,
        "topic": topic,
        "nl_title": nl_title,
        "author_name": author_name,
        "brand_color": brand_color,
        "audience": audience,
        "region": region,
        "time_range": time_range,
        "status": "queued",
        "progress": 0,
        "status_message": "Queued…",
        "articles": [],
        "sections": [],
        "charts": [],
        "entities": {},
        "company_spotlights": [],
        "error": None,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    with _jobs_lock:
        _jobs[job_id] = job
        _sse_queues[job_id] = queue.Queue(maxsize=200)

    t = threading.Thread(target=_run_pipeline_thread, args=(job_id,), daemon=True)
    t.start()

    return redirect(url_for("progress", job_id=job_id))


@app.route("/progress/<job_id>")
def progress(job_id: str):
    job = _get_job_or_load(job_id)
    if not job:
        return redirect(url_for("index"))
    # Already done — skip straight to editor
    if job["status"] == "done":
        return redirect(url_for("editor", job_id=job_id))
    return render_template("progress.html", job=job)


@app.route("/stream/<job_id>")
def stream(job_id: str):
    """Server-Sent Events stream for pipeline progress."""
    q = _sse_queues.get(job_id)
    if not q:
        return Response("data: {}\n\n", mimetype="text/event-stream")

    def _generate():
        while True:
            try:
                item = q.get(timeout=30)
            except queue.Empty:
                yield "data: {\"heartbeat\": true}\n\n"
                continue

            if item is None:
                job = _get_job(job_id)
                final = {
                    "message": job.get("status_message", "Done"),
                    "progress": job.get("progress", 100),
                    "done": True,
                    "status": job.get("status"),
                }
                yield f"data: {json.dumps(final)}\n\n"
                break

            yield f"data: {json.dumps(item)}\n\n"

    return Response(
        _generate(),
        mimetype="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.route("/editor/<job_id>")
def editor(job_id: str):
    job = _get_job_or_load(job_id)
    if not job:
        return redirect(url_for("index"))
    if job["status"] not in ("done", "error"):
        return redirect(url_for("progress", job_id=job_id))
    audience_cfg = AUDIENCE_CONFIGS.get(job["audience"], AUDIENCE_CONFIGS["executive"])
    return render_template("editor.html", job=job, audience_cfg=audience_cfg)


@app.route("/editor/<job_id>/save", methods=["POST"])
def save_section(job_id: str):
    """Save edited section content from the editor."""
    job = _get_job_or_load(job_id)
    if not job:
        return jsonify({"error": "Job not found"}), 404

    data = request.get_json()
    section_id = data.get("section_id")
    content = data.get("content", "")

    sections = job.get("sections", [])
    for section in sections:
        if section["id"] == section_id:
            section["html_content"] = content
            break

    _update_job(job_id, sections=sections)
    _save_job(job_id)
    return jsonify({"ok": True})


@app.route("/editor/<job_id>/reorder", methods=["POST"])
def reorder_sections(job_id: str):
    """Reorder sections given a list of section IDs in new order."""
    job = _get_job_or_load(job_id)
    if not job:
        return jsonify({"error": "Job not found"}), 404

    data = request.get_json()
    new_order = data.get("order", [])  # list of section IDs

    old_sections = {s["id"]: s for s in job.get("sections", [])}
    reordered = [old_sections[sid] for sid in new_order if sid in old_sections]
    # Append any sections not in new_order (shouldn't happen, but safety net)
    present = {s["id"] for s in reordered}
    for s in job.get("sections", []):
        if s["id"] not in present:
            reordered.append(s)

    _update_job(job_id, sections=reordered)
    _save_job(job_id)
    return jsonify({"ok": True})


@app.route("/editor/<job_id>/regenerate", methods=["POST"])
def regenerate_section(job_id: str):
    """Re-generate a single section using AI."""
    job = _get_job_or_load(job_id)
    if not job:
        return jsonify({"error": "Job not found"}), 404

    data = request.get_json()
    section_id = data.get("section_id", "")
    instructions = data.get("instructions", "")

    # Find the section
    section = next((s for s in job.get("sections", []) if s["id"] == section_id), None)
    if not section:
        return jsonify({"error": "Section not found"}), 404

    from src.processing.ai_processor import regenerate_section as regen_ai
    from src.template_engine.engine import (
        _build_executive_summary, _build_analysis,
        _build_intro, _build_top_news, _build_company_spotlights,
    )
    from config import AUDIENCE_CONFIGS

    audience_key = job.get("audience", "executive")
    tone = AUDIENCE_CONFIGS.get(audience_key, AUDIENCE_CONFIGS["executive"])["tone"]
    summaries = [a.get("summary", "") for a in job.get("articles", []) if a.get("summary")]
    topic = job.get("topic", "")

    try:
        raw = regen_ai(
            section_type=section_id,
            current_content=section.get("html_content", ""),
            topic=topic,
            audience=audience_key,
            tone=tone,
            summaries=summaries,
            instructions=instructions,
        )
        # Wrap plain text in paragraphs if it came back as plain text
        if raw and not raw.strip().startswith("<"):
            import re
            paragraphs = [p.strip() for p in re.split(r"\n{2,}", raw.strip()) if p.strip()]
            html = "".join(f"<p>{p}</p>" for p in paragraphs)
        else:
            html = raw

        # Update the section
        sections = job.get("sections", [])
        for s in sections:
            if s["id"] == section_id:
                s["html_content"] = html
                break
        _update_job(job_id, sections=sections)
        _save_job(job_id)
        return jsonify({"ok": True, "html": html})

    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/editor/<job_id>/status")
def job_status(job_id: str):
    job = _get_job_or_load(job_id)
    if not job:
        return jsonify({"error": "Not found"}), 404
    return jsonify({
        "status": job["status"],
        "progress": job["progress"],
        "message": job.get("status_message", ""),
    })


@app.route("/preview/<job_id>")
def preview(job_id: str):
    """Full read-only newsletter preview page."""
    job = _get_job_or_load(job_id)
    if not job or job["status"] != "done":
        return redirect(url_for("index"))
    audience_cfg = AUDIENCE_CONFIGS.get(job["audience"], AUDIENCE_CONFIGS["executive"])
    return render_template("preview.html", job=job, audience_cfg=audience_cfg)


@app.route("/history")
def history():
    """Browse all previously generated newsletters."""
    jobs = _list_saved_jobs()
    # Also include in-memory jobs not yet saved
    with _jobs_lock:
        mem_ids = {j["id"] for j in jobs}
        for j in sorted(_jobs.values(), key=lambda x: x["created_at"], reverse=True):
            if j["id"] not in mem_ids:
                jobs.insert(0, {
                    "id": j["id"],
                    "topic": j.get("topic", ""),
                    "audience": j.get("audience", ""),
                    "region": j.get("region", ""),
                    "status": j.get("status", ""),
                    "created_at": j.get("created_at", ""),
                    "section_count": len(j.get("sections", [])),
                    "article_count": len(j.get("articles", [])),
                })
    return render_template("history.html", jobs=jobs)


@app.route("/export/<job_id>/<fmt>")
def export_newsletter(job_id: str, fmt: str):
    job = _get_job_or_load(job_id)
    if not job or job["status"] != "done":
        return "Newsletter not ready or not found.", 404

    slug = job["topic"].lower().replace(" ", "-")[:30]
    date_str = datetime.now(timezone.utc).strftime("%Y%m%d")

    if fmt == "html":
        from src.export.html_exporter import export_html
        content = export_html(job)
        filename = f"newsletter-{slug}-{date_str}.html"
        return Response(
            content,
            mimetype="text/html",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    elif fmt == "pdf":
        from src.export.pdf_exporter import export_pdf
        data = export_pdf(job)
        filename = f"newsletter-{slug}-{date_str}.pdf"
        return Response(
            data,
            mimetype="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    elif fmt == "markdown":
        from src.export.markdown_exporter import export_markdown
        content = export_markdown(job)
        filename = f"newsletter-{slug}-{date_str}.md"
        return Response(
            content,
            mimetype="text/markdown",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    return "Unsupported format.", 400


@app.route("/api/jobs")
def api_jobs():
    jobs = _list_saved_jobs()
    with _jobs_lock:
        present = {j["id"] for j in jobs}
        for j in sorted(_jobs.values(), key=lambda x: x["created_at"], reverse=True):
            if j["id"] not in present:
                jobs.append({
                    "id": j["id"], "topic": j["topic"],
                    "status": j["status"], "progress": j["progress"],
                    "created_at": j["created_at"],
                })
    return jsonify(jobs[:30])


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000, threaded=True)
