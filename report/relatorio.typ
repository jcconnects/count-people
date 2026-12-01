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
Este trabalho conta as pessoas de um auditório durante uma reunião com a câmera PTZ que já existe na sala. Nenhuma vista cobre a sala inteira, então a câmera passa por 12 vistas fixas, e a mesma pessoa aparece em várias delas. Como a câmera só gira e dá zoom em torno do próprio centro óptico, duas vistas se relacionam por uma homografia, estimada das próprias imagens; com ela, cada pessoa é contada uma vez só. Sobre essa deduplicação comum, comparamos três formas de detectar as pessoas: o YOLO26m-pose, um modelo multimodal (Qwen, com 4B e 27B de parâmetros) localizando cabeças por texto, e o YOLO com o Qwen conferindo cada recorte. Num gabarito próprio de 8 ciclos de 12 vistas, rotulados à mão, nos seis ciclos de teste, de três dias e com 1 a 125 pessoas, somar as vistas erra por #fmt(mae("yolo", "test", column: "naive_error")) pessoas por ciclo. Com a deduplicação, o YOLO ajustado erra por #fmt(mae("yolo", "test")) e o YOLO + Qwen3.5-4B por #fmt(mae("yolo_qwen4b_ollama", "test")), um empate dentro do ruído; o Qwen sozinho erra por #fmt(mae("qwen_ollama", "test")) a #fmt(mae("qwen4b_ollama", "test")). O erro que sobra é gente em pé. Os outros 12 ciclos da segunda reunião, sem gabarito, mostram o sistema acompanhando a lotação da sala ao longo do evento.

#outline(depth: 2)

= Introdução
Quantas pessoas há no auditório num dado momento de uma reunião? A sala já tem uma câmera PTZ, usada para filmar os eventos, e a ideia é responder com ela, sem instalar nada. A dificuldade é que nenhum enquadramento mostra a plateia inteira com resolução suficiente: no fundo da sala, numa vista ampla, uma pessoa tem de 40 a 80 px de altura. Por isso a câmera passa por 12 vistas fixas, amplas e ampliadas, e a mesma pessoa aparece em mais de uma delas. Somar o que cada vista vê conta gente demais.

O trabalho tem duas partes. A primeira é contar cada pessoa uma vez só. Uma câmera que só gira e dá zoom em torno do próprio centro óptico relaciona duas vistas por uma homografia, válida em qualquer profundidade; estimada uma vez das próprias imagens, ela leva cada pessoa de uma vista para as outras. A segunda é a pergunta de pesquisa: para detectar as pessoas em cada vista, um detector convolucional pré-treinado (YOLO) é melhor ou pior que um modelo multimodal de visão e linguagem (Qwen), e os dois juntos ganham de cada um sozinho? Os três experimentos trocam só a detecção; a deduplicação, o gabarito e as métricas são os mesmos.

As contribuições são o pipeline de contagem com a deduplicação por homografia, um rotulador que liga a mesma pessoa entre as vistas e um gabarito de 8 ciclos de 12 vistas, com 950 cabeças marcadas, de duas reuniões, feito com ele, e a comparação entre os três métodos de detecção, com o protocolo de escolher tudo no desenvolvimento e rodar o teste uma vez só. Todo o processamento fica na máquina da equipe ou no servidor da universidade, porque as imagens mostram pessoas identificáveis (LGPD).

A @sec-dados descreve a câmera, os ciclos e o gabarito; a @sec-metodo, a calibração, os três métodos, a deduplicação e a avaliação; a @sec-resultados traz os números; e as seções seguintes discutem as limitações e concluem.

= Dados <sec-dados>

== A câmera e as doze vistas
A câmera é uma PTZ instalada ao lado do palco, voltada para a plateia, com imagem de 1920 × 1080 px e giro horizontal de cerca de 150°. Ela não informa a própria posição, então a única forma confiável de voltar a um enquadramento é um preset salvo. O projeto salvou 12, de `COUNT_A` a `COUNT_L`: cinco vistas amplas (A, I, J, K e L), que cobrem a plateia de longe, e sete close-ups (B a H), cada um sobre um bloco menor de assentos. Um ciclo é uma passada pelas 12 vistas.

A captura (`capture_presets.py`) chama cada preset, espera a imagem estabilizar e busca um snapshot por HTTP; o vídeo por RTSP foi descartado, porque a câmera derrubava as conexões. Dois detalhes vieram de testes com a câmera. Com uma chamada só, a imagem pode ficar fora de foco, então cada preset é chamado duas vezes. E o tempo para estabilizar varia de 3 a mais de 5 s, então, em vez de uma espera fixa, o script observa o tamanho do JPEG, que cai enquanto a câmera se move, sobe enquanto ela foca e depois para de mudar. Um ciclo leva \~55 s; os ciclos de 22/10, com a versão anterior das esperas, levaram \~90 s. A câmera também é do auditório, que a usa nos eventos, então toda captura começa conferindo se ela está livre e pode terminar devolvendo-a a um preset do auditório (`--return-to`).

#figure(
  if photos { view-mosaic() } else { view-strip(size: 0.9em) },
  caption: if photos [As 12 vistas de um ciclo rotulado, com os rostos borrados. Em destaque, as vistas amplas.] else [As 12 vistas. Preenchidas: vistas amplas; contornadas: close-ups.],
) <fig-views>

== Ciclos
#figure(data-table(), caption: [Ciclos com gabarito e divisão em desenvolvimento e teste (`evaluation/splits.json`).])

