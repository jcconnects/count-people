// Shared by relatorio.typ and poster.typ: colors, fonts, and every table and chart.
// The numbers are read from results/*/evaluation/*.csv, the evaluator's output, so
// they never drift from it. Compile from the repo root:
//   typst compile --root . --font-path report/fonts report/relatorio.typ

// Material Design v2 roles, filled with the same palette as the slides.
#let colors = (
  primary: rgb("#5b1121"),
  primary-light: rgb("#a3404f"), // chart marks: the primary is too dark for a bar
  secondary: rgb("#eb6737"),
  accent: rgb("#f1c232"),
  text: rgb("#222733"),
  muted: rgb("#8a8a8c"), // the naive-sum bar and secondary text, >= 3:1 on white
  outline: rgb("#b1b1b2"),
  surface: rgb("#f4f4f4"),
)

// The course asks for Roboto in every text; another face only for the work's own mark.
#let body-font = "Roboto"
#let wordmark(size: 1em, fill: colors.primary) = text(
  font: "Space Grotesk", weight: "bold", size: size, fill: fill,
)[count-people\_]

// Roboto has no "→", so it is drawn: no fallback face sneaks into the text.
#let arrow = context box(width: 1em, height: 0.5em, {
  place(left + horizon, line(length: 0.75em, stroke: 0.09em + text.fill))
  place(right + horizon, polygon(fill: text.fill, (0em, -0.22em), (0.32em, 0em), (0em, 0.22em)))
})

#let todo(body) = block(
  width: 100%, inset: 8pt, radius: 2pt,
  fill: colors.accent.lighten(80%), stroke: (left: 3pt + colors.accent),
  text(size: 0.85em)[*A fazer:* #body],
)

// Where a figure still has to be drawn. Never a real photo of a meeting (LGPD).
#let placeholder(height: 4cm, body) = block(
  width: 100%, height: height, radius: 4pt,
  stroke: (paint: colors.outline, thickness: 1pt, dash: "dashed"),
  align(center + horizon, text(fill: colors.muted, body)),
)

#let methods = (
  (key: "yolo_pretune", label: "YOLO antes do ajuste"),
  (key: "yolo", label: "YOLO ajustado"),
  (key: "qwen4b_ollama", label: "Qwen3.5-4B sozinho"),
  (key: "qwen_ollama", label: "Qwen3.8-27B sozinho"),
  (key: "yolo_qwen4b_ollama", label: "YOLO + Qwen3.5-4B"),
  (key: "yolo_qwen_ollama", label: "YOLO + Qwen3.8-27B"),
)
#let views = "ABCDEFGHIJKL".clusters()

// --- data ---------------------------------------------------------------------

#let all-runs(method, split) = csv(
  "/results/" + method + "/evaluation/" + split + "_runs.csv", row-type: dictionary,
)
// Totals and MAE only count runs with all 12 views reviewed, like evaluate.py.
#let runs(method, split) = all-runs(method, split).filter(r => r.complete == "1")
#let view-rows(method, split) = csv(
  "/results/" + method + "/evaluation/" + split + "_views.csv", row-type: dictionary,
)

#let mean(xs) = xs.sum() / xs.len()
#let mae(method, split, column: "error") = mean(
  runs(method, split).map(r => calc.abs(float(r.at(column)))),
)
// F1 over the summed hits, misses and false positives: of one view, or of all 12.
#let f1(method, split, view: none) = {
  let rows = view-rows(method, split).filter(r => view == none or r.view == "COUNT_" + view)
  let hits = rows.map(r => int(r.hits)).sum()
  let wrong = rows.map(r => int(r.misses) + int(r.false_positives)).sum()
  2 * hits / (2 * hits + wrong)
}
// Mean seconds per full meeting cycle (dev + test), as in docs/experimentos.md.
#let seconds(method) = mean((runs(method, "dev") + runs(method, "test")).map(r => float(r.seconds)))

// --- formatting ---------------------------------------------------------------

// Decimal comma with fixed digits: 5.5 -> "5,5", 0.9 -> "0,90".
#let fmt(x, digits: 1) = {
  let r = calc.round(x, digits: digits)
  let parts = str(calc.abs(r)).split(".")
  let frac = (parts.at(1, default: "") + "0" * digits).slice(0, digits)
  (if r < 0 { "−" } else { "" }) + parts.at(0) + (if digits > 0 { "," + frac } else { "" })
}
#let signed(n) = if n > 0 { "+" + str(n) } else if n < 0 { "−" + str(-n) } else { "0" }
#let clock(run) = run.slice(9, 11) + "h" + run.slice(11, 13) // 20261022_202745 -> 20h27
#let day(run) = run.slice(6, 8) + "/" + run.slice(4, 6)
#let pair(rows, column) = rows.map(r => r.at(column)).join(" / ")

// --- tables -------------------------------------------------------------------

// Every cycle with ground truth, from the evaluator's run lists.
#let data-table() = {
  let use = (dev: "Desenvolvimento", test: "Teste", empty: "Sala quase vazia")
  table(
    columns: 5,
    align: (left, left, left, left, right),
    [Ciclo], [Uso], [Vistas], [Anotador], [Pessoas],
    ..("dev", "test", "empty")
      .map(split => all-runs("yolo", split).map(r => (
        day(r.run) + " " + clock(r.run), use.at(split), r.views_reviewed, r.annotator,
        if r.groundtruth_people == "" { "–" } else { r.groundtruth_people },
      )))
      .flatten(),
  )
}

