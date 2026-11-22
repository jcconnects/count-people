"use strict";
// Ground-truth labelling: one head point per person per view, linked across views through the
// calibration homographies. Plain JavaScript, no framework or CDN: the page runs offline.

const POINT_RADIUS = 6;        // screen px
const HIT_RADIUS = 11;         // screen px: how close a click must be to grab a point or a ghost
const AUTO_LINK_PX = 25;       // image px: a new point this close to a ghost joins that person
const CLICK_SLOP = 4;          // screen px a click may move before it becomes a drag
const SAVE_DELAY_MS = 700;
const UNDO_LIMIT = 300;

const $ = (id) => document.getElementById(id);
const canvas = $("canvas");
const ctx = canvas.getContext("2d");

const state = {
  runs: [], data: null, gt: null, view: null, images: {},
  scale: 1, ox: 0, oy: 0,      // screen = image * scale + offset
  selected: null,              // person id
  undo: [], saveTimer: null, dirty: false,
  pointer: null,               // the press being tracked: {kind, x, y, moved, ...}
};

// ---------- geometry ----------

function project(matrix, x, y) {
  const u = matrix[0][0] * x + matrix[0][1] * y + matrix[0][2];
  const v = matrix[1][0] * x + matrix[1][1] * y + matrix[1][2];
  const w = matrix[2][0] * x + matrix[2][1] * y + matrix[2][2];
  return w <= 1e-9 ? null : [u / w, v / w];
}

function insideImage(p) {
  const [w, h] = state.data.image_size;
  return p && p[0] >= 0 && p[0] < w && p[1] >= 0 && p[1] < h;
}

const toScreen = (x, y) => [x * state.scale + state.ox, y * state.scale + state.oy];
const toImage = (sx, sy) => [(sx - state.ox) / state.scale, (sy - state.oy) / state.scale];

/** Every person not yet marked in this view, placed where their other points project to. */
function ghostsIn(view) {
  const ghosts = [];
  for (const person of state.gt.people) {
    if (person.points[view]) continue;
    const seen = [];
    for (const [other, point] of Object.entries(person.points)) {
      const matrix = state.data.homographies[other] && state.data.homographies[other][view];
      const p = matrix && project(matrix, point.x, point.y);
      if (insideImage(p)) seen.push(p);
    }
    if (!seen.length) continue;
    const x = seen.reduce((s, p) => s + p[0], 0) / seen.length;
    const y = seen.reduce((s, p) => s + p[1], 0) / seen.length;
    ghosts.push({ id: person.id, x, y });
  }
  return ghosts;
}

function nearest(items, sx, sy, radius) {
  let best = null, bestDistance = radius;
  for (const item of items) {
    const [px, py] = toScreen(item.x, item.y);
    const d = Math.hypot(px - sx, py - sy);
    if (d <= bestDistance) { best = item; bestDistance = d; }
  }
  return best;
}

function pointsIn(view) {
  return state.gt.people.filter((p) => p.points[view])
    .map((p) => ({ id: p.id, x: p.points[view].x, y: p.points[view].y }));
}

const personById = (id) => state.gt.people.find((p) => p.id === id);
const nextId = () => state.gt.people.reduce((m, p) => Math.max(m, p.id), 0) + 1;
const round1 = (v) => Math.round(v * 10) / 10;

// ---------- edits (each one undoable) ----------

function remember() {
  state.undo.push(JSON.stringify(state.gt));
  if (state.undo.length > UNDO_LIMIT) state.undo.shift();
}

function changed() {
  state.dirty = true;
  setStatus("alterações não salvas…");
  clearTimeout(state.saveTimer);
  state.saveTimer = setTimeout(save, SAVE_DELAY_MS);
  render();
}

function addPoint(x, y) {
  remember();
  const ghost = ghostsIn(state.view)
    .filter((g) => Math.hypot(g.x - x, g.y - y) <= AUTO_LINK_PX)
    .sort((a, b) => Math.hypot(a.x - x, a.y - y) - Math.hypot(b.x - x, b.y - y))[0];
  let person = ghost && personById(ghost.id);
  if (!person) {
    person = { id: nextId(), standing: false, uncertain: false, points: {} };
    state.gt.people.push(person);
  }
  person.points[state.view] = { x: round1(x), y: round1(y), source: "manual" };
  state.selected = person.id;
  changed();
}

