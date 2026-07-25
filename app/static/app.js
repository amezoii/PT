"use strict";

const $ = (id) => document.getElementById(id);

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(payload.detail || `Request failed (${response.status})`);
  }
  return payload;
}

/* --------------------------------- status --------------------------------- */

async function loadStatus() {
  const status = await api("/api/status");
  const pills = [
    status.rebrickable
      ? ["on", "Rebrickable connected"]
      : ["off", "Offline mode — sample sets only"],
    status.claude
      ? ["on", `Claude ready (${status.claude_model})`]
      : ["off", "Claude key not set"],
  ];
  $("status-pills").innerHTML = pills
    .map(([cls, text]) => `<span class="pill ${cls}">${escapeHtml(text)}</span>`)
    .join("");

  if (!status.claude) {
    const engine = $("engine");
    [...engine.options].forEach((opt) => {
      if (opt.value !== "templates") {
        opt.textContent += " — needs ANTHROPIC_API_KEY";
      }
    });
  }
  if (!status.rebrickable) {
    $("add-hint").textContent = "Offline mode: try demo1, demo2 or demo3.";
  }
}

/* ------------------------------- collection -------------------------------- */

async function loadSets() {
  const data = await api("/api/sets");
  renderSets(data.sets);
  renderSummary(data.summary);
}

function renderSets(sets) {
  const list = $("sets-list");
  if (!sets.length) {
    list.innerHTML = `<p class="empty">No sets yet. Add one above to get started.</p>`;
    return;
  }
  list.innerHTML = sets
    .map(
      (s) => `
      <div class="set-card">
        ${
          s.img_url
            ? `<img src="${escapeHtml(s.img_url)}" alt="" loading="lazy" />`
            : `<div class="swatch" style="width:44px;height:44px;background:var(--bg);border-radius:6px"></div>`
        }
        <div>
          <div class="name">${escapeHtml(s.name)}</div>
          <div class="meta">${escapeHtml(s.set_num)} · ${s.num_parts ?? "?"} pieces${
            s.year ? ` · ${s.year}` : ""
          }</div>
        </div>
        <div class="actions">
          <input type="number" min="1" max="99" value="${s.copies}"
                 title="How many copies you own"
                 data-copies="${escapeHtml(s.set_num)}" />
          <button data-remove="${escapeHtml(s.set_num)}" title="Remove set">✕</button>
        </div>
      </div>`
    )
    .join("");

  list.querySelectorAll("[data-remove]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      btn.disabled = true;
      try {
        await api(`/api/sets/${encodeURIComponent(btn.dataset.remove)}`, { method: "DELETE" });
        await loadSets();
      } catch (err) {
        setHint(err.message, true);
        btn.disabled = false;
      }
    });
  });

  list.querySelectorAll("[data-copies]").forEach((input) => {
    input.addEventListener("change", async () => {
      try {
        await api(`/api/sets/${encodeURIComponent(input.dataset.copies)}`, {
          method: "PATCH",
          body: JSON.stringify({ copies: Number(input.value) || 1 }),
        });
        await loadSets();
      } catch (err) {
        setHint(err.message, true);
      }
    });
  });
}

function renderSummary(summary) {
  const box = $("collection-summary");
  if (!summary || !summary.total_parts) {
    box.innerHTML = "";
    return;
  }
  const kinds = Object.entries(summary.by_kind)
    .slice(0, 10)
    .map(([kind, n]) => `<span>${escapeHtml(kind)} · ${n}</span>`)
    .join("");
  box.innerHTML = `
    <div class="big">${summary.total_parts.toLocaleString()} pieces</div>
    <div class="meta" style="color:var(--muted)">${summary.distinct_lines} distinct part/colour combinations</div>
    <div class="kinds">${kinds}</div>`;
}

function setHint(text, isError = false) {
  const hint = $("add-hint");
  hint.textContent = text;
  hint.classList.toggle("error", isError);
}

/* ---------------------------------- ideas ---------------------------------- */

function renderIdeas(payload) {
  const warnings = $("warnings");
  warnings.innerHTML = (payload.warnings || [])
    .map((w) => `<div class="warn">${escapeHtml(w)}</div>`)
    .join("");

  const container = $("ideas");
  if (!payload.ideas.length) {
    container.innerHTML = `<p class="empty">No matches yet. Add more sets, or tick "include builds I'm a few pieces short on".</p>`;
    return;
  }

  container.innerHTML = payload.ideas.map(ideaHtml).join("");
  container.querySelectorAll(".idea > header").forEach((header) => {
    header.addEventListener("click", () => header.parentElement.classList.toggle("open"));
  });
}

