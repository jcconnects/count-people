// Pôster A1 em duas colunas. Gerar, da raiz do repositório:
//   typst compile --root . --font-path report/fonts report/poster.typ
// Roteiro: seção "Roteiro do pôster" de docs/experimentos.md. Números só dos ciclos de teste.
#import "common.typ": *

#let band = 150mm
#set document(title: "Contando pessoas num auditório com uma câmera PTZ")
#set page(
  paper: "a1",
  margin: (x: 25mm, top: 22mm, bottom: 22mm),
  background: place(top + left, rect(width: 100%, height: band, fill: colors.primary)),
)
#set text(font: body-font, size: 22pt, lang: "pt", region: "br", fill: colors.text)
#set par(leading: 0.55em)
#set list(marker: text(fill: colors.secondary)[•], spacing: 0.7em)
#show table: set text(size: 17pt)
#set table(stroke: (x, y) => (bottom: 1pt + colors.outline), inset: (x: 8pt, y: 7pt))
#show table.cell.where(y: 0): set text(weight: "bold")

// Material outlined card: flat, like the rest of the palette.
#let card(title, body) = block(
  width: 100%, breakable: false, inset: 10mm, radius: 4mm, below: 9mm,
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
#v(12mm)

#grid(columns: (1fr, 1fr), column-gutter: 14mm, [

  #card[O problema][
    Quantas pessoas há no auditório durante uma reunião? A câmera PTZ que já filma os eventos passa por 12 vistas fixas, e a mesma pessoa aparece em várias delas: somar as vistas conta gente demais.

    #v(3mm)
    #chip[12 vistas] #h(4mm) #chip[\~125 pessoas por reunião]

    #v(5mm)
    #grid(
      columns: (1fr,) * 12, column-gutter: 2mm,
      ..views.map(v => {
        let wide = v in ("A", "I", "J", "K", "L")
        box(
          width: 100%, inset: (y: 8pt), radius: 999pt,
          fill: if wide { colors.primary-light } else { white },
          stroke: 2pt + colors.primary-light,
          align(center, text(size: 18pt, weight: "bold", fill: if wide { white } else { colors.primary-light }, v)),
        )
      }),
    )
    #v(2mm)
    #text(size: 17pt, fill: colors.muted)[Preenchidas: vistas amplas. Contornadas: close-ups.]
  ]

  #card[A ideia][
    A câmera só gira e dá zoom em torno do próprio centro óptico. Então um ponto de uma vista vai para a outra por uma homografia, em qualquer profundidade:

    $ H_(A -> B) = K_B dot R_(A -> B) dot K_A^(-1) $

    Estimada das próprias imagens, sem medir a câmera: pontos SIFT casados entre vistas e RANSAC, somando 7 ciclos para que o fundo vença quem se mexeu. Os 15 pares diretos têm erro mediano de 1,3 a 2,0 px.
    #v(3mm)
    // The same person (orange) in a wide view and in a close-up; H carries one to the other.
    #let head(radius, hot) = circle(radius: radius, fill: if hot { colors.secondary } else { colors.outline })
    #let view-sketch(name, columns, rows, radius, hot) = block(
      width: 100%, height: 36mm, radius: 4pt, fill: colors.surface, inset: 3mm,
    )[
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

  #card[O pipeline][
    #grid(
      columns: (1fr, auto, 1fr, auto, 1fr, auto, 1fr, auto, 1fr),
      column-gutter: 3mm, align: horizon,
      flow-box[12 imagens], text(fill: colors.secondary, arrow),
      flow-box[detecção], text(fill: colors.secondary, arrow),
      flow-box[detections .csv], text(fill: colors.secondary, arrow),
      flow-box[dedupli­cação], text(fill: colors.secondary, arrow),
      flow-box[total],
    )
    #v(4mm)
    Três experimentos trocam só a detecção: *YOLO*, *Qwen sozinho* e *YOLO + Qwen*, em que o Qwen confere cada recorte do YOLO. A deduplicação projeta cada pessoa nas outras vistas e a conta uma vez, pela vista mais ampliada que a viu.
  ]

  #card[O gabarito][
    Rotulador próprio: um ponto por cabeça em cada vista, ligado entre as vistas pela mesma homografia. Rotulado do zero, sem as saídas dos métodos na tela.

    #v(3mm)
    #chip[8 ciclos] #h(4mm) #chip[2 desenvolvimento · 2 teste · 4 sala vazia]
    #v(4mm)
    #placeholder(height: 45mm)[Captura do rotulador com imagem sintética]
  ]

], [

  #card[Resultados no teste][
    Dois ciclos de \~125 pessoas, rodados uma única vez, com tudo escolhido antes nos ciclos de desenvolvimento.

    #v(3mm)
    #mae-chart()
    #v(2mm)
    #text(size: 17pt, fill: colors.muted)[Erro médio no total de pessoas (MAE).]

    #v(4mm)
    #chip[deduplicação: #fmt(mae("yolo", "test", column: "naive_error")) #arrow #fmt(mae("yolo", "test"))]
    #h(4mm)
    #chip(fill: colors.primary, ink: white)[melhor: YOLO + Qwen3.5-4B, #fmt(mae("yolo_qwen4b_ollama", "test"))]

    #v(5mm)
    #table(
      columns: (1fr, auto, auto),
      align: (x, y) => if x == 0 { left } else { right },
      [Método], [MAE], [F1 por imagem],
      ..methods.map(m => (m.label, fmt(mae(m.key, "test")), fmt(f1(m.key, "test"), digits: 2))).flatten(),
    )
  ]

  #card[Onde cada um erra][
    #set text(size: 16pt)
    #f1-heatmap(keys: ("yolo_pretune", "yolo", "qwen_ollama", "yolo_qwen4b_ollama"))
    #set text(size: 22pt)
    #v(3mm)
    - O Qwen3.8-27B sozinho não vê ninguém no close-up G e quase ninguém no F.
    - O ajuste do YOLO resolveu caixas repetidas e pedaços de gente nos close-ups: G passou de #fmt(f1("yolo_pretune", "test", view: "G"), digits: 2) para #fmt(f1("yolo", "test", view: "G"), digits: 2).
    - Às 20h32, com 28 pessoas em pé, os métodos com YOLO deixam de contar 20 a 22 pessoas.
  ]

  #card[Conclusões e limitações][
    - A deduplicação entre vistas é o que mais pesa.
    - O YOLO ajustado é o melhor custo-benefício.
    - O multimodal sozinho perde para o YOLO, mesmo com 27B.
    - YOLO + Qwen empata com o YOLO: o que sobra são partes de gente de verdade.
    #v(2mm)
    #text(fill: colors.muted)[Desenvolvimento e teste vêm da mesma reunião, então o teste é otimista. São dois ciclos de teste, com um anotador por ciclo.]
  ]
])

#v(1fr)
#align(center, text(size: 19pt, fill: colors.muted)[
  Código, gabarito e detecções: #text(fill: colors.primary, weight: "bold")[github.com/jcconnects/count-people] · As imagens das reuniões não são publicadas (LGPD).
])
