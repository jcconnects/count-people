// Room-count viewer: pick a run, browse the 12 views, point at a person to see every view that
// saw them and which one counts them. Data comes from viewer.py (/api/runs, /images/...).
"use strict";

// ---------- user-facing text (pt-BR) ----------
const TEXT = {
  hint: "Passe o mouse ou toque numa pessoa para ver em quais vistas ela aparece e qual delas a conta.",
  noRunsTitle: "Nenhuma contagem ainda",
  noRunsBody: "Rode a contagem da sala e recarregue esta página.",
  noRunsCode: "python -X utf8 occupancy/yolo/count_room.py",
  serverTitle: "Não consegui falar com o servidor",
  serverBody: "Confira se o viewer.py ainda está rodando no terminal.",
  serverCode: "python -X utf8 occupancy/yolo/viewer.py",
  imageMissing: "Imagem não encontrada em snapshots/",
  people: "Pessoas na sala",
  seated: "Sentadas",
  standing: "Em pé",
  sumOfViews: "Soma das vistas",
  repeated: (n) => `${n} repetidas removidas`,
  reverse: (n, pct) => `prioridade invertida: ${n} (${pct})`,
  busiest: (n) => `vista mais cheia: ${n}`,
  countedHere: "Contada nesta vista",
  countedElsewhere: (view) => `Contada em ${view}`,
  seenIn: (n) => (n === 1 ? "Vista só aqui." : `Aparece em ${n} vistas:`),
  seatedPill: "sentada",
  standingPill: "em pé",
  tilePill: "achada no bloco ampliado",
  confidence: (c) => `confiança ${c.toFixed(2)}`,
  viewSummary: (counted, seen) => `${counted} contadas · ${seen} detectadas`,
  personLabel: (view, id, counted) => `Pessoa ${id + 1} em ${view}, ${counted ? "contada aqui" : "contada em outra vista"}`,
};

// ---------- state ----------
const state = {
  runs: [],
  room: null,
  groups: new Map(),    // owner key -> [{ view, person }]: the same person across views
  viewIndex: 0,
  linkedKey: null,      // person highlighted in every view
  pinned: false,        // a click keeps the highlight; hover alone does not
  show: { counted: true, duplicates: true, standing: false },
};

const $ = (id) => document.getElementById(id);
const SVG_NS = "http://www.w3.org/2000/svg";
const ownerKey = (person) => `${person.owner.view}#${person.owner.id}`;

// ---------- start ----------
init();

async function init() {
  bindControls();
  try {
    state.runs = await fetchJson("/api/runs");
  } catch {
    return showState(TEXT.serverTitle, TEXT.serverBody, TEXT.serverCode);
  }
  if (state.runs.length === 0) return showState(TEXT.noRunsTitle, TEXT.noRunsBody, TEXT.noRunsCode);

  const fromUrl = new URLSearchParams(location.hash.slice(1));
  const run = state.runs.find((r) => r.run === fromUrl.get("run")) ?? state.runs.at(-1);
  renderRunChips();
  await loadRun(run.run, fromUrl.get("view"));
}

