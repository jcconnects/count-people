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
// The head's vertices start at 0, so its frame is the triangle itself and centers on the line.
#let arrow = context box(width: 1em, height: 0.5em, {
  place(left + horizon, line(length: 0.75em, stroke: 0.09em + text.fill))
  place(right + horizon, polygon(fill: text.fill, (0em, 0em), (0.32em, 0.22em), (0em, 0.44em)))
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

// --- figures ------------------------------------------------------------------

// Real photos: the 12 views and the annotator, faces blurred and checked by the team.
// They live in docs/imgs/ (out of git, LGPD), so they only enter with
//   typst compile --root . --font-path report/fonts --input photos=1 report/poster.typ
// Without the flag, the drawings below take their place and anyone can compile.
#let photos = sys.inputs.at("photos", default: "0") == "1"
#let photo-dir = sys.inputs.at("photo-dir", default: "/docs/imgs/entrega/") // with --input photo-dir=... for a test set

// The 12 views in capture order, each tagged with its letter; wide views tagged in primary.
#let view-mosaic(columns: 4, gutter: 2pt, tag-size: 0.8em, ring: 0.6mm) = grid(
  columns: (1fr,) * columns, gutter: gutter,
  ..views.map(v => {
    let wide = v in ("A", "I", "J", "K", "L")
    // Wide views: a ring and tag in the theme's primary, the header's red.
    layout(size => {
      let height = size.width * 9 / 16 // the views are 1920 x 1080
      box(width: size.width, height: height, {
        image(photo-dir + "vista-anonimizada/COUNT_" + v + ".jpg", width: 100%, height: 100%)
        // Drawn over the photo, inside its edge, so the whole ring shows.
        if wide {
          place(top + left, rect(width: size.width, height: height, stroke: (thickness: ring, paint: colors.primary, join: "miter")))
        }
        place(top + left, dx: 0.3em + (if wide { ring } else { 0pt }), dy: 0.3em + (if wide { ring } else { 0pt }), box(
          fill: if wide { colors.primary } else { white }, radius: 0.2em, inset: (x: 0.35em, y: 0.2em),
          text(size: tag-size, weight: "bold", fill: if wide { white } else { colors.primary }, v),
        ))
      })
    })
  }),
)

// The 12 views as tags, when the photos are not available.
#let view-strip(size: 1em) = grid(
  columns: (1fr,) * 12, column-gutter: 0.2em,
  ..views.map(v => {
    let wide = v in ("A", "I", "J", "K", "L")
    box(
      width: 100%, inset: (y: 0.35em), radius: 999pt,
      fill: if wide { colors.primary-light } else { white },
      stroke: 0.09em + colors.primary-light,
      align(center, text(size: size, weight: "bold", fill: if wide { white } else { colors.primary-light }, v)),
    )
  }),
)

// Four screenshots of the annotator, in the order an annotator works: mark the heads in a view,
// see them projected as ghosts in the next one, link a ghost to the same person, and the run total.
#let annotator-steps = (
  [Numa vista, um ponto na cabeça de cada pessoa.],
  [Na vista seguinte, quem já foi marcado aparece como fantasma, projetado pela homografia.],
  [Um clique no fantasma liga o ponto à mesma pessoa, com o mesmo número de (1).],
  [Outra vista com várias pessoas ligadas, e o total do ciclo com todas as vistas conferidas.],
)
#let annotator-shot(n) = block(radius: 3pt, clip: true, stroke: 0.5pt + colors.outline,
  image(photo-dir + "rotulagem-anonimizada/" + str(n) + ".jpg", width: 100%))
// A numbered tag, as in the captions, so each shot and its caption read as one step.
#let step-tag(n, size: 0.8em) = box(fill: colors.primary, radius: 999pt, inset: (x: 0.45em, y: 0.2em),
  text(size: size, weight: "bold", fill: white, str(n)))
#let annotator-steps-short = ([Marcar cabeças], [Fantasmas pela H], [Ligar à pessoa], [Total do ciclo])
#let annotator-strip(columns: 4, gutter: 3mm, caption-size: 0.75em, captions: annotator-steps) = grid(
  columns: (1fr,) * columns, column-gutter: gutter, row-gutter: gutter,
  ..range(1, 5).map(n => stack(spacing: 0.4em,
    annotator-shot(n),
    text(size: caption-size)[#step-tag(n, size: 1em) #captions.at(n - 1)],
  )),
)

