// Pôster A1 em duas colunas. Gerar, da raiz do repositório:
//   typst compile --root . --font-path report/fonts report/poster.typ
// Roteiro: seção "Roteiro do pôster" de docs/experimentos.md. Números só dos ciclos de teste.
#import "common.typ": *

#let band = 142mm
#set document(title: "Contando pessoas num auditório com uma câmera PTZ")
#set page(
  paper: "a1",
  margin: (x: 25mm, top: 22mm, bottom: 22mm),
  background: place(top + left, rect(width: 100%, height: band, fill: colors.primary)),
  // In the bottom margin, so the cards get the whole page above it.
  footer: align(center, text(size: 19pt, fill: colors.muted, font: body-font)[
    Código, gabarito e detecções: #text(fill: colors.primary, weight: "bold")[github.com/jcconnects/count-people] · As imagens das reuniões não são publicadas (LGPD).
  ]),
  footer-descent: 6mm,
)
#set text(font: body-font, size: 22pt, lang: "pt", region: "br", fill: colors.text)
#set par(leading: 0.55em, spacing: 0.85em)
#set list(marker: text(fill: colors.secondary)[•], spacing: 0.7em)
#show table: set text(size: 17pt)
#set table(stroke: (x, y) => (bottom: 1pt + colors.outline), inset: (x: 8pt, y: 7pt))
#show table.cell.where(y: 0): set text(weight: "bold")

// Material outlined card: flat, like the rest of the palette.
#let card(title, body) = block(
  width: 100%, breakable: false, inset: (x: 10mm, y: 8mm), radius: 4mm, spacing: 7mm,
  stroke: 2pt + colors.outline,
)[
  #text(size: 34pt, weight: "bold", fill: colors.primary, title)
  #v(2mm)
  #body
]
#let chip(body, fill: colors.accent, ink: colors.text) = box(
  fill: fill, radius: 999pt, inset: (x: 0.7em, y: 0.35em), outset: (y: 0.1em),
  text(size: 20pt, weight: "bold", fill: ink, body),
)
#let flow-box(body) = box(
  width: 100%, inset: 8pt, radius: 3mm, fill: colors.surface,
  align(center, text(size: 17pt, weight: "bold", body)),
)

// --- cabeçalho (sobre a faixa) ------------------------------------------------

#block(height: band - 22mm - 10mm, width: 100%)[
  #wordmark(size: 46pt, fill: colors.accent)
  #v(4mm)
  #text(size: 56pt, weight: "bold", fill: white)[Contando pessoas num auditório com uma câmera PTZ]
  #v(2mm)
  #text(size: 28pt, fill: colors.surface)[YOLO, modelos multimodais e homografias entre as vistas]
  #v(1fr)
  #text(size: 22pt, fill: white)[
    Anderson Simioni Assunção · Francisco Bortolanza · João Pedro Schmidt Cordeiro · Leonardo Fonseca Franchini \
    Visão Computacional · INE410159 · UFSC · 2026.2
  ]
]
#v(16mm)