function ideaHtml(idea, index) {
  const badges = [
    idea.buildable
      ? `<span class="badge buildable">buildable now</span>`
      : `<span class="badge partial">${Math.round(idea.coverage * 100)}% of parts</span>`,
    `<span class="badge">${escapeHtml(idea.difficulty)}</span>`,
    idea.source === "claude" ? `<span class="badge claude">Claude</span>` : "",
  ].join("");

  const missing = idea.missing.length
    ? `<p class="missing">Short on: ${escapeHtml(idea.missing.join(", "))}. Substitute something similar — nothing here is precious.</p>`
    : "";

  return `
    <article class="idea ${index === 0 ? "open" : ""}">
      <header>
        <h3>${escapeHtml(idea.name)}</h3>
        <div class="badges">${badges}</div>
        <p class="tagline">${escapeHtml(idea.tagline)}</p>
      </header>
      <div class="body">
        ${missing}
        <h4>Parts to find</h4>
        <div class="parts-grid">${idea.parts.map(partHtml).join("")}</div>
        <h4>Instructions</h4>
        <ol class="steps">${idea.steps.map((s) => `<li>${escapeHtml(s)}</li>`).join("")}</ol>
      </div>
    </article>`;
}

function partHtml(slot) {
  const short = slot.found < slot.needed && !slot.optional;
  // Show a thumbnail per matched part; fall back to the requirement text.
  if (!slot.parts.length) {
    return `
      <div class="part ${short ? "short" : ""}">
        <div class="swatch"></div>
        <div class="label">
          <b>${escapeHtml(slot.label)}</b>
          <span>${escapeHtml(slot.requirement)}${slot.optional ? " (optional)" : ""} — none found</span>
        </div>
      </div>`;
  }

  return slot.parts
    .map((p) => {
      // Swatch underneath, photo on top. If the photo 404s we drop it and the
      // colour shows through, which is still useful for finding the brick.
      const swatch = `<span class="swatch"${
        p.color_rgb ? ` style="background:#${escapeHtml(p.color_rgb)}"` : ""
      }></span>`;
      const thumb = `
        <span class="thumb">
          ${swatch}
          ${
            p.img_url
              ? `<img src="${escapeHtml(p.img_url)}" alt="${escapeHtml(p.name)}"
                      loading="lazy" onerror="this.remove()" />`
              : ""
          }
        </span>`;
      return `
        <div class="part ${short ? "short" : ""}">
          ${thumb}
          <div class="label">
            <b>${escapeHtml(p.name)}</b>
            <span>${escapeHtml(p.color_name)}${p.substitute ? " · substitute" : ""}</span>
          </div>
          <div class="qty">×${p.quantity}</div>
        </div>`;
    })
    .join("");
}

/* --------------------------------- wiring ---------------------------------- */

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (ch) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[ch]));
}

$("add-set-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const input = $("set-input");
  const button = $("add-btn");
  const value = input.value.trim();
  if (!value) return;

  button.disabled = true;
  setHint("Looking up set…");
  try {
    const result = await api("/api/sets", {
      method: "POST",
      body: JSON.stringify({ set_num: value }),
    });
    setHint(`Added ${result.set.name} (${result.part_lines} part lines).`);
    input.value = "";
    await loadSets();
  } catch (err) {
    setHint(err.message, true);
  } finally {
    button.disabled = false;
  }
});

$("engine").addEventListener("change", (event) => {
  $("theme-control").hidden = event.target.value === "templates";
});

$("ideas-btn").addEventListener("click", async () => {
  const button = $("ideas-btn");
  const engine = $("engine").value;
  button.disabled = true;
  $("warnings").innerHTML = "";
  $("ideas").innerHTML = `<p class="spinner">${
    engine === "templates" ? "Matching your bricks…" : "Asking Claude — this takes a few seconds…"
  }</p>`;

  try {
    const payload = await api("/api/ideas", {
      method: "POST",
      body: JSON.stringify({
        engine,
        include_partial: $("include-partial").checked,
        theme: $("theme").value,
      }),
    });
    renderIdeas(payload);
  } catch (err) {
    $("ideas").innerHTML = `<p class="empty">${escapeHtml(err.message)}</p>`;
  } finally {
    button.disabled = false;
  }
});

loadStatus().catch(() => {});
loadSets().catch((err) => setHint(err.message, true));