// The annotator redrawn without a photo (LGPD): rows of chairs, the heads marked in
// this view and the ghost of a person already marked in another view. Sized in em,
// so the same drawing works at the report's 11pt and the poster's 22pt.
#let annotator-sketch(height: 5cm) = {
  let mark = circle(radius: 0.38em, fill: colors.primary-light)
  let ghost = circle(radius: 0.38em, stroke: (paint: colors.secondary, thickness: 0.14em, dash: "dashed"))
  let chair = rect(width: 0.7em, height: 0.5em, radius: 0.12em, stroke: 0.08em + colors.outline)
  let inline(shape) = box(baseline: 0.1em, scale(80%, reflow: true, shape))
  // x: head marked here, g: ghost projected from another view, .: empty chair.
  let rows = ("xx.xxgx.xx", "x.xxx.xxgx", ".xxx.xx.xx", "xx.x.xxx.x")
  let checkbox(label) = [#box(baseline: 0.1em, rect(width: 0.75em, height: 0.75em, radius: 0.1em, stroke: 0.08em + colors.text)) #label]
  block(width: 100%, radius: 4pt, stroke: 1pt + colors.outline, clip: true, {
    block(width: 100%, fill: colors.primary, inset: (x: 0.8em, y: 0.5em), spacing: 0pt, text(
      size: 0.8em, fill: white,
    )[*Rotulador* · 22/10 20h01 · COUNT_D #h(1fr) 3 de 12 vistas conferidas])
    grid(
      columns: (1fr, 10em),
      block(width: 100%, height: height, fill: colors.surface, inset: 1em, spacing: 0pt, align(
        center + horizon,
        grid(
          columns: 10, column-gutter: 1.1em, row-gutter: 0.9em, align: center + bottom,
          ..rows.map(r => r.clusters().map(c => if c == "x" { mark } else if c == "g" { ghost } else { chair })).flatten(),
        ),
      )),
      block(width: 100%, height: height, inset: 0.8em, spacing: 0pt, text(size: 0.8em)[
        *Pessoa 47* \
        #text(fill: colors.muted)[pontos em D, A e I]
        #v(0.4em)
        #checkbox[em pé] \
        #checkbox[dúvida]
        #v(1fr)
        #box(width: 100%, inset: 0.4em, radius: 0.3em, fill: colors.primary, align(center, text(fill: white)[*Vista conferida*]))
      ]),
    )
  })
  v(0.3em)
  text(size: 0.8em, fill: colors.muted)[
    #box[#inline(mark) cabeça marcada nesta vista] #h(1em)
    #box[#inline(ghost) fantasma: pessoa marcada em outra vista, projetada pela homografia] #h(1em)
    #box[#inline(chair) cadeira vazia]
  ]
}

// The pipeline as five stages, each a round icon drawn here (Roboto has no icons), with the
// detection stage, the one the experiments swap, in the primary. Sized in em, like the sketches.
#let stage-icon(kind) = {
  let w = 0.07em + white
  let drawing = if kind == "images" {
    grid(columns: 2, gutter: 0.1em, ..range(4).map(_ => rect(width: 0.48em, height: 0.32em, radius: 0.05em, stroke: w)))
  } else if kind == "detect" {
    box(width: 0.95em, height: 1.05em, stroke: (paint: white, thickness: 0.06em, dash: "densely-dashed"), {
      place(center + top, dy: 0.15em, circle(radius: 0.15em, fill: white))
      place(center + bottom, dy: -0.08em, rect(width: 0.55em, height: 0.4em, radius: (top: 0.2em), fill: white))
    })
  } else if kind == "csv" {
    box(width: 0.85em, height: 1.05em, stroke: w, radius: 0.06em, inset: (x: 0.14em, y: 0.18em),
      stack(spacing: 0.16em, ..range(4).map(_ => line(length: 100%, stroke: w))))
  } else if kind == "dedup" {
    box(width: 1.2em, height: 0.8em, {
      place(left + horizon, circle(radius: 0.38em, stroke: w))
      place(right + horizon, circle(radius: 0.38em, stroke: w))
    })
  } else {
    text(size: 1.15em, weight: "bold", fill: white)[Σ]
  }
  drawing
}

#let pipeline-figure(stages: (
  (kind: "images", title: [12 imagens], note: [uma por vista]),
  (kind: "detect", title: [detecção], note: [3 experimentos], hot: true),
  (kind: "csv", title: [detections.csv], note: [caixa e âncora]),
  (kind: "dedup", title: [deduplicação], note: [homografias]),
  (kind: "total", title: [total], note: [sem repetir]),
)) = {
  let disc(s) = box(width: 2.4em, height: 2.4em, {
    place(center + horizon, circle(radius: 1.2em, fill: if s.at("hot", default: false) { colors.primary } else { colors.primary-light }))
    place(center + horizon, stage-icon(s.kind))
  })
  let gap = text(fill: colors.secondary, size: 1.3em, arrow)
  grid(
    columns: (1fr, auto) * (stages.len() - 1) + (1fr,),
    column-gutter: 0.3em, row-gutter: 0.4em, align: center + horizon,
    ..stages.enumerate().map(((i, s)) => (disc(s),) + (if i < stages.len() - 1 { (gap,) } else { () })).flatten(),
    ..stages.enumerate().map(((i, s)) => (
      align(center + top, stack(spacing: 0.3em,
        text(size: 0.8em, weight: "bold", fill: if s.at("hot", default: false) { colors.primary } else { colors.text }, s.title),
        text(size: 0.62em, fill: colors.muted, s.note),
      )),
    ) + (if i < stages.len() - 1 { ([],) } else { () })).flatten(),
  )
}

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
// Mean seconds per full cycle over the 4 cycles of 22/10, as in docs/experimentos.md. The 26/11
// test cycle was timed on other machines, and the YOLO + Qwen runs there shared the CPU.
#let seconds(method) = mean((runs(method, "dev") + runs(method, "test"))
  .filter(r => r.run.starts-with("20261022")).map(r => float(r.seconds)))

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
  let use = (dev: "Desenvolvimento", test: "Teste")
  table(
    columns: 5,
    align: (left, left, left, left, right),
    [Ciclo], [Uso], [Vistas], [Anotador], [Pessoas],
    ..("dev", "test")
      .map(split => all-runs("yolo", split).map(r => (
        day(r.run) + " " + clock(r.run), use.at(split), r.views_reviewed, r.annotator,
        if r.groundtruth_people == "" { "–" } else { r.groundtruth_people },
      )))
      .flatten(),
  )
}

