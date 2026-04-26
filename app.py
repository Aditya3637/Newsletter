"""Flask application — AI-Powered Newsletter Creator."""
import json
import queue
import threading
import time
import uuid
from datetime import datetime, timezone

from flask import (
    Flask,
    Response,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
    session,
    url_for,
)

from config import AUDIENCE_CONFIGS

app = Flask(__name__)
app.secret_key = "nl-creator-secret-2026"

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
    except Exception as exc:
        _update_job(job_id, status="error", status_message=str(exc))
        _push_sse(job_id, f"Error: {exc}", 0)
    finally:
        # Signal SSE stream to close after a short delay
        q = _sse_queues.get(job_id)
        if q:
            q.put(None)  # sentinel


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

    if not topic:
        return redirect(url_for("index"))
    if audience not in AUDIENCE_CONFIGS:
        audience = "executive"

    job_id = str(uuid.uuid4())[:8]
    job = {
        "id": job_id,
        "topic": topic,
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
    job = _get_job(job_id)
    if not job:
        return redirect(url_for("index"))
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
                # Heartbeat to keep connection alive
                yield "data: {\"heartbeat\": true}\n\n"
                continue

            if item is None:
                # Pipeline finished — send final status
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
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@app.route("/editor/<job_id>")
def editor(job_id: str):
    job = _get_job(job_id)
    if not job:
        return redirect(url_for("index"))
    if job["status"] not in ("done", "error"):
        return redirect(url_for("progress", job_id=job_id))
    audience_cfg = AUDIENCE_CONFIGS.get(job["audience"], AUDIENCE_CONFIGS["executive"])
    return render_template("editor.html", job=job, audience_cfg=audience_cfg)


@app.route("/editor/<job_id>/save", methods=["POST"])
def save_section(job_id: str):
    """Save edited section content from the editor."""
    job = _get_job(job_id)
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
    return jsonify({"ok": True})


@app.route("/editor/<job_id>/status")
def job_status(job_id: str):
    job = _get_job(job_id)
    if not job:
        return jsonify({"error": "Not found"}), 404
    return jsonify({
        "status": job["status"],
        "progress": job["progress"],
        "message": job.get("status_message", ""),
    })


@app.route("/export/<job_id>/<fmt>")
def export_newsletter(job_id: str, fmt: str):
    job = _get_job(job_id)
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
    """Return list of recent jobs (for dev/debugging)."""
    with _jobs_lock:
        jobs_summary = [
            {
                "id": j["id"],
                "topic": j["topic"],
                "status": j["status"],
                "progress": j["progress"],
                "created_at": j["created_at"],
            }
            for j in sorted(_jobs.values(), key=lambda x: x["created_at"], reverse=True)[:20]
        ]
    return jsonify(jobs_summary)


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000, threaded=True)