O conjunto tem #(7 + 13) ciclos de 12 vistas, ou 240 imagens, de três dias. Oito ciclos têm gabarito, com 950 pontos de cabeça marcados em 617 pessoas, somando os ciclos. Dois são de desenvolvimento, da reunião de 22/10. Os outros seis são de teste: três de 01/10, com a sala quase vazia (1 a 3 pessoas); dois de 22/10, 30 a 45 minutos depois dos de desenvolvimento, o das 20h32 com 28 pessoas em pé; e um de outra reunião, 26/11.

Os 13 ciclos de 26/11 são de uma segunda reunião, capturados a cada poucos minutos, das 19h03 às 20h35, da sala vazia ao pico de público e de volta. Um deles, o das 20h06, perto do pico, foi rotulado depois que todos os métodos já estavam congelados, e é um dos ciclos de teste. Os outros 12 não têm gabarito: servem para mostrar o sistema acompanhando a lotação ao longo do evento e para comparar os métodos entre si (@sec-2611). Em um deles, 20h15, as vistas F e G ficaram fora de foco durante um teste de esperas mais curtas na captura; o ciclo foi mantido, com essa nota no `manifest.json`.

== Gabarito
O gabarito foi feito num rotulador próprio (`evaluation/annotator/`, Vite + React + FastAPI). Ele roda na máquina de quem rotula e escuta só em `127.0.0.1`, então nenhuma imagem sai dela. Em cada vista, o anotador marca um ponto no centro da cabeça de cada pessoa visível. Quem já foi marcado em outra vista aparece como _fantasma_, projetado pela mesma calibração que a deduplicação usa, e clicar no fantasma liga o ponto novo à mesma pessoa. O total do ciclo é o número de pessoas, não o de pontos.

O critério combinado entre os anotadores é contar toda pessoa visível, sentada ou em pé, inclusive na mesa do fundo e cortada pela borda, desde que a cabeça apareça. Cada pessoa pode ser marcada como em pé ou como dúvida; as de dúvida não contam nem como acerto nem como erro. Uma vista só entra na avaliação depois de marcada como conferida.

Tudo foi rotulado do zero, sem as saídas de nenhum método na tela, para que o gabarito não herde os acertos e os erros de nenhum deles. Cada ciclo foi rotulado inteiro por uma pessoa, porque as ligações entre as vistas só existem dentro do trabalho de um anotador. Os arquivos (`evaluation/groundtruth/<ciclo>/<anotador>.json`) têm só coordenadas e estão no repositório.

#figure(
  if photos { annotator-strip(columns: 2, gutter: 4mm, caption-size: 0.85em) } else { annotator-sketch(height: 4.2cm) },
  caption: if photos [O rotulador em uso, com os rostos borrados, nos quatro passos de um ciclo.] else [O rotulador, redesenhado sem foto. Na vista D, os pontos já marcados e o fantasma de uma pessoa marcada em outra vista; ao lado, a pessoa selecionada e as marcas dela.],
)

= Método <sec-metodo>

#figure(
  pipeline-figure(),
  caption: [O pipeline. Os três experimentos trocam só a etapa em destaque; todos escrevem o mesmo `detections.csv`, que a deduplicação e o avaliador leem.],
) <fig-pipeline>

Cada ciclo passa pelas mesmas etapas. Um método de detecção acha as pessoas em cada vista e escreve `results/<método>/<ciclo>/detections.csv`, com uma linha por pessoa: a caixa (vazia nos métodos que só dão pontos), um ponto-âncora e um score. A deduplicação lê só esse arquivo e devolve o total do ciclo, e o avaliador compara as duas coisas com o gabarito. Trocar o método não muda o resto, e é isso que torna a comparação justa.

== Calibração das vistas
Uma câmera que só gira e dá zoom em torno do próprio centro óptico relaciona duas vistas $A$ e $B$ por uma homografia @hartley2004 @brown2007:
$ H_(A -> B) = K_B dot R_(A -> B) dot K_A^(-1) $
A rotação $R$ e o zoom $K$ não são lidos da câmera: a matriz inteira é estimada das próprias imagens, sem nenhum ponto marcado à mão (`occupancy/yolo/calibrate_views.py`). Cada vista dá até 8000 pontos SIFT @lowe2004. Os pontos de duas vistas são casados com o teste de razão de Lowe (0,75), e a homografia sai por RANSAC @fischler1981 com tolerância de 4 px.

As cadeiras azuis idênticas geram muitos casamentos errados, e com um ciclo só metade dos pares era instável. Por isso os casamentos dos 7 ciclos completos capturados até 22/10 são somados: paredes, palco e cadeiras casam em todos, e quem se mexeu casa em um no máximo. Um par só é aceito com pelo menos 60 casamentos e erro mediano de até 3 px. Ficaram 15 pares diretos, com 197 a 5965 casamentos e erro mediano de 1,3 a 2,0 px. Os outros pares são encadeados ($A -> B -> C$), o que dá as 132 matrizes entre as 12 vistas.

Antes de existir gabarito, a calibração foi conferida assim: uma pessoa projetada de uma vista para outra cai a 4–6 px da detecção correspondente, cerca de 3% da largura de uma pessoa. A calibração vale enquanto os presets `COUNT_` não mudarem.

== Detecção
=== YOLO
O detector é o YOLO26m-pose @yolo26, pré-treinado no COCO @lin2014coco e usado sem nenhum treino. Numa passada só ele dá a caixa de cada pessoa e 17 pontos do corpo. Cada vista é vista a 1280 px na imagem inteira e em blocos 2×2; nas vistas amplas (A, I, J, K e L) entram também blocos 3×3, porque no fundo da sala uma pessoa tem de 40 a 80 px de altura. As caixas repetidas entre passadas são juntadas por NMS.