// Total error per cycle and per-person outcomes; F1 and cost only on the test split.
// One cycle of a split by its name prefix ("20261022_2032"), since the list order is by date.
#let cycle(method, split, prefix) = runs(method, split).find(r => r.run.starts-with(prefix))
// A per-person column summed over the complete cycles of a split.
#let total(method, split, column) = runs(method, split).map(r => int(r.at(column))).sum()

// Up to 3 cycles: one error column per cycle and the per-person columns as "a / b / c".
// More cycles than that do not fit a page, so the table keeps the MAE and sums the per-person
// columns; cycle-errors-table() then gives the error of every cycle.
#let results-table(split, full: false) = {
  let cycles = runs("yolo", split)
  let per-cycle = cycles.len() <= 3
  let cell(rs, column) = if per-cycle { pair(rs, column) } else { str(rs.map(r => int(r.at(column))).sum()) }
  let header = ([Método],) + (if per-cycle { cycles.map(r => [Erro #clock(r.run)]) } else { () }) + (
    [MAE], [Não contadas], [Contadas 2+ vezes], [Falsos positivos],
  ) + (if full { ([F1 por imagem], [s por ciclo]) } else { () })
  let errors = if per-cycle { cycles.len() } else { 0 }
  let naive = (
    ([Soma das vistas, sem deduplicar],)
      + (if per-cycle { cycles.map(r => signed(int(r.naive_error))) } else { () })
      + (fmt(mae("yolo", split, column: "naive_error")),)
      + ([–],) * (header.len() - errors - 2)
  )
  let rows = methods.map(m => {
    let rs = runs(m.key, split)
    (m.label,) + (if per-cycle { rs.map(r => signed(int(r.error))) } else { () }) + (
      fmt(mae(m.key, split)), cell(rs, "counted_0"), cell(rs, "counted_2plus"),
      cell(rs, "counted_false_positives"),
    ) + (if full { (fmt(f1(m.key, split), digits: 2), fmt(seconds(m.key), digits: 0)) } else { () })
  })
  table(
    columns: (auto,) + (1fr,) * (header.len() - 1),
    align: (x, y) => if x == 0 { left } else { right },
    ..header, ..naive, ..rows.flatten(),
  )
}

// Error of every method in every complete cycle of a split: cycles as rows, so it fits a page.
#let cycle-errors-table(split) = {
  let short = (
    yolo_pretune: [YOLO antes], yolo: [YOLO], qwen4b_ollama: [Qwen 4B], qwen_ollama: [Qwen 27B],
    yolo_qwen4b_ollama: [YOLO + Qwen 4B], yolo_qwen_ollama: [YOLO + Qwen 27B],
  )
  table(
    columns: (auto, auto) + (1fr,) * (methods.len() + 1),
    align: (x, y) => if x < 1 { left } else { right },
    [Ciclo], [Pessoas], [Soma], ..methods.map(m => short.at(m.key)),
    ..runs("yolo", split).map(r => (
      day(r.run) + " " + clock(r.run), r.groundtruth_people, signed(int(r.naive_error)),
      ..methods.map(m => signed(int(cycle(m.key, split, r.run).error))),
    )).flatten(),
  )
}


// --- charts -------------------------------------------------------------------

// Test MAE per method as horizontal bars: one color for the methods, gray for the
// naive sum (a reference, not a method). Only the extremes and the reference carry a
// value; the results table next to the chart has every number.
#let mae-chart(bar: 1.1em, label-all: false) = {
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
          box(height: bar, align(horizon, text(size: 0.9em, if label-all or i.value in labeled { fmt(i.value) }))),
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

// People counted along the 26/11 meeting, which has no ground truth: one line per method.
// Two hues validated for color-vision deficiency (primary-light, secondary), plus filled vs
// hollow markers, so identity never rests on color alone. The peak of each line is labeled.
#let occupancy-series() = {
  let pick(path, column) = csv(path, row-type: dictionary)
    .filter(r => r.run.starts-with("20261126"))
    .map(r => (int(r.run.slice(9, 11)) * 60 + int(r.run.slice(11, 13)), int(r.at(column))))
  (
    (label: "YOLO ajustado", color: colors.primary-light, filled: true,
      points: pick("/results/yolo/room_counts.csv", "people")),
    (label: "YOLO + Qwen3.5-4B", color: colors.secondary, filled: false,
      points: pick("/results/yolo_qwen4b_ollama/totals.csv", "people")),
  ).filter(s => s.points.len() > 0)
}

