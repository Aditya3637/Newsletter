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
  document.getElementById("exportDropdown").classList.toggle("open");
}
document.addEventListener("click", (e) => {
  if (!e.target.closest(".export-menu")) {
    const dd = document.getElementById("exportDropdown");
    if (dd) dd.classList.remove("open");
  }
});

// ---------------------------------------------------------------------------
// Word count
// ---------------------------------------------------------------------------
function updateWordCount() {
  const active = document.querySelector(".section-content[contenteditable='true']");
  const el = document.getElementById("wordCountLabel");
  if (!el) return;
  if (!active) { el.textContent = "— words"; return; }
  const text = active.innerText || active.textContent || "";
  const words = text.trim().split(/\s+/).filter(Boolean).length;
  el.textContent = `${words} words`;
}

// ---------------------------------------------------------------------------
// Section editing
// ---------------------------------------------------------------------------
const _originals = {};

function toggleEdit(sectionId) {
  const content = document.getElementById(`content-${sectionId}`);
  const editBtn  = document.getElementById(`editBtn-${sectionId}`);
  const saveBtn  = document.getElementById(`saveBtn-${sectionId}`);

  if (content.contentEditable === "true") {
    // Cancel — restore original
    content.contentEditable = "false";
    if (_originals[sectionId] !== undefined) {
      content.innerHTML = _originals[sectionId];
    }
    editBtn.classList.remove("hidden");
    saveBtn.classList.add("hidden");
    editBtn.textContent = "✏️ Edit";
    updateWordCount();
  } else {
    _originals[sectionId] = content.innerHTML;
    content.contentEditable = "true";
    content.focus();
    editBtn.classList.add("hidden");
    saveBtn.classList.remove("hidden");
    updateWordCount();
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
    .then(() => {
      content.contentEditable = "false";
      editBtn.classList.remove("hidden");
      saveBtn.classList.add("hidden");
      saveBtn.textContent = "💾 Save";
      saveBtn.disabled = false;
      editBtn.textContent = "✏️ Edit";
      _originals[sectionId] = html;
      updateWordCount();
      showToast("✅ Section saved");
    })
    .catch(() => {
      saveBtn.textContent = "💾 Save";
      saveBtn.disabled = false;
      showToast("❌ Save failed — check connection");
    });
}

// ---------------------------------------------------------------------------
// Regenerate modal
// ---------------------------------------------------------------------------
function openRegenModal(sectionId) {
  document.getElementById("regenSectionId").value = sectionId;
  document.getElementById("regenInstructions").value = "";
  document.getElementById("regenModal").classList.remove("hidden");
  setTimeout(() => document.getElementById("regenInstructions").focus(), 80);
}

function closeRegenModal(e) {
  if (e && e.target !== document.getElementById("regenModal")) return;
  document.getElementById("regenModal").classList.add("hidden");
}

function confirmRegen() {
  const sectionId = document.getElementById("regenSectionId").value;
  const instructions = document.getElementById("regenInstructions").value.trim();
  const btn = document.getElementById("regenConfirmBtn");

  btn.textContent = "⏳ Regenerating…";
  btn.disabled = true;

  fetch(REGEN_URL, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ section_id: sectionId, instructions }),
  })
    .then((r) => r.json())
    .then((data) => {
      btn.textContent = "🔄 Regenerate";
      btn.disabled = false;
      document.getElementById("regenModal").classList.add("hidden");
      if (data.error) { showToast("❌ " + data.error); return; }
      const content = document.getElementById(`content-${sectionId}`);
      if (content) {
        content.innerHTML = data.html || "";
        _originals[sectionId] = data.html || "";
      }
      showToast("✅ Section regenerated");
    })
    .catch(() => {
      btn.textContent = "🔄 Regenerate";
      btn.disabled = false;
      showToast("❌ Regeneration failed");
    });
}

// ---------------------------------------------------------------------------
// Section reordering (up / down arrows in sidebar)
// ---------------------------------------------------------------------------
function moveSection(sectionId, direction) {
  const preview = document.getElementById("newsletterPreview");
  const sections = Array.from(preview.querySelectorAll(".nl-section"));
  const idx = sections.findIndex((s) => s.dataset.sectionId === sectionId);
  if (idx < 0) return;

  const target = direction === -1 ? idx - 1 : idx + 1;
  if (target < 0 || target >= sections.length) return;

  const moving = sections[idx];
  const sibling = sections[target];

  if (direction === -1) {
    preview.insertBefore(moving, sibling);
  } else {
    preview.insertBefore(sibling, moving);
  }

  // Sync sidebar nav order
  const nav = document.getElementById("sectionNav");
  const navItems = Array.from(nav.querySelectorAll(".section-nav-item-wrap"));
  const navIdx = navItems.findIndex((n) => n.dataset.sectionId === sectionId);
  if (navIdx >= 0) {
    const movingNav = navItems[navIdx];
    const siblingNav = navItems[navIdx + direction];
    if (siblingNav) {
      if (direction === -1) nav.insertBefore(movingNav, siblingNav);
      else nav.insertBefore(siblingNav, movingNav);
    }
  }

  // Persist new order to server
  const newOrder = Array.from(
    preview.querySelectorAll(".nl-section")
  ).map((s) => s.dataset.sectionId);

  fetch(REORDER_URL, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ order: newOrder }),
  }).catch(() => {});
  showToast("↕️ Section order updated");
}

// ---------------------------------------------------------------------------
// Section navigation + scroll-spy
// ---------------------------------------------------------------------------
function navToSection(sectionId, linkEl) {
  document.querySelectorAll(".section-nav-item").forEach((a) => a.classList.remove("active"));
  if (linkEl) linkEl.classList.add("active");
  const el = document.getElementById(`sec-${sectionId}`);
  if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
}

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
            a.classList.toggle("active", a.dataset.section === id);
          });
        }
      });
    },
    { root: main, threshold: 0.25 }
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
  if ((e.ctrlKey || e.metaKey) && e.key === "s") {
    const active = document.querySelector(".section-content[contenteditable='true']");
    if (active) {
      e.preventDefault();
      saveSection(active.id.replace("content-", ""));
    }
  }
  if (e.key === "Escape") {
    // Close regen modal if open
    const modal = document.getElementById("regenModal");
    if (modal && !modal.classList.contains("hidden")) {
      modal.classList.add("hidden");
      return;
    }
    const active = document.querySelector(".section-content[contenteditable='true']");
    if (active) toggleEdit(active.id.replace("content-", ""));
  }
});

// ---------------------------------------------------------------------------
// Init
// ---------------------------------------------------------------------------
document.addEventListener("DOMContentLoaded", () => {
  initScrollSpy();
});
