// Relatório final (PDF de 10 a 20 páginas). Gerar, da raiz do repositório:
//   typst compile --root . --font-path report/fonts report/relatorio.typ
// Os blocos "A fazer" marcam o texto que falta; tabelas e gráficos já saem dos CSVs.
#import "common.typ": *

#let title = "Contando pessoas num auditório com uma câmera PTZ"
#let authors = (
  "Anderson Simioni Assunção",
  "Francisco Bortolanza",
  "João Pedro Schmidt Cordeiro",
  "Leonardo Fonseca Franchini",
)

#set document(title: title, author: authors)
#set page(
  paper: "a4",
  margin: 2.5cm,
  numbering: "1",
  header: context if counter(page).get().first() > 1 {
    set text(size: 8pt, fill: colors.muted)
    title
    h(1fr)
    wordmark(size: 8pt)
  },
)
#set text(font: body-font, size: 11pt, lang: "pt", region: "br", fill: colors.text)
#set par(justify: true)
#set heading(numbering: "1.1")
#show heading: set text(fill: colors.primary)
#show heading.where(level: 1): set block(above: 1.6em, below: 0.9em)
#show link: set text(fill: colors.primary)
#show figure.where(kind: table): set figure.caption(position: top)
#show table: set text(size: 8.5pt)
#show table: set par(justify: false)
#set table(stroke: (x, y) => (bottom: 0.5pt + colors.outline), inset: (x: 4pt, y: 4pt))
#show table.cell.where(y: 0): set text(weight: "bold")

// --- capa ---------------------------------------------------------------------

#page(numbering: none, header: none)[
  #v(3cm)
  #wordmark(size: 28pt)
  #v(1.2cm)
  #text(size: 26pt, weight: "bold", fill: colors.primary, title)
  #v(0.3cm)
  #text(size: 14pt)[YOLO, modelos multimodais e homografias entre as vistas de uma câmera]
  #v(2cm)
  #authors.join(linebreak())
  #v(1fr)
  #text(size: 10pt, fill: colors.muted)[
    Relatório do trabalho final de Visão Computacional (INE410159) \
    Universidade Federal de Santa Catarina · 2026.2 \
    Professores: Aldo von Wangenheim e Antonio Sobieranski \
    #datetime.today().display("[day]/[month]/[year]")
  ]
]

#heading(numbering: none, outlined: false)[Resumo]
#todo[Um parágrafo: o problema, a câmera e as 12 vistas, a deduplicação por homografia, os três experimentos e o resultado do teste (MAE #fmt(mae("yolo_qwen4b_ollama", "test")) com YOLO + Qwen3.5-4B e #fmt(mae("yolo", "test")) com o YOLO ajustado, contra #fmt(mae("yolo", "test", column: "naive_error")) somando as vistas).]

#outline(depth: 2)

= Introdução
#todo[O problema: quantas pessoas há no auditório durante uma reunião, sentadas ou em pé, com a câmera que já existe e sem contar duas vezes quem aparece em mais de uma vista. A pergunta de pesquisa: um detector convolucional (YOLO) contra modelos multimodais e os dois combinados. Fonte: `README.md` e a seção Pergunta de `docs/experimentos.md`.]

= Dados

== A câmera e as doze vistas
#todo[A câmera PTZ, os presets `COUNT_A` a `COUNT_L` (A, I, J, K e L amplas; B a H close-ups) e a captura: chamar cada preset duas vezes e esperar a imagem estabilizar, \~55 s por ciclo. Fonte: `docs/camera.md`.]
#placeholder(height: 5cm)[Figura: esquema da sala com os 12 enquadramentos (desenho, sem foto)]

== Ciclos rotulados
#figure(data-table(), caption: [Ciclos com gabarito e divisão em desenvolvimento, teste e sala quase vazia (`evaluation/splits.json`).])
#todo[Desenvolvimento e teste vêm da mesma reunião (22/10); a sala quase vazia (01/10) mede falsos positivos; o ciclo de 01/10 19h23 tem só 3 vistas. Em 26/11 foram capturados mais 13 ciclos de outra reunião, ainda sem gabarito.]

== Gabarito
#todo[O rotulador próprio, um ponto por cabeça ligado entre as vistas pelos fantasmas projetados, rotulado do zero e sem as saídas dos métodos na tela; o critério combinado (toda pessoa visível, sentada ou em pé). Fonte: seção Gabarito de `docs/experimentos.md`.]
#placeholder(height: 5cm)[Figura: captura do rotulador com imagem sintética]

= Método

#placeholder(height: 3cm)[Figura: 12 imagens #arrow detecção #arrow detections.csv #arrow deduplicação #arrow total]

