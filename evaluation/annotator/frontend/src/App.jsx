// Gold-standard labeler: pick an annotator and a run, then mark one head point per person in each view.
// The same person in several views is one entry; ghosts show where labeled people should appear here.
import { useCallback, useEffect, useMemo, useReducer, useRef, useState } from "react";
import { fetchConfig, fetchLabels, fetchRuns, imageUrl, saveLabels } from "./api.js";
import {
  addPoint, ghostsIn, mergePeople, movePoint, nearestGhost, removePerson, removePoint, summary, toggleFlag,
  unlinkPoint,
} from "./labels.js";
import Stage from "./Stage.jsx";

const AUTOSAVE_DELAY_MS = 700;
const HISTORY_LIMIT = 200;
const TOAST_MS = 2500;
const ANNOTATOR_KEY = "annotator";
const ANNOTATOR_NAME = /^[a-z0-9][a-z0-9_-]{0,31}$/;

const TEXT = {
  title: "Rotulador de pessoas",
  annotator: "Anotador",
  annotatorHint: "minúsculas, números, - ou _",
  run: "Ciclo",
  views: "Vistas",
  viewDone: "Vista conferida",
  markDone: "Marcar vista como conferida",
  person: (id) => `Pessoa ${id}`,
  noSelection: "Clique num ponto para selecionar a pessoa.",
  seenIn: "Marcada em",
  standing: "Em pé",
  uncertain: "Dúvida",
  removePoint: "Apagar ponto desta vista",
  unlink: "Desligar ponto desta vista",
  removePerson: "Apagar pessoa",
  totals: "Totais do ciclo",
  people: "Pessoas",
  singleView: "Em uma vista só",
  doneCount: "Vistas conferidas",
  saving: "Salvando…",
  saved: "Salvo",
  unsaved: "Alterações não salvas",
  saveError: (message) => `Erro ao salvar: ${message}`,
  linked: (id) => `Ligado à pessoa ${id} (U desfaz)`,
  unlinked: (id) => `Ponto virou a pessoa ${id}`,
  merged: (a, b) => `Pessoa ${b} juntada à ${a}`,
  mergeRefused: "Não dá para juntar: as duas têm ponto na mesma vista",
  mergeNeedsSelection: "Selecione uma pessoa antes de Alt+clique para juntar",
  needAnnotator: "Digite seu nome de anotador para começar.",
  loadError: (message) => `Não consegui falar com o servidor: ${message}`,
  ghosts: "Fantasmas",
  shortcuts: [
    ["Clique", "marca a cabeça (liga a um fantasma próximo)"],
    ["Arrastar ponto", "move"],
    ["Arrastar imagem / roda", "pan / zoom"],
    ["Alt+clique num ponto", "junta à pessoa selecionada"],
    ["← →", "vista anterior / seguinte"],
    ["Del", "apaga o ponto desta vista"],
    ["U", "desliga o ponto desta vista"],
    ["E / Q", "em pé / dúvida"],
    ["C", "vista conferida"],
    ["G", "mostra ou esconde fantasmas"],
    ["F", "enquadra a imagem"],
    ["Esc", "tira a seleção"],
    ["⌘/Ctrl+Z, ⇧+⌘/Ctrl+Z", "desfaz / refaz"],
  ],
};

function readStoredAnnotator() {
  try {
    return localStorage.getItem(ANNOTATOR_KEY) ?? "";
  } catch {
    return "";
  }
}

function storeAnnotator(name) {
  try {
    localStorage.setItem(ANNOTATOR_KEY, name);
  } catch {
    // private window or blocked storage: the name just is not remembered
  }
}

function runLabel(run) {
  const m = run.match(/^(\d{4})(\d{2})(\d{2})_(\d{2})(\d{2})/);
  return m ? `${m[3]}/${m[2]} ${m[4]}h${m[5]}` : run;
}

// ---------- labels with undo history ----------

const EMPTY = { people: [], viewsDone: [], past: [], future: [], revision: 0 };

function labelsReducer(state, action) {
  const current = { people: state.people, viewsDone: state.viewsDone };
  switch (action.type) {
    case "load":
      return { ...EMPTY, people: action.people, viewsDone: action.viewsDone };
    case "edit":
      return {
        people: action.people ?? state.people,
        viewsDone: action.viewsDone ?? state.viewsDone,
        past: [...state.past, current].slice(-HISTORY_LIMIT),
        future: [],
        revision: state.revision + 1,
      };
    case "undo":
      if (state.past.length === 0) return state;
      return { ...state.past.at(-1), past: state.past.slice(0, -1), future: [current, ...state.future],
               revision: state.revision + 1 };
    case "redo":
      if (state.future.length === 0) return state;
      return { ...state.future[0], past: [...state.past, current], future: state.future.slice(1),
               revision: state.revision + 1 };
    default:
      return state;
  }
}