A primeira versão contava a mais em todos os ciclos da reunião. Os erros não eram objetos confundidos com gente: eram caixas repetidas sobre a mesma pessoa e pedaços de corpo cortados pela borda da foto ou de um bloco, sobretudo nos close-ups. Quatro ajustes, escolhidos só nos ciclos de desenvolvimento, resolveram isso:

- exigir um ponto do rosto (nariz, olhos ou orelhas) com confiança ≥ 0,2, o que descarta braços, costas e meias pessoas;
- descartar a detecção de um bloco cortada pela borda interna dele, já que a passada inteira ou o bloco vizinho veem a pessoa inteira;
- não juntar caixas sobrepostas cujas cabeças estão a mais de meia largura de corpo, porque em fileira cheia a caixa de quem está atrás fica quase dentro da de quem está na frente;
- baixar a confiança mínima de 0,35 para 0,25, para recuperar gente parcialmente escondida, agora que o ponto do rosto filtra os pedaços.

Com os ajustes, o erro médio no desenvolvimento foi de #fmt(mae("yolo_pretune", "dev")) para #fmt(mae("yolo", "dev")) pessoas por ciclo. O ponto-âncora de cada pessoa, usado na deduplicação, é o meio dos ombros.

=== Qwen sozinho
O segundo experimento troca o detector por um modelo multimodal, que localiza as pessoas a partir de um pedido em texto (_grounding_). Foram usados dois tamanhos da mesma família, o `qwen3.5:4b` @qwen35 e o `qwen3.8:27b` @qwen38, os dois quantizados em Q4_K_M e servidos pelo Ollama da universidade, com temperatura 0 (`occupancy/multimodal/ground.py`).

Cada vista é cortada em 6 blocos (3 × 2, com 15% de sobreposição), e cada bloco chega ao modelo com no máximo 1024 px no lado maior. O modelo vê a imagem em pedaços de 32 px; com a vista inteira, uma pessoa do fundo ficaria com poucos pedaços. O pedido é o mesmo para todos os blocos:

#quote(block: true, raw("Point to the head of every person in this image, including people who are partly hidden, seen from behind, or small in the background. Do not point at empty chairs, bags or coats. Answer only with JSON: [{\"point_2d\": [x, y], \"label\": \"person\"}, ...]. Answer [] if there is nobody."))

O modelo responde com uma lista de `point_2d` na grade 0–1000 do bloco, que vira pixel da vista. Dois pontos a menos de 20 px, vindos de blocos vizinhos, são a mesma cabeça e viram um. Como o método dá só pontos, sem caixa, a deduplicação e o avaliador usam um raio de 30 px. As respostas cruas ficam em `answers.jsonl`, para conferir a leitura.

Antes das imagens reais, o `bench.py` conferiu em imagens sintéticas, com discos desenhados em posições conhecidas, que as coordenadas estão mesmo na grade 0–1000. O 27B acertou 18 de 18 discos, com erro mediano de 5 px, e o 4B acertou 12 de 18, com 10 px. Assim, um erro nas reuniões é do modelo, e não da conversão das coordenadas.

A primeira tentativa rodou o Qwen3-VL-4B-Instruct @qwen3vl em 4 bits, numa GPU local de 6 GB. Ele ocupava 3,2 GB, mas levava \~40 s por bloco, ou \~50 min por ciclo. No servidor, um ciclo leva #fmt(seconds("qwen4b_ollama"), digits: 0) s com o 4B e #fmt(seconds("qwen_ollama"), digits: 0) s com o 27B, e a trilha passou para lá.

=== YOLO + Qwen
O terceiro experimento usa o modelo multimodal como verificador, e não como detector (`occupancy/multimodal/verify.py`). O YOLO ajustado roda com confiança mínima de 0,15, abaixo dos 0,25 dele sozinho, e propõe candidatos. Cada candidato vira um recorte da caixa com 25% de margem, ampliado para pelo menos 96 px, e o Qwen responde a:

#quote(block: true, raw("Is there a real person in this picture, sitting or standing, even if partly hidden? A coat, bag or empty chair is not a person. Answer yes or no."))

A probabilidade de "sim", P(sim), sai das log-probabilidades do primeiro token da resposta, normalizadas entre "yes" e "no". Fica o candidato com P(sim) ≥ 0,5, limiar escolhido nos ciclos de desenvolvimento (@sec-dev). O ponto-âncora continua o meio dos ombros do YOLO, então a deduplicação é a mesma do YOLO sozinho.

A aposta era que o Qwen filtrasse os falsos positivos, o que deixaria baixar o limiar do YOLO e recuperar quem ele perde. Todos os candidatos ficam em `candidates.csv` com o P(sim) de cada um, e a opção `--rethreshold` refaz as detecções com outro limiar sem chamar o modelo de novo.

== Deduplicação
A deduplicação (`occupancy/dedup.py`) é a mesma para todos os métodos e só lê o `detections.csv`. Ela segue cinco passos:

+ *Ponto-âncora.* Cada detecção tem um ponto que deve ser o mesmo ponto do corpo em todas as vistas: o meio dos ombros no YOLO, a cabeça no Qwen. Só esse ponto é projetado, porque as caixas mudam de forma entre ângulos.
+ *Projeção.* O ponto é levado às outras vistas pela homografia. Se cai a até 0,75 × a largura da caixa de uma detecção de lá (30 px nos métodos que só dão pontos), é a mesma pessoa. A tolerância cobre o ombro visto de ângulos diferentes e quem se mexeu durante o ciclo.
+ *Dona.* A pessoa é contada pela vista mais ampliada que também a detectou ali. Se essa vista não a detectou, por oclusão, conta quem detectou.
+ *Borda.* Pessoas a menos de 40 px da borda ficam para uma vista que as veja inteiras.
+ *Encadeamento.* As escolhas são seguidas até uma dona só. Sem isso, perto da margem, duas vistas podiam apontar uma para a outra e ninguém contava a pessoa.