// Total error per cycle and per-person outcomes; F1 and cost only on the test split.
#let results-table(split, full: false) = {
  let cycles = runs("yolo", split)
  let header = ([Método],) + cycles.map(r => [Erro #clock(r.run)]) + (
    [MAE], [Não contadas], [Contadas 2+ vezes], [Falsos positivos],
  ) + (if full { ([F1 por imagem], [s por ciclo]) } else { () })
  let naive = (
    ([Soma das vistas, sem deduplicar],)
      + cycles.map(r => signed(int(r.naive_error)))
      + (fmt(mae("yolo", split, column: "naive_error")),)
      + ([–],) * (header.len() - cycles.len() - 2)
  )
  let rows = methods.map(m => {
    let rs = runs(m.key, split)
    (m.label,) + rs.map(r => signed(int(r.error))) + (
      fmt(mae(m.key, split)), pair(rs, "counted_0"), pair(rs, "counted_2plus"),
      pair(rs, "counted_false_positives"),
    ) + (if full { (fmt(f1(m.key, split), digits: 2), fmt(seconds(m.key), digits: 0)) } else { () })
  })
  table(
    columns: (auto,) + (1fr,) * (header.len() - 1),
    align: (x, y) => if x == 0 { left } else { right },
    ..header, ..naive, ..rows.flatten(),
  )
}

// Predicted people in the near-empty room, with the ground truth in each header.
#let empty-table() = {
  let cycles = runs("yolo", "empty")
  table(
    columns: cycles.len() + 2,
    align: (x, y) => if x == 0 { left } else { right },
    [Método], ..cycles.map(r => [#clock(r.run) (#r.groundtruth_people)]), [MAE],
    ..methods.map(m => (m.label,) + runs(m.key, "empty").map(r => r.predicted) + (fmt(mae(m.key, "empty")),)).flatten(),
  )
}

// --- charts -------------------------------------------------------------------

// Test MAE per method as horizontal bars: one color for the methods, gray for the
// naive sum (a reference, not a method). Only the extremes and the reference carry a
// value; the results table next to the chart has every number.
#let mae-chart(bar: 1.1em) = {
  let items = (
    (label: "Soma das vistas, sem deduplicar", value: mae("yolo", "test", column: "naive_error"), fill: colors.muted),
  ) + methods.map(m => (label: m.label, value: mae(m.key, "test"), fill: colors.primary-light))
  let values = items.map(i => i.value)
  let highest = calc.max(..values)
  let scale = highest * 1.12 // room for the value after the longest bar
  let ticks = range(0, int(highest) + 1, step: 20)
  let labeled = (calc.min(..values), highest, items.first().value)
  grid(
    columns: (auto, 1fr),
    align: (x, y) => if x == 0 { right + horizon } else { left + horizon }, // bars start at the axis
    column-gutter: 0.8em,
    row-gutter: 2pt, // the gap between adjacent bars
    ..items
      .map(i => (
        align(right + horizon, text(size: 0.9em, i.label)),
        stack(
          dir: ltr, spacing: 0.4em,
          rect(width: i.value / scale * 100%, height: bar, fill: i.fill, radius: (right: 3pt)),
          box(height: bar, align(horizon, text(size: 0.9em, if i.value in labeled { fmt(i.value) }))),
        ),
      ))
      .flatten(),
    [],
    box(width: 100%, height: 1.4em, {
      place(top + left, line(length: 100%, stroke: 0.5pt + colors.outline))
      for t in ticks {
        place(top + left, dx: t / scale * 100%, dy: 0.25em, text(size: 0.75em, fill: colors.muted, str(t)))
      }
    }),
  )
}

// F1 per view as a one-hue heatmap, white at 0.5 or less, primary at 1.0. The value
// is printed in every cell because a printed page has no tooltip to carry it.
#let f1-heatmap(keys: methods.map(m => m.key), split: "test") = {
  let low = 0.5
  let cell(v) = {
    let t = calc.clamp((v - low) / (1 - low), 0, 1)
    table.cell(
      fill: color.mix((colors.primary, t * 100%), (white, (1 - t) * 100%)),
      text(fill: if t > 0.55 { white } else { colors.text }, fmt(v, digits: 2)),
    )
  }
  let label = methods.map(m => (m.key, m.label)).to-dict()
  table(
    columns: (auto,) + (1fr,) * views.len(),
    align: (x, y) => if x == 0 { left } else { center },
    stroke: 1pt + white,
    [Método], ..views,
    ..keys.map(k => (label.at(k),) + views.map(v => cell(f1(k, split, view: v)))).flatten(),
  )
  stack(
    dir: ltr, spacing: 0.5em,
    text(size: 0.75em, fill: colors.muted)[F1 ≤ 0,5],
    rect(width: 6em, height: 0.8em, fill: gradient.linear(white, colors.primary), stroke: 0.5pt + colors.outline),
    text(size: 0.75em, fill: colors.muted)[1,0],
  )
}