function linkGhost(ghost) {
  remember();
  personById(ghost.id).points[state.view] = { x: round1(ghost.x), y: round1(ghost.y), source: "manual" };
  state.selected = ghost.id;
  changed();
}

function unlinkSelected() {
  const person = personById(state.selected);
  if (!person || !person.points[state.view] || Object.keys(person.points).length < 2) return;
  remember();
  const fresh = { id: nextId(), standing: person.standing, uncertain: person.uncertain,
                  points: { [state.view]: person.points[state.view] } };
  delete person.points[state.view];
  state.gt.people.push(fresh);
  state.selected = fresh.id;
  changed();
}

function deleteSelectedPoint() {
  const person = personById(state.selected);
  if (!person || !person.points[state.view]) return;
  remember();
  delete person.points[state.view];
  if (!Object.keys(person.points).length) {
    state.gt.people = state.gt.people.filter((p) => p !== person);
    state.selected = null;
  }
  changed();
}

function toggleFlag(flag) {
  const person = personById(state.selected);
  if (!person) return;
  remember();
  person[flag] = !person[flag];
  changed();
}

function toggleDone() {
  remember();
  const done = new Set(state.gt.views_done);
  done.has(state.view) ? done.delete(state.view) : done.add(state.view);
  state.gt.views_done = state.data.views.filter((v) => done.has(v));
  changed();
}

function undo() {
  const previous = state.undo.pop();
  if (!previous) return;
  state.gt = JSON.parse(previous);
  if (state.selected && !personById(state.selected)) state.selected = null;
  changed();
}

// ---------- saving ----------

async function save() {
  if (!state.dirty || !state.gt) return;
  const body = JSON.stringify(state.gt);
  state.dirty = false;
  try {
    const response = await fetch(`/api/runs/${state.data.run}`, {
      method: "PUT", headers: { "Content-Type": "application/json" }, body,
    });
    if (!response.ok) throw new Error(`${response.status} ${await response.text()}`);
    setStatus(`salvo às ${new Date().toLocaleTimeString("pt-BR")}`);
  } catch (error) {
    state.dirty = true;
    setStatus(`não foi possível salvar: ${error.message}`, true);
  }
}

function setStatus(text, isError = false) {
  $("status").textContent = text;
  $("status").classList.toggle("is-error", isError);
}

// ---------- drawing ----------

function fit() {
  const rect = canvas.getBoundingClientRect();
  const [w, h] = state.data ? state.data.image_size : [1920, 1080];
  state.scale = Math.min(rect.width / w, rect.height / h);
  state.ox = (rect.width - w * state.scale) / 2;
  state.oy = (rect.height - h * state.scale) / 2;
}

function resizeCanvas() {
  const rect = canvas.getBoundingClientRect();
  const ratio = window.devicePixelRatio || 1;
  canvas.width = Math.round(rect.width * ratio);
  canvas.height = Math.round(rect.height * ratio);
  ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
}

function render() {
  const rect = canvas.getBoundingClientRect();
  ctx.clearRect(0, 0, rect.width, rect.height);
  if (!state.data) return;
  const image = state.images[state.view];
  const [w, h] = state.data.image_size;
  if (image && image.complete && image.naturalWidth) {
    ctx.imageSmoothingEnabled = state.scale < 2;
    ctx.drawImage(image, state.ox, state.oy, w * state.scale, h * state.scale);
  }
  const css = getComputedStyle(document.documentElement);
  const colors = { yolo: css.getPropertyValue("--yolo").trim() || "#ea7a12",
                   manual: css.getPropertyValue("--accent").trim() || "#2563eb" };

  const ghosts = ghostsIn(state.view);
  ctx.setLineDash([4, 3]);
  ctx.lineWidth = 1.5;
  for (const ghost of ghosts) {
    const [x, y] = toScreen(ghost.x, ghost.y);
    ctx.strokeStyle = ghost.id === state.selected ? "#ffd400" : "rgba(255,255,255,0.85)";
    ctx.beginPath(); ctx.arc(x, y, POINT_RADIUS + 3, 0, 2 * Math.PI); ctx.stroke();
  }
  ctx.setLineDash([]);

  ctx.font = "600 11px system-ui, sans-serif";
  for (const person of state.gt.people) {
    const point = person.points[state.view];
    if (!point) continue;
    const [x, y] = toScreen(point.x, point.y);
    ctx.fillStyle = colors[point.source] || colors.manual;
    ctx.strokeStyle = person.id === state.selected ? "#ffd400" : "#000";
    ctx.lineWidth = person.id === state.selected ? 3 : 1.5;
    ctx.beginPath(); ctx.arc(x, y, POINT_RADIUS, 0, 2 * Math.PI); ctx.fill(); ctx.stroke();
    const tag = `${person.id}${person.standing ? " E" : ""}${person.uncertain ? " ?" : ""}`;
    ctx.lineWidth = 3; ctx.strokeStyle = "rgba(0,0,0,0.75)"; ctx.fillStyle = "#fff";
    ctx.strokeText(tag, x + 8, y - 7); ctx.fillText(tag, x + 8, y - 7);
  }
  updatePanel(ghosts.length);
}