Para conferir a regra sem gabarito, ela foi invertida: dando cada pessoa à vista _menos_ ampliada, o total da primeira versão do YOLO mudou no máximo 5%.

== Avaliação
O avaliador (`evaluation/evaluate.py`) compara as detecções de cada método com o gabarito. Uma detecção acerta um ponto do gabarito quando o ponto cai dentro da caixa dela, ou a até 30 px, nos métodos que só dão pontos. O casamento é um para um: cada detecção acerta no máximo uma pessoa, e cada pessoa é acertada no máximo uma vez. Pessoas marcadas como dúvida não contam nem como acerto nem como erro, e só as vistas conferidas pelo anotador entram.

As métricas ficam em três níveis:

- *Por ciclo:* o total previsto contra o do gabarito, com o erro (previsto − gabarito) e o erro absoluto médio (MAE) de cada divisão. É a métrica que responde à pergunta do trabalho.
- *Por pessoa do gabarito:* quantas foram contadas 0, 1 ou 2 ou mais vezes no total, e quantos falsos positivos chegaram a ele. O total sozinho esconde erros que se compensam, como uma pessoa perdida e outra inventada; estas colunas separam o erro de detecção do de deduplicação.
- *Por vista:* precisão, revocação e F1 das detecções de cada vista, antes da deduplicação.

O custo é o tempo médio por ciclo, gravado por cada método em `cost.json`.

O protocolo segue a divisão de `evaluation/splits.json`. Todos os limiares e ajustes, de todos os métodos, foram escolhidos olhando só os ciclos de desenvolvimento. Depois disso, tudo foi congelado e o teste foi rodado uma vez, para a tabela final.

= Resultados <sec-resultados>

== Teste
#figure(
  results-table("test", full: true),
  caption: [Os seis ciclos de teste (@tab-cycles). Nas colunas por pessoa, a soma dos seis ciclos. A soma das vistas usa as detecções do YOLO ajustado. F1 junta as 12 vistas dos seis ciclos; s por ciclo é a média dos 4 ciclos de 22/10, medidos nas mesmas condições.],
)
#figure(
  cycle-errors-table("test"),
  caption: [Erro (previsto − gabarito) de cada método em cada ciclo de teste. Soma: as 12 vistas somadas, sem deduplicar.],
) <tab-cycles>
#figure(mae-chart(), caption: [Erro médio no total (MAE) nos ciclos de teste.])

A deduplicação é o que mais pesa. Com as mesmas detecções do YOLO ajustado, somar as 12 vistas erra por #fmt(mae("yolo", "test", column: "naive_error")) pessoas por ciclo; contar cada pessoa uma vez leva o erro para #fmt(mae("yolo", "test")). Nos ciclos cheios, a soma conta de #signed(int(cycle("yolo", "test", "20261022_2032").naive_error)) a #signed(int(cycle("yolo", "test", "20261022_2027").naive_error)) pessoas a mais (@tab-cycles). Nenhuma escolha de detector chega perto dessa diferença.

Entre os detectores, o ajuste do YOLO levou o MAE de #fmt(mae("yolo_pretune", "test")) para #fmt(mae("yolo", "test")), quase todo pela queda dos falsos positivos (de #total("yolo_pretune", "test", "counted_false_positives") para #total("yolo", "test", "counted_false_positives"), somando os ciclos) e das pessoas contadas duas vezes (de #total("yolo_pretune", "test", "counted_2plus") para #total("yolo", "test", "counted_2plus")). YOLO + Qwen3.5-4B teve o menor erro, #fmt(mae("yolo_qwen4b_ollama", "test")), e YOLO + Qwen3.8-27B ficou com #fmt(mae("yolo_qwen_ollama", "test")). A diferença para o YOLO sozinho é de duas pessoas em seis ciclos, dentro do ruído de um teste tão pequeno.