#let occupancy-chart(height: 5.5cm) = {
  let series = occupancy-series()
  let (t0, t1) = (19 * 60, 20 * 60 + 40)
  let ymax = 120
  let marker(s) = circle(
    radius: 0.28em, fill: if s.filled { s.color } else { white }, stroke: 0.12em + s.color,
  )
  // Legend above the plot: a line sample with its marker, then the name in text ink.
  stack(dir: ltr, spacing: 1.5em, ..series.map(s => box(baseline: 0.15em, stack(
    dir: ltr, spacing: 0.4em,
    box(width: 1.6em, height: 0.8em, {
      place(left + horizon, line(length: 100%, stroke: 0.12em + s.color))
      place(center + horizon, marker(s))
    }),
    text(size: 0.85em, s.label),
  ))))
  v(0.4em)
  layout(size => {
    let gutter = 2.2em
    let w = size.width - gutter
    let x(t) = gutter + w * (t - t0) / (t1 - t0)
    let y(n) = height * (1 - n / ymax)
    box(width: size.width, height: height + 1.6em, {
      for n in range(0, ymax + 1, step: 40) {
        place(top + left, dy: y(n), line(start: (gutter, 0pt), end: (size.width, 0pt),
          stroke: if n == 0 { 0.6pt + colors.outline } else { 0.4pt + colors.surface.darken(8%) }))
        place(top + left, dy: y(n) - 0.45em, box(width: gutter - 0.4em, align(right,
          text(size: 0.75em, fill: colors.muted, str(n)))))
      }
      for t in range(t0, t1 + 1, step: 30) {
        place(top + left, dx: x(t) - 1.5em, dy: height + 0.4em, box(width: 3em, align(center,
          text(size: 0.75em, fill: colors.muted, str(calc.quo(t, 60)) + "h" + (if calc.rem(t, 60) == 0 { "00" } else { "30" })))))
      }
      for s in series {
        let pts = s.points.map(((t, n)) => (x(t), y(n)))
        for i in range(pts.len() - 1) {
          place(top + left, line(start: pts.at(i), end: pts.at(i + 1), stroke: 0.12em + s.color))
        }
        for p in pts { place(top + left, dx: p.at(0) - 0.28em, dy: p.at(1) - 0.28em, marker(s)) }
      }
      // Peak values, above the line that is higher there and below the other one.
      let peaks = series.map(s => s.points.fold(s.points.first(), (a, b) => if b.at(1) > a.at(1) { b } else { a }))
      for (i, (t, n)) in peaks.enumerate() {
        let higher = peaks.all(p => p.at(1) <= n)
        place(top + left, dx: x(t) - 1.5em, dy: if higher { y(n) - 1.4em } else { y(n) + 0.5em },
          box(width: 3em, align(center, text(size: 0.75em, weight: "bold", str(n)))))
      }
    })
  })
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