function updatePanel(ghostCount) {
  const gt = state.gt;
  $("view-title").textContent = state.view;
  $("view-count").textContent = pointsIn(state.view).length;
  $("ghost-count").textContent = ghostCount;
  const isDone = gt.views_done.includes(state.view);
  $("done").textContent = isDone ? "Vista conferida ✓ (desfazer: C)" : "Marcar vista como conferida (C)";
  $("done").classList.toggle("is-done", isDone);
  $("total").textContent = gt.people.filter((p) => !p.uncertain).length +
    (gt.people.some((p) => p.uncertain) ? ` (+${gt.people.filter((p) => p.uncertain).length} em dúvida)` : "");
  $("done-count").textContent = gt.views_done.length;
  $("from-yolo").textContent = gt.people.reduce(
    (n, p) => n + Object.values(p.points).filter((q) => q.source === "yolo").length, 0);
  for (const button of $("views").children) {
    const view = button.dataset.view;
    button.setAttribute("aria-current", String(view === state.view));
    button.classList.toggle("is-done", gt.views_done.includes(view));
  }
  const person = personById(state.selected);
  $("selected").hidden = !person;
  if (person) {
    $("sel-id").textContent = person.id;
    $("sel-views").textContent = "Marcada em: " +
      Object.keys(person.points).sort().map((v) => v.replace("COUNT_", "")).join(", ");
    $("sel-standing").checked = person.standing;
    $("sel-uncertain").checked = person.uncertain;
  }
}

// ---------- loading ----------

async function loadRuns() {
  state.runs = await (await fetch("/api/runs")).json();
  const select = $("run");
  select.innerHTML = "";
  for (const run of state.runs) {
    const option = document.createElement("option");
    option.value = run.run;
    option.textContent = `${run.run} · ${run.views_done}/${run.views.length}${run.started ? "" : " · novo"}`;
    select.append(option);
  }
  if (!state.runs.length) {
    $("empty").hidden = false;
    $("empty").textContent = "Nenhum ciclo com imagens COUNT_X.jpg. Passe a pasta com --images.";
    setStatus("sem ciclos");
    return;
  }
  const remembered = safeGet("annotate.run");
  select.value = state.runs.some((r) => r.run === remembered) ? remembered : state.runs[0].run;
  await loadRun(select.value);
}

async function loadRun(run) {
  clearTimeout(state.saveTimer);
  await save();
  setStatus("carregando…");
  state.data = await (await fetch(`/api/runs/${run}`)).json();
  state.gt = state.data.groundtruth;
  state.undo = []; state.selected = null; state.images = {};
  safeSet("annotate.run", run);
  const nav = $("views");
  nav.innerHTML = "";
  for (const view of state.data.views) {
    const button = document.createElement("button");
    button.type = "button";
    button.dataset.view = view;
    button.textContent = view.replace("COUNT_", "");
    button.title = view;
    button.addEventListener("click", () => showView(view));
    nav.append(button);
  }
  for (const view of state.data.views) {
    const image = new Image();
    image.onload = () => { if (view === state.view) render(); };
    image.src = `/images/${run}/${view}.jpg`;
    state.images[view] = image;
  }
  setStatus(state.data.saved ? "carregado" : (state.gt.prefill ? "novo, pré-preenchido pelo YOLO" : "novo, vazio"));
  showView(state.data.views[0]);
  if (!state.data.saved) { state.dirty = true; save(); }  // create the file right away
}