As colunas por pessoa mostram de onde veio a diferença. Os falsos positivos do YOLO + Qwen3.5-4B são os mesmos do YOLO (#total("yolo_qwen4b_ollama", "test", "counted_false_positives") contra #total("yolo", "test", "counted_false_positives")), e as pessoas não contadas caíram de #total("yolo", "test", "counted_0") para #total("yolo_qwen4b_ollama", "test", "counted_0"). O Qwen não filtrou nada que o YOLO errava: o ganho veio de baixar a confiança do YOLO para 0,15, que trouxe pessoas a mais, sobretudo às 20h32, e o Qwen aprovou quase tudo o que essa confiança mais baixa trouxe. Isso custa #fmt(seconds("yolo_qwen4b_ollama") - seconds("yolo"), digits: 0) s a mais por ciclo com o 4B.

O Qwen sozinho perde para os dois. O MAE é de #fmt(mae("qwen_ollama", "test")) com o 27B e #fmt(mae("qwen4b_ollama", "test")) com o 4B, e o F1 por imagem fica em #fmt(f1("qwen_ollama", "test"), digits: 2) e #fmt(f1("qwen4b_ollama", "test"), digits: 2), contra #fmt(f1("yolo", "test"), digits: 2) do YOLO. O 4B inventa gente: #total("qwen4b_ollama", "test", "counted_false_positives") pessoas falsas chegam ao total nos seis ciclos, inclusive com a sala quase vazia. O 27B erra menos no total, mas porque os erros se compensam: às 20h27 ele deixa de contar #cycle("qwen_ollama", "test", "20261022_2027").counted_0 pessoas e inventa #cycle("qwen_ollama", "test", "20261022_2027").counted_false_positives\; com a sala quase vazia, quase não vê ninguém.

Com a sala quase vazia, os métodos com YOLO ficam a no máximo duas pessoas do gabarito. Os erros vêm de quem está cortado pela borda de cima ou num canto das vistas L, D, E e I, onde estão duas das três pessoas de 18h23 e de 18h55.

== Desenvolvimento <sec-dev>
#figure(results-table("dev"), caption: [Ciclos de desenvolvimento, onde as escolhas foram feitas.])

Nestes dois ciclos foram feitas as escolhas da trilha multimodal, antes de rodar o teste.

*Limiar de P(sim) no YOLO + Qwen.* A @tab-threshold dá o MAE no desenvolvimento para cada limiar, refeito com `verify.py --rethreshold` sobre os mesmos candidatos. Subir o limiar só derruba gente de verdade, porque o Qwen dá P(sim) acima de 0,9 a quase todo recorte; com 0,95, o 4B rejeita tanto que o erro passa de 120 pessoas. Ficou 0,5 nos dois modelos.

#figure(
  table(
    columns: (auto, 1fr, 1fr, 1fr, 1fr),
    align: (x, y) => if x == 0 { left } else { right },
    [Limiar], [0,5], [0,8], [0,9], [0,95],
    [YOLO + Qwen3.8-27B], [*0,5*], [2,0], [5,0], [16,0],
    [YOLO + Qwen3.5-4B], [*1,5*], [5,0], [72,5], [123,5],
  ),
  caption: [MAE no desenvolvimento por limiar de P(sim). Em negrito, o limiar escolhido.],
) <tab-threshold>

Uma rodada anterior, com o Qwen3-VL-4B local sobre o YOLO de antes do ajuste, já mostrava o mesmo: ele aprovava quase todo recorte, e a contagem saiu pior que a do YOLO sozinho (142 a 163 pessoas nos ciclos de 22/10).

*Blocos no grounding.* Com o 27B, o MAE no desenvolvimento foi de #fmt(mae("qwen_ollama", "dev")) com blocos em todas as vistas, #fmt(mae("qwen_ollama_tiles_wide", "dev")) com blocos só nas amplas e #fmt(mae("qwen_ollama_tiles_none", "dev")) sem blocos (`ground.py --tiles all|wide|none`). Ficou com blocos em todas as vistas.

No desenvolvimento, o Qwen3.8-27B sozinho errou por #fmt(mae("qwen_ollama", "dev")) pessoas por ciclo; no teste, por #fmt(mae("qwen_ollama", "test")). O YOLO ajustado também piorou, de #fmt(mae("yolo", "dev")) para #fmt(mae("yolo", "test")), mas o erro dele está quase todo num ciclo só, o das 20h32, com gente em pé. O total do Qwen sozinho é instável porque nasce de dois erros grandes que se compensam, e qualquer mudança no equilíbrio entre eles move o total.

== Por vista
#figure(f1-heatmap(), caption: [F1 por vista nos ciclos de teste.])

O mapa de calor separa as falhas por vista. Os métodos com YOLO ficam parecidos em todas as vistas, e o ajuste é o que mais mudou os close-ups: o F1 de G foi de #fmt(f1("yolo_pretune", "test", view: "G"), digits: 2) para #fmt(f1("yolo", "test", view: "G"), digits: 2), e o de H, de #fmt(f1("yolo_pretune", "test", view: "H"), digits: 2) para #fmt(f1("yolo", "test", view: "H"), digits: 2). O Qwen3.8-27B sozinho cai justo nos close-ups, onde as pessoas são maiores: F1 de #fmt(f1("qwen_ollama", "test", view: "F"), digits: 2) em F e #fmt(f1("qwen_ollama", "test", view: "G"), digits: 2) em G. Nessas vistas ele responde que não há ninguém, mesmo quando recebe a vista inteira, sem blocos. Nas vistas amplas ele chega perto de 0,8.

A falha que todos os métodos com YOLO dividem é gente em pé, e ela aparece mais no total que nas vistas. Às 20h32, com 28 pessoas em pé, o YOLO ajustado deixa de contar #cycle("yolo", "test", "20261022_2032").counted_0 pessoas e o YOLO + Qwen3.5-4B, #cycle("yolo_qwen4b_ollama", "test", "20261022_2032").counted_0, contra #cycle("yolo", "test", "20261022_2027").counted_0 às 20h27. Nenhum ciclo de desenvolvimento tem gente em pé marcada, então o ajuste do YOLO nunca viu esse caso.

== A reunião de 26/11 inteira <sec-2611>
#figure(
  occupancy-chart(),
  caption: [Pessoas contadas em cada um dos 13 ciclos da reunião de 26/11. Só o ciclo das 20h06 tem gabarito (111 pessoas). Nenhum parâmetro foi ajustado olhando para estes ciclos.],
) <fig-2611>

// The 26/11 runs: people counted per cycle by each method, read from the same CSVs as the chart.
#let counts-nov(path, column: "people") = {
  csv(path, row-type: dictionary).filter(r => r.run.starts-with("20261126")).map(r => int(r.at(column)))
}
#let nov-yolo = counts-nov("/results/yolo/room_counts.csv")
#let nov-4b = counts-nov("/results/yolo_qwen4b_ollama/totals.csv")
#let nov-27b = counts-nov("/results/yolo_qwen_ollama/totals.csv")
#let gap(xs) = xs.zip(nov-yolo).map(((a, b)) => calc.abs(a - b))
// Candidates the Qwen approved, over all 13 cycles.
#let approved(method) = {
  let rows = csv("/results/" + method + "/candidates-2611.csv", row-type: dictionary)
  (rows.map(r => int(r.kept)).sum(), rows.map(r => int(r.candidates)).sum())
}

