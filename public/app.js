/* global fetch, document, window, navigator */

const state = {
  allQuestions: [],
  filtered: [],
  searchQuery: "",
};

const elements = {
  questions: document.getElementById("questions"),
  count: document.getElementById("count"),
  status: document.getElementById("status"),
  search: document.getElementById("searchInput"),
};

function setStatus(message, type = "info") {
  if (!message) {
    elements.status.classList.remove("show");
    elements.status.textContent = "";
    return;
  }
  elements.status.classList.add("show");
  elements.status.textContent = message;
}

function escapeHtml(text) {
  return text
    .replaceAll(/&/g, "&amp;")
    .replaceAll(/</g, "&lt;")
    .replaceAll(/>/g, "&gt;")
    .replaceAll(/"/g, "&quot;")
    .replaceAll(/'/g, "&#039;");
}

function highlight(text, query) {
  if (!query) return escapeHtml(text);
  try {
    const re = new RegExp(`(${query.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")})`, "ig");
    return escapeHtml(text).replace(re, '<span class="highlight">$1</span>');
  } catch {
    return escapeHtml(text);
  }
}

function render() {
  elements.count.textContent = String(state.filtered.length);
  if (state.filtered.length === 0) {
    elements.questions.innerHTML = "";
    setStatus("No questions match your search.");
    return;
  }
  setStatus("");
  const html = state.filtered
    .map((q) => {
      const displayText = highlight(q.text, state.searchQuery);
      const label = q.number_in_pdf != null ? `Q${q.number_in_pdf}` : `#${q.id}`;
      const anchor = `q-${q.id}`;
      return `
        <article class="question-card" id="${anchor}">
          <div class="id">${label}</div>
          <div class="text">${displayText}</div>
          <div class="card-actions">
            <button class="button" data-copy="${encodeURIComponent(q.text)}">Copy</button>
            <a class="button" href="#${anchor}">Link</a>
          </div>
        </article>
      `;
    })
    .join("");
  elements.questions.innerHTML = html;

  // Wire copy buttons
  elements.questions.querySelectorAll("[data-copy]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const text = decodeURIComponent(btn.getAttribute("data-copy") || "");
      try {
        await navigator.clipboard.writeText(text);
        btn.textContent = "Copied";
        setTimeout(() => (btn.textContent = "Copy"), 900);
      } catch (_) {
        btn.textContent = "Failed";
        setTimeout(() => (btn.textContent = "Copy"), 1000);
      }
    });
  });
}

function applySearch() {
  const q = state.searchQuery.trim();
  if (!q) {
    state.filtered = state.allQuestions.slice();
  } else {
    const lower = q.toLowerCase();
    state.filtered = state.allQuestions.filter((item) => item.text.toLowerCase().includes(lower));
  }
  render();
}

function debounce(fn, ms) {
  let timer = null;
  return (...args) => {
    clearTimeout(timer);
    timer = setTimeout(() => fn(...args), ms);
  };
}

async function boot() {
  try {
    const res = await fetch("./questions.json", { cache: "no-store" });
    if (!res.ok) {
      setStatus("questions.json not found. Run the extractor or place the PDF and generate output.");
      state.allQuestions = [];
      state.filtered = [];
      render();
      return;
    }
    const data = await res.json();
    state.allQuestions = (data.questions || []).map((q, idx) => ({
      id: q.id != null ? q.id : idx + 1,
      number_in_pdf: q.number_in_pdf ?? null,
      text: String(q.text || "").trim(),
    }));
    state.filtered = state.allQuestions.slice();
    render();
  } catch (err) {
    console.error(err);
    setStatus("Failed to load questions. Check console for details.");
  }
}

window.addEventListener("DOMContentLoaded", () => {
  elements.search.addEventListener("input", debounce((ev) => {
    state.searchQuery = ev.target.value || "";
    applySearch();
  }, 160));
  boot();
});