// The columns run down to the footer, and the flexible gaps between the cards share what is
// left, so both end at the same line. A fr row would not do: it overshoots the page here.
// The right column has less to say: its cards keep the left column's gap and leave the rest
// at the bottom, instead of spreading out.
#let gap-right = 3.2mm
#let columns-height = 841mm - 2 * 22mm - (band - 22mm - 10mm) - 16mm - 20mm
#grid(columns: (1fr, 1fr), rows: (columns-height,), column-gutter: 14mm, [

  #card[O problema][
    Quantas pessoas há no auditório durante uma reunião? A câmera PTZ que já filma os eventos passa por 12 vistas fixas, e a mesma pessoa aparece em várias delas: somar as vistas conta gente demais.

    #v(3mm)
    #chip[12 vistas] #h(4mm) #chip[\~125 pessoas por reunião]

    #v(5mm)
    #if photos [
      #view-mosaic(columns: 4, gutter: 2.5mm, tag-size: 15pt, ring: 1.6mm)
      #v(2mm)
      #text(size: 17pt, fill: colors.muted)[Rostos borrados. Com contorno: as 5 vistas amplas; sem: os 7 close-ups.]
    ] else [
      #view-strip(size: 18pt)
      #v(2mm)
      #text(size: 17pt, fill: colors.muted)[Preenchidas: vistas amplas. Contornadas: close-ups.]
    ]
  ]

  #v(1fr)

  #card[A ideia][
    A câmera só gira e dá zoom em torno do próprio centro óptico. Então um ponto de uma vista vai para a outra por uma homografia, em qualquer profundidade:

    $ H_(A -> B) = K_B dot R_(A -> B) dot K_A^(-1) $

    Estimada das próprias imagens, sem medir a câmera: pontos SIFT casados entre vistas e RANSAC, somando 7 ciclos para que o fundo vença quem se mexeu. Os 15 pares diretos têm erro mediano de 1,3 a 2,0 px.
    #v(3mm)
    // The same person (orange) in a wide view and in a close-up; H carries one to the other.
    #let head(radius, hot) = circle(radius: radius, fill: if hot { colors.secondary } else { colors.outline })
    #let view-sketch(name, columns, rows, radius, hot) = block(
      width: 100%, height: 40mm, radius: 4pt, fill: colors.surface, inset: 3mm,
    )[
      #set block(spacing: 2mm) // the paragraph gap would push the heads out of the box
      #text(size: 16pt, weight: "bold", fill: colors.primary, name)
      #align(center + horizon, grid(
        columns: columns, gutter: radius * 1.3,
        ..range(columns * rows).map(i => head(radius, i == hot)),
      ))
    ]
    #grid(
      columns: (1fr, 22mm, 1fr), align: horizon,
      view-sketch([Vista A · ampla], 10, 3, 2.2mm, 16),
      align(center, text(fill: colors.secondary, weight: "bold")[
        #text(size: 26pt)[H] \ #text(size: 34pt, arrow)
      ]),
      view-sketch([Vista B · close-up], 4, 2, 5mm, 1),
    )
    #v(1mm)
    #text(size: 17pt, fill: colors.muted)[O mesmo ombro, projetado de uma vista na outra, cai a 4–6 px dele mesmo.]
  ]

  #v(1fr)

  #card[O pipeline][
    #pipeline-figure()
    #v(4mm)
    Só a detecção muda: *YOLO*, *multimodal* (Qwen, 4B e 27B) ou *YOLO + multimodal*, que confere cada recorte do YOLO.
  ]


  #v(1fr)

  #card[O gabarito][
    Rotulador próprio: um ponto por cabeça em cada vista, ligado entre as vistas pela mesma homografia. Rotulado do zero, sem as saídas dos métodos na tela.

    #v(3mm)
    #chip[8 ciclos de 12 vistas] #h(4mm) #chip[2 desenvolvimento · 6 teste]
    #v(4mm)
    #if photos {
      annotator-strip(caption-size: 15pt, captions: annotator-steps-short)
    } else {
      set text(size: 16pt)
      annotator-sketch(height: 50mm)
    }
  ]




], [

  #card[Resultados no teste][
    Seis ciclos de teste, de três dias e com 1 a 125 pessoas, rodados uma única vez, com tudo escolhido antes no desenvolvimento.

    #v(3mm)
    #mae-chart(bar: 1.6em, label-all: true)
    #v(2mm)
    #text(size: 17pt, fill: colors.muted)[Erro médio no total de pessoas (MAE).]

    #v(4mm)
    #chip[deduplicação: #fmt(mae("yolo", "test", column: "naive_error")) #arrow #fmt(mae("yolo", "test"))]
    #h(4mm)
    #chip(fill: colors.primary, ink: white)[melhor: YOLO + Qwen3.5-4B, #fmt(mae("yolo_qwen4b_ollama", "test"))]

    #v(5mm)
    #show table: set text(size: 19pt)
    #table(
      columns: (1fr, auto, auto),
      align: (x, y) => if x == 0 { left } else { right },
      [Método], [MAE], [F1 por imagem],
      ..methods.map(m => (m.label, fmt(mae(m.key, "test")), fmt(f1(m.key, "test"), digits: 2))).flatten(),
    )
  ]

  #v(gap-right)

  #card[Onde cada um erra][
    #set text(size: 19pt)
    #f1-heatmap()
    #set text(size: 22pt)
    #v(3mm)
    - O Qwen3.8-27B sozinho não vê ninguém no close-up G e quase ninguém no F.
    - O ajuste do YOLO resolveu caixas repetidas e pedaços de gente nos close-ups: G passou de #fmt(f1("yolo_pretune", "test", view: "G"), digits: 2) para #fmt(f1("yolo", "test", view: "G"), digits: 2).
    - Às 20h32, com 28 pessoas em pé, os métodos com YOLO deixam de contar 20 a 22 pessoas.
  ]

  #v(gap-right)

  #card[Conclusões e limitações][
    - A deduplicação entre vistas é o que mais pesa.
    - O YOLO ajustado é o melhor custo-benefício.
    - O multimodal sozinho perde para o YOLO, mesmo com 27B.
    - YOLO + multimodal empata com o YOLO: o que sobra são partes de gente de verdade.
    - O erro que sobra é gente em pé.
    #v(2mm)
    #text(fill: colors.muted)[Faltam ciclos rotulados: só 2 de desenvolvimento e 6 de teste, com um anotador por ciclo.]
  ]
])