A reunião de 26/11 foi capturada em 13 ciclos, das 19h03 às 20h35, e rodada com tudo congelado. A @fig-2611 mostra o que o sistema é para fazer: a sala enche em cerca de 45 minutos, fica perto do pico de #calc.max(..nov-yolo) pessoas por meia hora e esvazia em poucos minutos depois das 20h30. Fora o ciclo das 20h06, esses números não dizem quantas pessoas o método errou, mas mostram que ele acompanha a lotação de uma reunião que nunca viu.

#figure(
  table(
    columns: (auto,) + (1fr,) * 13,
    align: (x, y) => if x == 0 { left } else { right },
    [Método], ..csv("/results/yolo/room_counts.csv", row-type: dictionary).filter(r => r.run.starts-with("20261126")).map(r => clock(r.run)),
    [YOLO ajustado], ..nov-yolo.map(str),
    [YOLO + Qwen3.5-4B], ..nov-4b.map(str),
    [YOLO + Qwen3.8-27B], ..nov-27b.map(str),
  ),
  caption: [Pessoas contadas em cada ciclo de 26/11. O gabarito das 20h06 é 111.],
) <tab-2611>

Os três métodos com YOLO concordam de perto (@tab-2611). O YOLO + Qwen3.5-4B fica a no máximo #calc.max(..gap(nov-4b)) pessoas do YOLO sozinho, com média de #fmt(mean(gap(nov-4b))) por ciclo, e o 27B, a no máximo #calc.max(..gap(nov-27b)). O motivo é o mesmo do teste. Dos #approved("yolo_qwen4b_ollama").at(1) recortes propostos nos 13 ciclos, o Qwen3.5-4B aprovou #approved("yolo_qwen4b_ollama").at(0), e o 27B aprovou #approved("yolo_qwen_ollama").at(0). O verificador quase não recusa nada, e a pequena diferença para o YOLO vem da confiança mais baixa com que ele propõe os candidatos. Numa reunião diferente, com outras pessoas e outra lotação, o comportamento se repete, o que reforça que o Qwen, neste papel, não corrige o YOLO.

= Discussão e limitações
*Poucas reuniões cheias.* Os ciclos de desenvolvimento e dois dos três ciclos cheios de teste vêm da reunião de 22/10, com 30 a 45 minutos de diferença: as mesmas pessoas, as mesmas cadeiras e a mesma luz. O raio de "mesma pessoa" da deduplicação (0,75) também foi escolhido no desenvolvimento; ele vale para todos os métodos, mas é mais um parâmetro tirado da reunião do teste. E o teste do YOLO de antes do ajuste foi visto durante o ajuste, uma rodada por versão, embora as escolhas tenham sido feitas só no desenvolvimento.

*Poucos ciclos de teste.* São 6 ciclos, então diferenças de uma ou duas pessoas entre métodos estão dentro do ruído. O MAE junta ciclos de 1 a 125 pessoas, e numa sala cheia o erro por ciclo é maior que a média: a @tab-cycles mostra cada ciclo. Por isso este trabalho afirma que YOLO + Qwen _empata_ com o YOLO, e não que ganha dele. As métricas por vista, com centenas de pessoas, são mais firmes que o MAE.

*Um anotador por ciclo.* Não há medida do erro humano, e o gabarito é tratado como verdade, sem margem própria. Onde ela foi vista, foi grande para o tamanho do ciclo: na primeira rodada dos ciclos de 01/10, os anotadores divergiram em 18h23 e 18h55 (3 contra 1 pessoa), porque só um marcou as cabeças cortadas pela borda. Ficou o rótulo que segue o critério combinado.

*Gente em pé.* Nenhum ciclo de desenvolvimento tem gente em pé marcada, então a falha das 20h32 foi vista só no teste e não foi atacada.

*O gabarito só tem quem aparece.* Quem não está em nenhuma das 12 vistas fica fora do gabarito e de todos os métodos. O número medido é o de pessoas visíveis, não o de pessoas na sala.

*O multimodal foi testado de um jeito só.* Os dois Qwen rodaram quantizados em Q4_K_M, com um único pedido em texto para cada experimento. Outros pedidos, outra quantização ou outra família de modelos podem se sair melhor; o resultado vale para esta configuração.

= Conclusão
A pergunta era se um detector convolucional, um modelo multimodal ou os dois juntos contam melhor as pessoas de um auditório a partir das vistas de uma câmera PTZ. A primeira conclusão é que a resposta pesa menos que a deduplicação. Somar as 12 vistas erra por #fmt(mae("yolo", "test", column: "naive_error")) pessoas por ciclo; contar cada pessoa uma vez, levando um ponto de uma vista para a outra pela homografia, leva o erro para #fmt(mae("yolo", "test")). A homografia só vale porque a câmera gira sobre o próprio centro óptico, e foi estimada das próprias imagens, sem medir a câmera.

O YOLO ajustado é o melhor custo-benefício: MAE de #fmt(mae("yolo", "test")) no teste, contra #fmt(mae("yolo_pretune", "test")) antes do ajuste, sem nenhum treino, só com regras e limiares escolhidos no desenvolvimento. O ajuste resolveu caixas repetidas e pedaços de gente nos close-ups.