function showView(view) {
  state.view = view;
  fit();
  render();
}

function safeGet(key) { try { return localStorage.getItem(key); } catch { return null; } }
function safeSet(key, value) { try { localStorage.setItem(key, value); } catch { /* private mode */ } }

// ---------- input ----------

canvas.addEventListener("pointerdown", (event) => {
  if (!state.data) return;
  canvas.focus();
  canvas.setPointerCapture(event.pointerId);
  const point = nearest(pointsIn(state.view), event.offsetX, event.offsetY, HIT_RADIUS);
  const ghost = point ? null : nearest(ghostsIn(state.view), event.offsetX, event.offsetY, HIT_RADIUS + 3);
  state.pointer = { x: event.offsetX, y: event.offsetY, ox: state.ox, oy: state.oy, moved: false,
                    kind: point ? "point" : ghost ? "ghost" : "background", point, ghost };
  if (point) { state.selected = point.id; render(); }
});

canvas.addEventListener("pointermove", (event) => {
  const press = state.pointer;
  if (!press) return;
  const dx = event.offsetX - press.x, dy = event.offsetY - press.y;
  if (!press.moved && Math.hypot(dx, dy) < CLICK_SLOP) return;
  if (!press.moved && press.kind === "point") remember();
  press.moved = true;
  if (press.kind === "point") {
    const [x, y] = toImage(event.offsetX, event.offsetY);
    personById(press.point.id).points[state.view] = { x: round1(x), y: round1(y), source: "manual" };
    render();
  } else {
    canvas.classList.add("is-panning");
    state.ox = press.ox + dx; state.oy = press.oy + dy;
    render();
  }
});

canvas.addEventListener("pointerup", (event) => {
  const press = state.pointer;
  state.pointer = null;
  canvas.classList.remove("is-panning");
  if (!press) return;
  if (press.kind === "point") { if (press.moved) changed(); return; }
  if (press.moved) return;  // that was a pan
  if (press.kind === "ghost") return linkGhost(press.ghost);
  const [x, y] = toImage(event.offsetX, event.offsetY);
  if (insideImage([x, y])) addPoint(x, y);
});

canvas.addEventListener("wheel", (event) => {
  if (!state.data) return;
  event.preventDefault();
  const factor = Math.exp(-event.deltaY * 0.0015);
  const [x, y] = toImage(event.offsetX, event.offsetY);
  state.scale = Math.min(Math.max(state.scale * factor, 0.1), 12);
  state.ox = event.offsetX - x * state.scale;
  state.oy = event.offsetY - y * state.scale;
  render();
}, { passive: false });

document.addEventListener("keydown", (event) => {
  if (!state.data || event.target.tagName === "SELECT") return;
  const views = state.data.views, at = views.indexOf(state.view);
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "z") { event.preventDefault(); return undo(); }
  if (event.ctrlKey || event.metaKey || event.altKey) return;
  const actions = {
    ArrowRight: () => showView(views[(at + 1) % views.length]),
    ArrowLeft: () => showView(views[(at - 1 + views.length) % views.length]),
    c: toggleDone, e: () => toggleFlag("standing"), d: () => toggleFlag("uncertain"),
    u: unlinkSelected, Delete: deleteSelectedPoint, Backspace: deleteSelectedPoint,
    Escape: () => { state.selected = null; render(); },
    0: () => { fit(); render(); },
  };
  const action = actions[event.key] || actions[event.key.toLowerCase()];
  if (action) { event.preventDefault(); action(); }
});

$("run").addEventListener("change", (event) => loadRun(event.target.value));
$("done").addEventListener("click", toggleDone);
$("sel-standing").addEventListener("change", () => toggleFlag("standing"));
$("sel-uncertain").addEventListener("change", () => toggleFlag("uncertain"));
$("sel-unlink").addEventListener("click", unlinkSelected);
$("sel-delete").addEventListener("click", deleteSelectedPoint);
window.addEventListener("beforeunload", (event) => { if (state.dirty) { save(); event.preventDefault(); } });
new ResizeObserver(() => { resizeCanvas(); if (state.data) { fit(); render(); } }).observe(canvas);

resizeCanvas();
loadRuns().catch((error) => setStatus(`erro ao carregar: ${error.message}`, true));