export default function App() {
  const [config, setConfig] = useState(null);
  const [runs, setRuns] = useState([]);
  const [error, setError] = useState(null);
  const [annotatorDraft, setAnnotatorDraft] = useState(readStoredAnnotator);
  const [annotator, setAnnotator] = useState(() => (ANNOTATOR_NAME.test(readStoredAnnotator())
    ? readStoredAnnotator() : ""));
  const [run, setRun] = useState("");
  const [view, setView] = useState("");
  const [labels, dispatch] = useReducer(labelsReducer, EMPTY);
  const [loadedKey, setLoadedKey] = useState(null); // "run/annotator" whose labels are in `labels`
  const [selectedId, setSelectedId] = useState(null);
  const [showGhosts, setShowGhosts] = useState(true);
  const [fitSignal, setFitSignal] = useState(0);
  const [saveState, setSaveState] = useState({ status: "saved", message: "" });
  const [toast, setToast] = useState(null);
  const savedRevision = useRef(0);
  const latestRevision = useRef(0);
  latestRevision.current = labels.revision;

  const notify = useCallback((message) => {
    setToast({ message, at: Date.now() });
  }, []);

  useEffect(() => {
    if (!toast) return undefined;
    const timer = setTimeout(() => setToast(null), TOAST_MS);
    return () => clearTimeout(timer);
  }, [toast]);

  useEffect(() => {
    Promise.all([fetchConfig(), fetchRuns()])
      .then(([loadedConfig, loadedRuns]) => {
        setConfig(loadedConfig);
        setRuns(loadedRuns);
        const firstComplete = loadedRuns.find((r) => r.complete) ?? loadedRuns[0];
        if (firstComplete) setRun(firstComplete.run);
      })
      .catch((e) => setError(TEXT.loadError(e.message)));
  }, []);

  const runInfo = runs.find((r) => r.run === run);
  const availableViews = useMemo(() => (config && runInfo
    ? config.views.filter((v) => runInfo.views.includes(v)) : []), [config, runInfo]);

  useEffect(() => {
    if (availableViews.length && !availableViews.includes(view)) setView(availableViews[0]);
  }, [availableViews, view]);

  // ---------- load and save ----------

  const key = annotator && run ? `${run}/${annotator}` : null;

  const save = useCallback(async () => {
    if (!config || loadedKey === null || labels.revision === savedRevision.current) return;
    const [savedRun, savedAnnotator] = loadedKey.split("/");
    const revision = labels.revision;
    setSaveState({ status: "saving", message: "" });
    try {
      await saveLabels(savedRun, savedAnnotator, {
        format: 1, run: savedRun, annotator: savedAnnotator, image_size: config.image_size,
        views_done: labels.viewsDone, people: labels.people,
      });
      savedRevision.current = revision;
      // edits made while this request was in flight are saved by the next autosave
      setSaveState({ status: latestRevision.current === revision ? "saved" : "unsaved", message: "" });
    } catch (e) {
      setSaveState({ status: "error", message: e.message });
    }
  }, [config, loadedKey, labels]);

  useEffect(() => {
    if (!key || key === loadedKey) return;
    let cancelled = false;
    (async () => {
      await save(); // never drop unsaved edits of the previous run or annotator
      const [loadRun, loadAnnotator] = key.split("/");
      try {
        const data = await fetchLabels(loadRun, loadAnnotator);
        if (cancelled) return;
        dispatch({ type: "load", people: data.people, viewsDone: data.views_done });
        savedRevision.current = 0;
        setLoadedKey(key);
        setSelectedId(null);
        setSaveState({ status: "saved", message: "" });
      } catch (e) {
        if (!cancelled) setError(TEXT.loadError(e.message));
      }
    })();
    return () => { cancelled = true; };
  }, [key]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (labels.revision === savedRevision.current) return undefined;
    setSaveState((s) => (s.status === "saving" ? s : { status: "unsaved", message: "" }));
    const timer = setTimeout(save, AUTOSAVE_DELAY_MS);
    return () => clearTimeout(timer);
  }, [labels.revision, save]);

  useEffect(() => {
    const warn = (event) => {
      if (labels.revision !== savedRevision.current) event.preventDefault();
    };
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [labels.revision]);

  // ---------- edits ----------

  const ready = config && loadedKey === key && key !== null;
  const people = labels.people;
  const ghosts = useMemo(() => (ready && view
    ? ghostsIn(view, people, config.homographies, config.image_size) : []), [ready, view, people, config]);
  const selected = people.find((p) => p.id === selectedId) ?? null;

  const edit = (changes) => dispatch({ type: "edit", ...changes });

  const onAdd = (position, ghostPersonId) => {
    const link = ghostPersonId ?? nearestGhost(ghosts, position)?.personId ?? null;
    const [next, id] = addPoint(people, view, position, link);
    edit({ people: next });
    setSelectedId(id);
    if (link !== null && id === link) notify(TEXT.linked(id));
  };

  const onMerge = (personId) => {
    if (selectedId === null) return notify(TEXT.mergeNeedsSelection);
    if (personId === selectedId) return undefined;
    const next = mergePeople(people, selectedId, personId);
    if (!next) return notify(TEXT.mergeRefused);
    edit({ people: next });
    return notify(TEXT.merged(selectedId, personId));
  };

  const removeSelectedPoint = () => {
    if (!selected?.points[view]) return;
    const next = removePoint(people, selected.id, view);
    edit({ people: next });
    if (!next.some((p) => p.id === selected.id)) setSelectedId(null);
  };

  const unlinkSelected = () => {
    if (!selected?.points[view] || Object.keys(selected.points).length < 2) return;
    const [next, id] = unlinkPoint(people, selected.id, view);
    edit({ people: next });
    setSelectedId(id);
    notify(TEXT.unlinked(id));
  };

  const toggleSelectedFlag = (flag) => selected && edit({ people: toggleFlag(people, selected.id, flag) });

  const toggleDone = () => edit({
    viewsDone: labels.viewsDone.includes(view)
      ? labels.viewsDone.filter((v) => v !== view) : [...labels.viewsDone, view],
  });

  const stepView = (step) => {
    const index = availableViews.indexOf(view);
    setView(availableViews[(index + step + availableViews.length) % availableViews.length]);
  };

  // ---------- keyboard ----------

  const handlers = useRef({});
  handlers.current = { removeSelectedPoint, unlinkSelected, toggleSelectedFlag, toggleDone, stepView };

  useEffect(() => {
    const onKey = (event) => {
      if (event.target.closest("input, select, textarea")) return;
      const h = handlers.current;
      const mod = event.metaKey || event.ctrlKey;
      const k = event.key.toLowerCase();
      if (mod && k === "z") {
        dispatch({ type: event.shiftKey ? "redo" : "undo" });
      } else if (mod && k === "y") {
        dispatch({ type: "redo" });
      } else if (mod) {
        return;
      } else if (event.key === "ArrowLeft") {
        h.stepView(-1);
      } else if (event.key === "ArrowRight") {
        h.stepView(1);
      } else if (event.key === "Delete" || event.key === "Backspace") {
        h.removeSelectedPoint();
      } else if (k === "u") {
        h.unlinkSelected();
      } else if (k === "e") {
        h.toggleSelectedFlag("standing");
      } else if (k === "q") {
        h.toggleSelectedFlag("uncertain");
      } else if (k === "c") {
        h.toggleDone();
      } else if (k === "g") {
        setShowGhosts((s) => !s);
      } else if (k === "f") {
        setFitSignal((s) => s + 1);
      } else if (event.key === "Escape") {
        setSelectedId(null);
      } else {
        return;
      }
      event.preventDefault();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  // ---------- render ----------

  const commitAnnotator = () => {
    const name = annotatorDraft.trim().toLowerCase();
    setAnnotatorDraft(name);
    if (ANNOTATOR_NAME.test(name)) {
      setAnnotator(name);
      storeAnnotator(name);
    }
  };

  const totals = config ? summary(people, labels.viewsDone, availableViews) : null;
  const saveText = { saving: TEXT.saving, saved: TEXT.saved, unsaved: TEXT.unsaved,
                     error: TEXT.saveError(saveState.message) }[saveState.status];

  return (
    <div className="app">
      <aside className="sidebar">
        <header>
          <h1>{TEXT.title}</h1>
          {ready && <span className={`save ${saveState.status}`}>{saveText}</span>}
        </header>

        <label className="field">
          <span>{TEXT.annotator}</span>
          <input
            value={annotatorDraft}
            placeholder={TEXT.annotatorHint}
            onChange={(e) => setAnnotatorDraft(e.target.value)}
            onBlur={commitAnnotator}
            onKeyDown={(e) => e.key === "Enter" && e.currentTarget.blur()}
            aria-invalid={annotatorDraft !== "" && !ANNOTATOR_NAME.test(annotatorDraft.trim().toLowerCase())}
          />
        </label>

        <label className="field">
          <span>{TEXT.run}</span>
          <select value={run} onChange={(e) => setRun(e.target.value)}>
            {runs.map((r) => {
              const mine = r.labels.find((l) => l.annotator === annotator);
              return (
                <option key={r.run} value={r.run}>
                  {runLabel(r.run)}{r.complete ? "" : ` (${r.views.length} vistas)`}
                  {mine ? ` · ${mine.people} pessoas, ${mine.views_done}/${r.views.length} conferidas` : ""}
                </option>
              );
            })}
          </select>
        </label>

        {ready && (
          <>
            <section>
              <h2>{TEXT.views}</h2>
              <ul className="views">
                {config.views.map((v) => {
                  const available = availableViews.includes(v);
                  return (
                    <li key={v}>
                      <button
                        type="button"
                        className={`${v === view ? "current" : ""} ${labels.viewsDone.includes(v) ? "done" : ""}`}
                        disabled={!available}
                        onClick={() => setView(v)}
                      >
                        <span>{v.replace("COUNT_", "")}</span>
                        <span className="count">{available ? totals.perView[v] : "–"}</span>
                        {selected?.points[v] && <span className="dot" aria-label="pessoa selecionada aqui" />}
                      </button>
                    </li>
                  );
                })}
              </ul>
              <label className="check">
                <input type="checkbox" checked={labels.viewsDone.includes(view)} onChange={toggleDone} />
                {TEXT.viewDone} ({view.replace("COUNT_", "")})
              </label>
              <label className="check">
                <input type="checkbox" checked={showGhosts} onChange={() => setShowGhosts((s) => !s)} />
                {TEXT.ghosts}
              </label>
            </section>

            <section>
              {selected ? (
                <>
                  <h2>{TEXT.person(selected.id)}</h2>
                  <p className="muted">
                    {TEXT.seenIn}:{" "}
                    {Object.keys(selected.points).sort().map((v) => (
                      <button key={v} type="button" className="chip" onClick={() => setView(v)}>
                        {v.replace("COUNT_", "")}
                      </button>
                    ))}
                  </p>
                  <label className="check">
                    <input type="checkbox" checked={selected.standing}
                           onChange={() => toggleSelectedFlag("standing")} />
                    {TEXT.standing}
                  </label>
                  <label className="check">
                    <input type="checkbox" checked={selected.uncertain}
                           onChange={() => toggleSelectedFlag("uncertain")} />
                    {TEXT.uncertain}
                  </label>
                  <div className="actions">
                    <button type="button" onClick={removeSelectedPoint} disabled={!selected.points[view]}>
                      {TEXT.removePoint}
                    </button>
                    <button type="button" onClick={unlinkSelected}
                            disabled={!selected.points[view] || Object.keys(selected.points).length < 2}>
                      {TEXT.unlink}
                    </button>
                    <button type="button" className="danger" onClick={() => {
                      edit({ people: removePerson(people, selected.id) });
                      setSelectedId(null);
                    }}>
                      {TEXT.removePerson}
                    </button>
                  </div>
                </>
              ) : (
                <p className="muted">{TEXT.noSelection}</p>
              )}
            </section>

            <section>
              <h2>{TEXT.totals}</h2>
              <dl className="totals">
                <dt>{TEXT.people}</dt><dd className="big">{totals.people}</dd>
                <dt>{TEXT.standing}</dt><dd>{totals.standing}</dd>
                <dt>{TEXT.uncertain}</dt><dd>{totals.uncertain}</dd>
                <dt>{TEXT.singleView}</dt><dd>{totals.singleView}</dd>
                <dt>{TEXT.doneCount}</dt><dd>{totals.viewsDone}/{totals.views}</dd>
              </dl>
            </section>
          </>
        )}

        <section>
          <dl className="shortcuts">
            {TEXT.shortcuts.map(([keys, action]) => (
              <div key={keys}><dt>{keys}</dt><dd>{action}</dd></div>
            ))}
          </dl>
        </section>
      </aside>

      <main>
        {error && <div className="message error">{error}</div>}
        {!error && !annotator && <div className="message">{TEXT.needAnnotator}</div>}
        {ready && view && (
          <Stage
            imageUrl={imageUrl(run, view)}
            imageSize={config.image_size}
            view={view}
            people={people}
            ghosts={ghosts}
            selectedId={selectedId}
            showGhosts={showGhosts}
            fitSignal={fitSignal}
            onAdd={onAdd}
            onSelect={setSelectedId}
            onMove={(id, position) => edit({ people: movePoint(people, id, view, position) })}
            onMerge={onMerge}
          />
        )}
        {ready && view && (
          <div className="view-badge">
            {view} · {totals.perView[view]} {totals.perView[view] === 1 ? "pessoa" : "pessoas"} · zoom {config.zoom[view]}×
            {labels.viewsDone.includes(view) && " · conferida"}
          </div>
        )}
        {toast && <div className="toast" key={toast.at}>{toast.message}</div>}
      </main>
    </div>
  );
}
