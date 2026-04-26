/* editor.js — Newsletter editor interactions */

// ---------------------------------------------------------------------------
// Formatting toolbar
// ---------------------------------------------------------------------------
function execFmt(cmd, value) {
  document.execCommand(cmd, false, value || null);
  const focused = document.querySelector(".section-content[contenteditable='true']");
  if (focused) focused.focus();
}

// ---------------------------------------------------------------------------
// Export dropdown toggle
// ---------------------------------------------------------------------------
function toggleExportMenu() {
  const dd = document.getElementById("exportDropdown");
  dd.classList.toggle("open");
}
document.addEventListener("click", (e) => {
  if (!e.target.closest(".export-menu")) {
    const dd = document.getElementById("exportDropdown");
    if (dd) dd.classList.remove("open");
  }
});

// ---------------------------------------------------------------------------
// Section editing
// ---------------------------------------------------------------------------
const _originals = {};   // section_id → original html

function toggleEdit(sectionId) {
  const content = document.getElementById(`content-${sectionId}`);
  const editBtn  = document.getElementById(`editBtn-${sectionId}`);
  const saveBtn  = document.getElementById(`saveBtn-${sectionId}`);

  if (content.contentEditable === "true") {
    // Cancel edit — restore original
    content.contentEditable = "false";
    if (_originals[sectionId] !== undefined) {
      content.innerHTML = _originals[sectionId];
    }
    editBtn.classList.remove("hidden");
    saveBtn.classList.add("hidden");
    editBtn.textContent = "✏️ Edit";
  } else {
    // Enter edit mode
    _originals[sectionId] = content.innerHTML;
    content.contentEditable = "true";
    content.focus();
    editBtn.classList.add("hidden");
    saveBtn.classList.remove("hidden");
  }
}

function saveSection(sectionId) {
  const content = document.getElementById(`content-${sectionId}`);
  const editBtn  = document.getElementById(`editBtn-${sectionId}`);
  const saveBtn  = document.getElementById(`saveBtn-${sectionId}`);
  const html = content.innerHTML;

  saveBtn.textContent = "💾 Saving…";
  saveBtn.disabled = true;

  fetch(SAVE_URL, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ section_id: sectionId, content: html }),
  })
    .then((r) => r.json())
    .then((data) => {
      content.contentEditable = "false";
      editBtn.classList.remove("hidden");
      saveBtn.classList.add("hidden");
      saveBtn.textContent = "💾 Save";
      saveBtn.disabled = false;
      editBtn.textContent = "✏️ Edit";
      _originals[sectionId] = html;
      showToast("✅ Section saved");
    })
    .catch(() => {
      saveBtn.textContent = "💾 Save";
      saveBtn.disabled = false;
      showToast("❌ Save failed — check connection");
    });
}

// ---------------------------------------------------------------------------
// Section navigation
// ---------------------------------------------------------------------------
function navToSection(sectionId, linkEl) {
  // Update active nav link
  document.querySelectorAll(".section-nav-item").forEach((a) => a.classList.remove("active"));
  linkEl.classList.add("active");

  // Scroll to section in editor
  const el = document.getElementById(`sec-${sectionId}`);
  if (el) {
    el.scrollIntoView({ behavior: "smooth", block: "start" });
  }
  return false;
}

// Highlight active section while scrolling
function initScrollSpy() {
  const main = document.getElementById("editorMain");
  const sections = document.querySelectorAll(".nl-section");
  if (!main || !sections.length) return;

  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          const id = entry.target.dataset.sectionId;
          document.querySelectorAll(".section-nav-item").forEach((a) => {
            if (a.dataset.section === id) a.classList.add("active");
            else a.classList.remove("active");
          });
        }
      });
    },
    { root: main, threshold: 0.3 }
  );

  sections.forEach((s) => observer.observe(s));
}

// ---------------------------------------------------------------------------
// Toast notification
// ---------------------------------------------------------------------------
let _toastTimer = null;
function showToast(msg) {
  const toast = document.getElementById("saveToast");
  if (!toast) return;
  toast.textContent = msg;
  toast.classList.remove("hidden");
  toast.style.opacity = "1";
  clearTimeout(_toastTimer);
  _toastTimer = setTimeout(() => {
    toast.style.opacity = "0";
    setTimeout(() => toast.classList.add("hidden"), 300);
  }, 2500);
}

// ---------------------------------------------------------------------------
// Keyboard shortcuts
// ---------------------------------------------------------------------------
document.addEventListener("keydown", (e) => {
  // Ctrl/Cmd + S → save the currently active editable section
  if ((e.ctrlKey || e.metaKey) && e.key === "s") {
    const active = document.querySelector(".section-content[contenteditable='true']");
    if (active) {
      e.preventDefault();
      const sectionId = active.id.replace("content-", "");
      saveSection(sectionId);
    }
  }
  // Escape → cancel edit
  if (e.key === "Escape") {
    const active = document.querySelector(".section-content[contenteditable='true']");
    if (active) {
      const sectionId = active.id.replace("content-", "");
      toggleEdit(sectionId);
    }
  }
});

// ---------------------------------------------------------------------------
// Init
// ---------------------------------------------------------------------------
document.addEventListener("DOMContentLoaded", () => {
  initScrollSpy();
});