O multimodal sozinho perde para o YOLO, mesmo com 27B de parâmetros: deixa de ver gente no fundo, inventa pessoas e, nos close-ups F e G, responde que não há ninguém. Os erros às vezes se compensam, o que deixa o total instável (MAE de #fmt(mae("qwen_ollama", "dev")) no desenvolvimento e #fmt(mae("qwen_ollama", "test")) no teste).

YOLO + Qwen empata com o YOLO: MAE de #fmt(mae("yolo_qwen4b_ollama", "test")) e #fmt(mae("yolo_qwen_ollama", "test")) contra #fmt(mae("yolo", "test")). Os erros que sobram no YOLO são partes de gente de verdade, que um verificador "é uma pessoa?" aprova, e o modelo de 27B não ganha do de 4B, custando mais. Nos 13 ciclos da reunião de 26/11, o Qwen3.5-4B aprovou #approved("yolo_qwen4b_ollama").at(0) de #approved("yolo_qwen4b_ollama").at(1) recortes, e os totais ficaram a no máximo #calc.max(..gap(nov-4b)) pessoas dos do YOLO. O erro que sobra para todos é gente em pé.

Os próximos passos seguem as limitações. Primeiro, rotular os outros 12 ciclos de 26/11, já capturados, e ampliar o teste com a segunda reunião, sem reajustar nada olhando para ela. Segundo, pôr um segundo anotador em algumas vistas de um ciclo cheio, para ter o piso do erro humano. Terceiro, marcar gente em pé no desenvolvimento e ajustar o YOLO para esse caso. E, para o multimodal, usá-lo onde o YOLO de fato erra, que é perder gente, e não onde ele já acerta: por exemplo, conferindo candidatos de confiança ainda mais baixa, ou só as regiões das vistas amplas onde o YOLO perde pessoas pequenas.

= Links
#table(
  columns: 2,
  [Código], link("https://github.com/jcconnects/count-people")[github.com/jcconnects/count-people],
  [Dataset], [Gabarito (`evaluation/groundtruth/`) e detecções (`results/`) no repositório, só com coordenadas. As imagens não são publicadas (LGPD).],
  [Redes neurais], [Pesos pré-treinados públicos; seção Modelos do `README.md`.],
  [Slides], link("https://docs.google.com/presentation/d/1C3vRMyPC4mGWCsL5JQO5OiltwhcO_fJB/edit?usp=sharing")[docs.google.com/presentation/d/1C3vRMyPC4mGWCsL5JQO5OiltwhcO_fJB],
  [Vídeo], link("https://youtu.be/1TfBZCvtDVU")[youtu.be/1TfBZCvtDVU],
  [Pôster], [Anexo a este relatório (`report/poster.typ`).],
)

= Uso de IA generativa
A disciplina pede que o uso de IA generativa seja assumido, com a ferramenta usada, os prompts e a explicação do código gerado. A equipe usou o *Claude Code* (Anthropic), com os modelos Claude Opus 5.5 e Claude Sonnet 5.5, como assistente de programação no terminal, com acesso ao repositório. Ele foi usado para:

- escrever e revisar código: captura, deduplicação, avaliação, rotulador, ajustes do YOLO e cliente do Ollama;
- levantar os comandos da câmera (`docs/command-reference.md`);
- redigir a documentação e as mensagens de commit;
- montar os esqueletos do relatório, do pôster e dos slides, e depois completar o texto a partir de `docs/`.

Duas regras valeram o tempo todo. Nenhuma imagem de reunião foi mostrada ao assistente: os resultados foram conferidos pelos CSVs, e as interfaces, com imagens sintéticas (o `CLAUDE.md` do repositório registra isso). E o gabarito foi rotulado à mão pela equipe, sem nenhuma pré-marcação.

== O código gerado, arquivo por arquivo

Cada integrante revisou e sabe explicar o código da própria parte. O que cada arquivo recebe, o que devolve e a ideia central:

#table(
  columns: (auto, 1fr),
  [Arquivo], [O que faz],
  [`capture_presets.py`], [Acha os presets `COUNT_` pelo nome, chama cada um duas vezes e espera a imagem estabilizar pelo tamanho do JPEG antes do snapshot. Sai `snapshots/<ciclo>/COUNT_X.jpg` e um `manifest.json`. Só biblioteca padrão.],
  [`occupancy/yolo/count_people.py`], [YOLO26m-pose em cada vista, na imagem inteira e em blocos, com os filtros da @sec-metodo (ponto do rosto, borda do bloco, junção de caixas). Separa sentado de em pé pelos pontos do corpo.],
  [`occupancy/yolo/count_room.py`], [Roda o `count_people.py` em todas as vistas de um ciclo, grava o `detections.csv` e chama a deduplicação para dar o total.],
  [`occupancy/yolo/calibrate_views.py`], [SIFT, teste de razão e RANSAC entre pares de vistas, somando os casamentos de vários ciclos. Sai `calibration.json`, só com as matrizes.],
  [`occupancy/dedup.py`], [Projeta o ponto-âncora de cada detecção nas outras vistas, escolhe a vista dona e conta cada pessoa uma vez. A mesma para todos os métodos. Só biblioteca padrão.],
  [`occupancy/multimodal/ground.py`], [Corta cada vista em blocos, pede ao Qwen um ponto por cabeça, converte a grade 0–1000 em pixel e junta os pontos repetidos entre blocos.],
  [`occupancy/multimodal/verify.py`], [YOLO com confiança 0,15 propõe; o Qwen dá P(sim) para cada recorte; guarda todos os candidatos e aplica o limiar.],
  [`occupancy/multimodal/qwen.py`, `ollama_client.py`], [A mesma interface (`ask`, `probability_yes`) para o Qwen na GPU local ou no servidor Ollama. P(sim) vem das log-probabilidades do primeiro token.],
  [`occupancy/multimodal/bench.py`], [Desenha discos em posições conhecidas numa imagem sintética e confere se o modelo aponta para eles; mede o tempo por bloco e por recorte.],
  [`evaluation/evaluate.py`], [Casa detecções e pontos do gabarito um para um e calcula as métricas por ciclo, por pessoa e por vista. Só biblioteca padrão.],
  [`evaluation/annotator/`], [Rotulador: FastAPI servindo as imagens só em `127.0.0.1` e uma interface em React que desenha os pontos e os fantasmas projetados pela calibração.],
  [`occupancy/yolo/viewer.py`], [Visualizador local das contagens, só em `127.0.0.1`: mostra que vista contou cada pessoa.],
)