async function fetchJson(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url}: HTTP ${response.status}`);
  return response.json();
}

async function loadRun(runName, viewName = null) {
  $("app").setAttribute("aria-busy", "true");
  try {
    state.room = await fetchJson(`/api/runs/${runName}`);
  } catch {
    $("app").setAttribute("aria-busy", "false");
    return showState(TEXT.serverTitle, TEXT.serverBody, TEXT.serverCode);
  }
  state.groups = groupSamePeople(state.room);
  state.linkedKey = null;
  state.pinned = false;
  const index = state.room.views.findIndex((v) => v.view === viewName);
  state.viewIndex = index >= 0 ? index : 0;

  renderRunChips();
  renderStats();
  renderGrid();
  showView(state.viewIndex);
  $("app").setAttribute("aria-busy", "false");
}

// Every detection points at the detection that counts it; detections sharing that owner are one person.
function groupSamePeople(room) {
  const groups = new Map();
  for (const { view, people } of room.views) {
    for (const person of people) {
      const key = ownerKey(person);
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key).push({ view, person });
    }
  }
  return groups;
}

// ---------- run chips ----------
function renderRunChips() {
  const nav = $("runs");
  nav.replaceChildren(...state.runs.map((run) => {
    const chip = document.createElement("button");
    chip.type = "button";
    chip.className = "run-chip";
    chip.setAttribute("aria-current", String(state.room?.run === run.run));
    chip.innerHTML = `<span class="run-date">${formatDate(run.captured_at)}</span>
      <span class="run-count">${run.totals.people} <small>pessoas</small></span>`;
    chip.addEventListener("click", () => loadRun(run.run));
    return chip;
  }));
  nav.querySelector('[aria-current="true"]')?.scrollIntoView({ inline: "nearest", block: "nearest" });
}

function formatDate(iso) {
  if (!iso) return "—";
  const date = new Date(iso);
  return date.toLocaleString("pt-BR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
}

// ---------- totals ----------
function renderStats() {
  const t = state.room.totals;
  const repeated = t.detections_all_views - t.people;
  const difference = t.people ? (t.people_reverse_priority - t.people) / t.people : 0;
  const pct = `${difference >= 0 ? "+" : ""}${(difference * 100).toFixed(0)}%`;
  $("stats").innerHTML = `
    ${stat(TEXT.people, t.people, TEXT.reverse(t.people_reverse_priority, pct), "stat-hero")}
    ${stat(TEXT.seated, t.seated, "")}
    ${stat(TEXT.standing, t.standing, "")}
    ${stat(TEXT.sumOfViews, t.detections_all_views, `${TEXT.repeated(repeated)} · ${TEXT.busiest(t.busiest_single_view)}`)}`;
}

function stat(label, value, note, extraClass = "") {
  return `<article class="stat ${extraClass}">
    <p class="stat-label">${label}</p><p class="stat-value">${value}</p>
    ${note ? `<p class="stat-note">${note}</p>` : ""}</article>`;
}

// ---------- thumbnails ----------
function renderGrid() {
  $("grid").replaceChildren(...state.room.views.map((view, index) => {
    const counted = view.people.filter((p) => p.counted).length;
    const card = document.createElement("button");
    card.type = "button";
    card.className = "thumb";
    card.dataset.view = view.view;
    card.setAttribute("aria-label", `${view.view}: ${TEXT.viewSummary(counted, view.people.length)}`);
    card.innerHTML = `<div class="thumb-frame">
        <img src="/thumbs/${state.room.run}/${view.view}.jpg" alt="" decoding="async">
      </div>
      <div class="thumb-meta">
        <span class="thumb-name">${view.view.replace("COUNT_", "")}</span>
        <span class="thumb-count"><strong>${counted}</strong> / ${view.people.length}</span>
      </div>`;
    card.querySelector(".thumb-frame").append(drawBoxes(view, false));
    card.addEventListener("click", () => showView(index));
    return card;
  }));
}

function imageUrl(viewName) {
  return `/images/${state.room.run}/${viewName}.jpg`;
}

// ---------- the big view ----------
function showView(index) {
  const count = state.room.views.length;
  state.viewIndex = (index + count) % count;
  const view = state.room.views[state.viewIndex];
  const counted = view.people.filter((p) => p.counted).length;

  $("stage-title").innerHTML = `${view.view} <small>zoom ${view.zoom.toFixed(2)}× · ${TEXT.viewSummary(counted, view.people.length)}</small>`;
  const image = $("stage-image");
  image.classList.add("is-loading");
  image.alt = `${view.view}, ${TEXT.viewSummary(counted, view.people.length)}`;
  image.onload = () => image.classList.remove("is-loading");
  image.onerror = () => { image.classList.remove("is-loading"); renderInspector(TEXT.imageMissing); };
  image.src = imageUrl(view.view);

  $("stage-overlay").replaceWith(Object.assign(drawBoxes(view, true), { id: "stage-overlay" }));
  for (const card of $("grid").children) {
    card.setAttribute("aria-current", String(card.dataset.view === view.view));
  }
  location.hash = `run=${state.room.run}&view=${view.view}`;
  applyHighlight();
}

// One SVG per view, in image pixels, stretched over the photo. Interactive on the stage only.
function drawBoxes(view, interactive) {
  const [width, height] = state.room.image_size;
  const svg = document.createElementNS(SVG_NS, "svg");
  svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
  svg.setAttribute("preserveAspectRatio", "none");
  svg.classList.add("overlay");
  if (interactive) {
    svg.setAttribute("role", "group");
    svg.setAttribute("aria-label", "Pessoas detectadas");
  } else {
    svg.setAttribute("aria-hidden", "true");
  }

  for (const person of view.people) {
    const [x1, y1, x2, y2] = person.box;
    const rect = document.createElementNS(SVG_NS, "rect");
    rect.setAttribute("x", x1);
    rect.setAttribute("y", y1);
    rect.setAttribute("width", x2 - x1);
    rect.setAttribute("height", y2 - y1);
    rect.setAttribute("rx", 4);
    rect.classList.add("box", person.counted ? "counted" : "duplicate");
    if (!person.seated) rect.classList.add("standing");
    rect.dataset.key = ownerKey(person);

    if (!interactive) { svg.append(rect); continue; }
    const group = document.createElementNS(SVG_NS, "g");
    group.classList.add("person");
    group.setAttribute("tabindex", "0");
    group.setAttribute("role", "button");
    group.setAttribute("aria-label", TEXT.personLabel(view.view, person.id, person.counted));
    group.append(rect);
    // Hover and keyboard focus only preview; a click (or Enter/Space) pins, a second one unpins.
    // Focus must not pin: a mouse click focuses first, and the click would then undo the pin.
    const preview = (key) => { if (!state.pinned) link(key); };
    const togglePin = () => {
      const samePinned = state.pinned && state.linkedKey === rect.dataset.key;
      link(samePinned ? null : rect.dataset.key, !samePinned);
    };
    group.addEventListener("pointerenter", () => preview(rect.dataset.key));
    group.addEventListener("pointerleave", () => preview(null));
    group.addEventListener("focus", () => preview(rect.dataset.key));
    group.addEventListener("blur", () => preview(null));
    group.addEventListener("click", togglePin);
    group.addEventListener("keydown", (event) => {
      if (event.key !== "Enter" && event.key !== " ") return;
      event.preventDefault();
      togglePin();
    });
    svg.append(group);
  }
  return svg;
}

// ---------- linking the same person across views ----------
function link(key, pin = false) {
  state.linkedKey = key;
  state.pinned = Boolean(key) && pin;
  applyHighlight();
}

function applyHighlight() {
  const key = state.linkedKey;
  for (const rect of document.querySelectorAll(".box")) {
    rect.classList.toggle("linked", key !== null && rect.dataset.key === key);
  }
  const viewsWithPerson = new Set((state.groups.get(key) ?? []).map((entry) => entry.view));
  for (const card of $("grid").children) {
    card.classList.toggle("has-linked", viewsWithPerson.has(card.dataset.view));
  }
  renderInspector();
}

function renderInspector(message = null) {
  const inspector = $("inspector");
  const entries = state.groups.get(state.linkedKey);
  if (message || !entries) {
    inspector.innerHTML = `<p class="muted">${message ?? TEXT.hint}</p>`;
    return;
  }
  // Describe the person as seen in the current view; if this view does not show them, use the owner's.
  const currentView = state.room.views[state.viewIndex].view;
  const here = entries.find((entry) => entry.view === currentView)
    ?? entries.find((entry) => entry.person.counted) ?? entries[0];
  const person = here.person;
  const owner = person.owner.view;
  const countedHere = owner === currentView;
  const pills = [
    `<span class="pill ${countedHere ? "ok" : ""}">${countedHere ? TEXT.countedHere : TEXT.countedElsewhere(owner)}</span>`,
    `<span class="pill ${person.seated ? "" : "warn"}">${person.seated ? TEXT.seatedPill : TEXT.standingPill}</span>`,
    person.from_tile ? `<span class="pill">${TEXT.tilePill}</span>` : "",
    `<span class="muted">${TEXT.confidence(person.confidence)}</span>`,
  ].join("");
  const jumps = entries.map(({ view }) =>
    `<button type="button" class="jump ${view === owner ? "is-owner" : ""}" data-view="${view}">${view}${view === owner ? " ✓" : ""}</button>`).join("");

  inspector.innerHTML = `<p class="inspector-head">${pills}</p>
    <p class="muted">${TEXT.seenIn(entries.length)}</p>
    ${entries.length > 1 ? `<div class="jumps">${jumps}</div>` : ""}`;
  for (const button of inspector.querySelectorAll(".jump")) {
    button.addEventListener("click", () => {
      state.pinned = true;  // keep the person highlighted while jumping between views
      showView(state.room.views.findIndex((v) => v.view === button.dataset.view));
    });
  }
}

// ---------- controls ----------
function bindControls() {
  $("prev").addEventListener("click", () => showView(state.viewIndex - 1));
  $("next").addEventListener("click", () => showView(state.viewIndex + 1));

  for (const toggle of document.querySelectorAll("[data-toggle]")) {
    toggle.addEventListener("click", () => {
      const name = toggle.dataset.toggle;
      state.show[name] = !state.show[name];
      toggle.setAttribute("aria-pressed", String(state.show[name]));
      applyToggles();
    });
  }
  applyToggles();

  document.addEventListener("keydown", (event) => {
    if (!state.room || event.altKey || event.ctrlKey || event.metaKey) return;
    if (event.key === "ArrowRight") showView(state.viewIndex + 1);
    else if (event.key === "ArrowLeft") showView(state.viewIndex - 1);
    else if (event.key === "Escape") link(null);
  });
}

// Toggles are classes on the page, so the stage and the thumbnails obey the same switches.
function applyToggles() {
  document.body.classList.toggle("hide-counted", !state.show.counted);
  document.body.classList.toggle("hide-duplicates", !state.show.duplicates);
  document.body.classList.toggle("show-standing", state.show.standing);
}

// ---------- empty / error ----------
function showState(title, body, code) {
  const node = $("state-template").content.cloneNode(true);
  node.querySelector(".state-title").textContent = title;
  node.querySelector(".state-body").textContent = body;
  node.querySelector(".state-code").textContent = code;
  $("app").setAttribute("aria-busy", "false");
  $("app").replaceChildren(node);
}