== Calibração das vistas
Uma câmera que só gira e dá zoom em torno do próprio centro óptico relaciona duas vistas $A$ e $B$ por uma homografia @hartley2004 @brown2007:
$ H_(A -> B) = K_B dot R_(A -> B) dot K_A^(-1) $
#todo[Estimativa a partir das próprias imagens: pontos SIFT @lowe2004, teste de razão, RANSAC @fischler1981, casamentos somados dos 7 ciclos completos, critério de aceite dos pares e o encadeamento até as 132 matrizes; a conferência sem gabarito (4–6 px). Fonte: seção Calibração das vistas de `docs/experimentos.md` e `docs/yolo-results.md`.]

== Detecção
=== YOLO
#todo[YOLO26m-pose @yolo26, pré-treinado no COCO @lin2014coco, sem treino: imagem inteira + blocos 2×2 e 3×3 nas amplas; os ajustes escolhidos no desenvolvimento (ponto do rosto, borda dos blocos, caixas sobrepostas, confiança). Fonte: seção Ajustes do YOLO de `docs/experimentos.md`.]

=== Qwen sozinho
#todo[Grounding com `qwen3.5:4b` e `qwen3.8:27b` @qwen35 @qwen38 no Ollama da universidade: 6 blocos por vista, um ponto por cabeça na grade 0–1000; a tentativa abandonada com o Qwen3-VL-4B na GPU local @qwen3vl. Fonte: seção Multimodal de `docs/experimentos.md`.]

=== YOLO + Qwen
#todo[O YOLO propõe candidatos com confiança ≥ 0,15, o Qwen responde "é uma pessoa?" para cada recorte, e o limiar de P(sim) = 0,5 foi escolhido no desenvolvimento.]

== Deduplicação
#todo[Os cinco passos de `occupancy/dedup.py`: ponto-âncora, projeção pela homografia, raio de mesma pessoa, a vista mais ampliada que detectou fica com a pessoa, margem de 40 px e o encadeamento até uma dona. Fonte: seção Deduplicação de `docs/experimentos.md`.]

== Avaliação
#todo[Casamento um para um entre detecções e pontos do gabarito; as métricas por ciclo (erro, MAE), por pessoa (contada 0, 1 ou 2+ vezes, falsos positivos) e por vista (precisão, revocação, F1); o protocolo: tudo escolhido em desenvolvimento e o teste rodado uma vez. Fonte: seção Avaliação de `docs/experimentos.md`.]

= Resultados

== Teste
#figure(
  results-table("test", full: true),
  caption: [Ciclos de teste. Erro = previsto − gabarito; os pares são os dois ciclos. A soma das vistas usa as detecções do YOLO ajustado. F1 junta as 12 vistas dos dois ciclos; s por ciclo é a média dos 4 ciclos da reunião.],
)
#figure(mae-chart(), caption: [Erro médio no total (MAE) nos ciclos de teste.])
#todo[Comentar: a deduplicação leva o erro de \~55 para \~6; YOLO + Qwen empata com o YOLO ajustado; o Qwen sozinho perde.]

== Desenvolvimento
#figure(results-table("dev"), caption: [Ciclos de desenvolvimento, onde as escolhas foram feitas.])
#todo[As escolhas feitas aqui: o limiar de P(sim) e os blocos do grounding, com as tabelas de `docs/experimentos.md`.]

== Sala quase vazia
#figure(empty-table(), caption: [Pessoas previstas com a sala quase vazia; o gabarito está entre parênteses.])

== Por vista
#figure(f1-heatmap(), caption: [F1 por vista nos ciclos de teste.])
#todo[Onde cada método falha: o Qwen nos close-ups F e G, todos com gente em pé às 20h32.]

= Discussão e limitações
#todo[As limitações de `docs/experimentos.md`: uma reunião só para desenvolvimento e teste, 2 ciclos de teste, um anotador por ciclo, gente em pé sem marcação no desenvolvimento.]

= Conclusão
#todo[As cinco conclusões de `docs/experimentos.md` em texto corrido, e o que faria a seguir.]

= Links
#table(
  columns: 2,
  [Código], link("https://github.com/jcconnects/count-people")[github.com/jcconnects/count-people],
  [Dataset], [Gabarito (`evaluation/groundtruth/`) e detecções (`results/`) no repositório, só com coordenadas. As imagens não são publicadas (LGPD).],
  [Redes neurais], [Pesos pré-treinados públicos; seção Modelos do `README.md`.],
  [Slides], todo[link do Google Slides],
  [Vídeo], todo[link do YouTube],
  [Pôster], [Anexo a este relatório (`report/poster.typ`).],
)

= Uso de IA generativa
#todo[A regra da disciplina: assumir o uso, dizer qual ferramenta e quais prompts, e explicar em detalhes o código gerado. Ferramentas: seção Uso de IA generativa do `README.md`. Os prompts de cada integrante entram aqui.]

#bibliography("refs.bib", title: "Referências", style: "associacao-brasileira-de-normas-tecnicas")