== Prompts usados

Os prompts que geraram código, documentação ou partes da entrega, como foram digitados no Claude Code, com a data. Ficaram de fora as respostas curtas ("sim", "pode", "continue"), os comandos de terminal e as saídas coladas; cortes estão marcados com \[…\]. Cada integrante tirou os seus do histórico do próprio Claude Code (`~/.claude/history.jsonl`).

=== João Pedro Schmidt Cordeiro

#table(
  columns: (auto, 1fr),
  [Data], [Prompt],
  [17/09], "I want to explore the possibilities of using the IP Camera in http://192.168.50.205/index.html Try to get all the possible http request commands",
  [17/09], "Yes. And I want you to take photos of a 360. The goal here is to map all of the chairs so I can run a script to count how many people are sitting during the meeting",
  [17/09], "We are using the camera now. So do everything that does not require the camera, and create tasks for the things that require the camera, so I can call you to do it later.",
  [01/10], "I have added COUNT_A, COUNT_B ... until COUNT_L . I want you to make a script that changes to each preset of the camera and takes a screenshot of each preset. python script. Connect to http://192.168.50.205/",
  [01/10], "Make the script run the invoke cmd twice before snapshotting. This makes sure the camera is focused",
  [01/10], "Now, create the basic docs and also the claude documentation so the other participants that will work on this project have the basic context. Here is an excalidraw with the rough sketch [esboço colado, em texto e imagem]",
  [02/10], "I need your help to delimit big responsabilities, or tasks. We are in a group of 4 people. Check if there is a way to sepparate this into 4 responsabilities. Ideally responsabilities that do not depend in one another and that after can be merged or have interfaces that connect to one another.",
  [02/10], "Ok! Do it. And list me 3 ways to create and organize the tasks, so I can delegate them to the others. I am goinng to stay with the capture + scoring",
  [02/10], "Write the docs all in portuguese. And we chose Github",
  [04/10], "Count how many people are sitting: 20261001_185532 @20261001_185532",
  [28/10], "What is the best way to share the photos with the other participants of the project?",
  [23/11], "Give me an overview of what has been done and what still needs to be done in this project? You can check the moodle page to get more context: https://presencial.moodle.ufsc.br/course/view.php?id=53016",
  [26/11], "Hoje eu consigo pegar mais imagens. Isso foi requisitado pelo time",
  [26/11], "não bate, tem pessoas lá atrás em pé/sentado",
  [26/11], "Me de o comando para capturar as imagens, contar e retornar para o preset original automaticamente",
  [26/11], "Consegue tentar deixar as capturas das imagens mais rápidas? Pode diminuir mais o intervalo entre o preset novo e o utilizado para o foco e dominuir um pouco menos o invervalo entre presets diferentes. Entendeu?",
  [26/11], "Não quero que a visão fique desfocada",
  [26/11], "Existe algum dashboard html que eu posso comparar essas diversas execuções?",
  [26/11], "Para fazer essa contagem as imagens saem do meu PC local? Ou é tudo feito localmente?",
  [26/11], "pode fazer os commits e o push também desligue o envio de estatísticas ao yolo E faça um zip com todas as capturas até agora",
  [27/11], "Esse trabalho já está apresentável? Já cumpre com os requisitos? Você pode acessar o moodle da matéria aqui: https://presencial.moodle.ufsc.br/course/view.php?id=53016",
  [27/11], "Estava pensando em fazer os slides no openslides e o relatório em algo como opendocs ou similar, bem como o poster. É possível? Pode começar a atualizar o readme e fazer PR pra main. […]",
  [27/11], "https://open-slide.dev/ E o opendocs eu queria ver um jeito de fazer o relatório as code",
  [27/11], "Crie .claude e skills que ajudem os outros colegas se localizarem e finalizarem o relatório, poster e slides, bem como skills que ajudem na apresentação e na gravação do vídeo. Elas devem ser fáceis de entender",
  [30/11], "Separe os slides em 4, para que cada um possa apresentar uma parte",
  [30/11], [`/prepare-presentation` (skill do repositório: mensagem central, pitch de 1 minuto, divisão entre os quatro e perguntas prováveis)],
  [30/11], "Escreva um html com o roteiro.",
  [30/11], "Exportar esses slides para google slides está deixando tudo desformatado. Tem algum jeito de exportar para google slides mantendo a formatação?",
  [30/11], "exporte cada slide como uma imagem separada da outra",
  [30/11], "Adicione uma lista de prompts empregado no uso de IA durante esse trabalho",
)

=== Leonardo Fonseca Franchini

#todo[os prompts do Leonardo, na mesma tabela. O comando que lista o histórico está em `docs/entrega.md`.]

=== Anderson Simioni Assunção

#todo[os prompts do Anderson, na mesma tabela. O comando que lista o histórico está em `docs/entrega.md`.]

=== Francisco Bortolanza

#todo[os prompts do Francisco, na mesma tabela. O comando que lista o histórico está em `docs/entrega.md`.]

#bibliography("refs.bib", title: "Referências", style: "associacao-brasileira-de-normas-tecnicas")
