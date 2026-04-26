/* main.js — Homepage form + progress page SSE handler */

// ---------------------------------------------------------------------------
// Homepage — audience card selection + form submit
// ---------------------------------------------------------------------------
document.addEventListener("DOMContentLoaded", () => {
  // Brand color picker hex label sync
  const colorInput = document.getElementById("brand_color");
  const colorHex   = document.getElementById("colorHex");
  if (colorInput && colorHex) {
    colorInput.addEventListener("input", () => { colorHex.textContent = colorInput.value; });
  }

  // Audience card radio selection
  document.querySelectorAll(".audience-card").forEach((card) => {
    card.addEventListener("click", () => {
      document.querySelectorAll(".audience-card").forEach((c) => c.classList.remove("selected"));
      card.classList.add("selected");
    });
    const radio = card.querySelector("input[type='radio']");
    if (radio) {
      radio.addEventListener("change", () => {
        document.querySelectorAll(".audience-card").forEach((c) => c.classList.remove("selected"));
        card.classList.add("selected");
      });
    }
  });

  // Disable generate button on submit to prevent double-clicks
  const form = document.getElementById("generateForm");
  const btn  = document.getElementById("generateBtn");
  if (form && btn) {
    form.addEventListener("submit", (e) => {
      const topic = document.getElementById("topic").value.trim();
      if (!topic) { e.preventDefault(); return; }
      btn.disabled = true;
      btn.innerHTML = '<span class="btn-icon">⏳</span> Starting generation…';
    });
  }

  // Progress page — start SSE if JOB_ID is defined
  if (typeof JOB_ID !== "undefined") {
    initProgressSSE();
  }
});

// ---------------------------------------------------------------------------
// Progress page — Server-Sent Events
// ---------------------------------------------------------------------------

const STAGE_KEYWORDS = {
  "stage-fetch":     ["searching", "found", "article"],
  "stage-scrape":    ["fetch", "scraping", "content"],
  "stage-summarize": ["summariz"],
  "stage-analyze":   ["analys", "introduction", "executive"],
  "stage-spotlights":["spotlight", "compan"],
  "stage-charts":    ["chart"],
  "stage-assemble":  ["assembl", "newsletter ready"],
};

function initProgressSSE() {
  const bar    = document.getElementById("progressBar");
  const pctEl  = document.getElementById("progressPct");
  const statusEl  = document.getElementById("progressStatus");
  const logInner  = document.getElementById("stepLogInner");
  const ctaEl     = document.getElementById("progressCta");
  const errorEl   = document.getElementById("progressError");
  const iconEl    = document.getElementById("progressIcon");
  const logBox    = document.querySelector(".step-log");

  function appendLog(msg) {
    // Remove 'latest' from previous entry
    logInner.querySelectorAll(".step-entry.latest").forEach((el) => el.classList.remove("latest"));
    const p = document.createElement("p");
    p.className = "step-entry latest";
    const ts = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
    p.textContent = `[${ts}] ${msg}`;
    logInner.appendChild(p);
    logBox.scrollTop = logBox.scrollHeight;
  }

  function updateStages(msg) {
    const lower = msg.toLowerCase();
    Object.entries(STAGE_KEYWORDS).forEach(([stageId, keywords]) => {
      const el = document.getElementById(stageId);
      if (!el) return;
      if (el.classList.contains("done")) return;
      const match = keywords.some((kw) => lower.includes(kw));
      if (match) {
        // Mark previous stages done
        let found = false;
        document.querySelectorAll(".stage-item").forEach((s) => {
          if (s.id === stageId) { found = true; s.classList.add("active"); }
          else if (!found) { s.classList.remove("active"); s.classList.add("done"); }
        });
      }
    });
  }

  const evtSource = new EventSource(`/stream/${JOB_ID}`);

  evtSource.onmessage = (e) => {
    if (!e.data || e.data === "{}") return;
    let data;
    try { data = JSON.parse(e.data); } catch { return; }

    if (data.heartbeat) return;

    const msg = data.message || "";
    const pct = typeof data.progress === "number" ? data.progress : 0;

    // Update UI
    if (bar)    bar.style.width = `${pct}%`;
    if (pctEl)  pctEl.textContent = `${pct}%`;
    if (statusEl) statusEl.textContent = msg;
    appendLog(msg);
    updateStages(msg);

    if (data.done) {
      evtSource.close();
      if (data.status === "error") {
        iconEl.textContent = "❌";
        iconEl.style.animation = "none";
        errorEl.classList.remove("hidden");
        document.getElementById("errorMsg").textContent = msg;
      } else {
        iconEl.textContent = "✅";
        iconEl.style.animation = "none";
        // Mark all stages done
        document.querySelectorAll(".stage-item").forEach((s) => {
          s.classList.remove("active");
          s.classList.add("done");
        });
        if (bar)   bar.style.width = "100%";
        if (pctEl) pctEl.textContent = "100%";
        ctaEl.classList.remove("hidden");
        // Auto-redirect after 1.5s
        setTimeout(() => { window.location.href = EDITOR_URL; }, 1500);
      }
    }
  };

  evtSource.onerror = () => {
    evtSource.close();
    // Poll job status as fallback
    setTimeout(pollStatus, 2000);
  };
}

function pollStatus() {
  if (typeof JOB_ID === "undefined") return;
  fetch(`/editor/${JOB_ID}/status`)
    .then((r) => r.json())
    .then((data) => {
      if (data.status === "done") {
        window.location.href = EDITOR_URL;
      } else if (data.status === "error") {
        document.getElementById("progressError").classList.remove("hidden");
        document.getElementById("errorMsg").textContent = data.message || "An error occurred.";
      } else {
        setTimeout(pollStatus, 2000);
      }
    })
    .catch(() => setTimeout(pollStatus, 3000));
}
