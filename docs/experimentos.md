# Experimentos e resultados

Atualizado em 22/11/2026 · Francisco e Leonardo

O que foi rodado, com quais configurações, os números e o que eles dizem. Serve de base para o pôster (roteiro no fim). Plano: [plano-trabalho.md](plano-trabalho.md). Formatos: [formats.md](formats.md).

## Pergunta

Quantas pessoas há no auditório num dado momento, a partir das 12 vistas da câmera PTZ (`COUNT_A` a `COUNT_L`), contando cada pessoa uma vez só, mesmo quando várias vistas a mostram? Comparamos três formas de detectar as pessoas em cada vista: YOLO, um modelo multimodal (Qwen) e YOLO + Qwen. A deduplicação entre vistas e a avaliação são as mesmas nos três.

## Dados

| Ciclo | Situação | Uso | Gabarito |
|---|---|---|---|
| 22/10 19h43 | Reunião | Desenvolvimento | leo, 121 pessoas |
| 22/10 20h01 | Reunião | Desenvolvimento | francisco, 129 pessoas |
| 22/10 20h27 | Reunião | Teste | leo, 124 pessoas |
| 22/10 20h32 | Reunião, 28 pessoas em pé | Teste | francisco, 125 pessoas |
| 01/10 18h23, 18h55, 19h07, 19h23 | Sala quase vazia | Falsos positivos | francisco, 3, 3, 1 e 3 pessoas |

- Um ciclo tem as 12 vistas, capturadas em sequência pela câmera (~90 s). O 01/10 19h23 tem só 3 vistas.
- Gabarito rotulado do zero no [rotulador](../evaluation/annotator/README.md): um ponto na cabeça de cada pessoa em cada vista em que ela aparece, com a mesma pessoa ligada entre as vistas. Conta todo mundo que aparece, sentado ou em pé.
- Divisão em `evaluation/splits.json`. Tudo foi escolhido só nos ciclos de desenvolvimento e congelado antes de rodar o teste, uma única vez.

## Pipeline comum

```
12 imagens ─► detecção (muda por experimento) ─► detections.csv ─► deduplicação ─► total
```

Cada método de detecção escreve o mesmo arquivo, `results/<método>/<run>/detections.csv`, com uma linha por pessoa encontrada em cada vista: a caixa (vazia nos métodos que só dão pontos), um ponto-âncora e um score ([formats.md](formats.md#detecções)). Deduplicação e avaliação só leem esse arquivo, então trocar o método não muda o resto.

### Calibração das vistas

A câmera PTZ só gira e dá zoom em torno do próprio centro óptico. Para uma câmera assim, duas vistas A e B se relacionam por uma homografia, uma matriz 3×3 que leva um pixel de A ao mesmo ponto da sala em B, em qualquer profundidade:

```
H(A→B) = K_B · R(A→B) · K_A⁻¹        R: rotação (pan/tilt) entre as vistas · K: zoom de cada vista
```

- A rotação e o zoom não são medidos nem lidos da câmera. A matriz inteira é estimada das próprias imagens (`occupancy/yolo/calibrate_views.py`), sem nenhum ponto marcado à mão.
  1. Pontos SIFT em cada vista (8000 por imagem).
  2. Casamentos entre pares de vistas com o teste de razão de Lowe (0,75).
  3. Homografia por RANSAC (4 px de tolerância).
- Os casamentos dos 7 ciclos completos são somados. Paredes, palco e cadeiras casam em todos; quem se mexeu casa em um no máximo. Com um ciclo só, metade dos pares era instável.
- Um par só é aceito com ≥ 60 casamentos e erro mediano ≤ 3 px. Ficaram 15 pares diretos, com 197 a 5965 casamentos e erro mediano de 1,3 a 2,0 px. Os demais pares são encadeados (A→B→C), o que dá as 132 matrizes que a deduplicação e o rotulador usam. Saída: `occupancy/yolo/calibration.json`, só com as matrizes.
- Vale enquanto os presets `COUNT_` não mudarem. Se alguém regravar um, é preciso calibrar de novo.
- Conferência sem gabarito ([yolo-results.md](yolo-results.md#como-sabemos-que-a-deduplicação-funciona)): uma pessoa projetada de uma vista para outra cai a 4–6 px da detecção correspondente, ~3% da largura de uma pessoa.

### Deduplicação

`occupancy/dedup.py`, a mesma para todos os métodos.

1. Cada detecção tem um ponto-âncora, que deve ser o mesmo ponto do corpo em todas as vistas: o meio dos ombros no YOLO, a cabeça no Qwen. Só esse ponto é projetado; as caixas mudam de forma entre ângulos.
2. O ponto é levado às outras vistas pela homografia. Cai perto de uma detecção de lá, a até 0,75 × a largura da caixa (30 px para métodos só de pontos)? Então é a mesma pessoa. A tolerância cobre o ombro visto de ângulos diferentes e quem se mexeu nos ~90 s do ciclo.
3. A pessoa é contada pela vista mais ampliada que também a detectou ali. Se essa vista não a detectou (oclusão), conta quem detectou.
4. Pessoas a menos de 40 px da borda ficam para uma vista que as veja inteiras.
5. As escolhas são seguidas até uma dona só. Sem isso, perto da margem duas vistas podiam apontar uma para a outra e ninguém contava a pessoa (corrigido em 22/11).

### Avaliação

`evaluation/evaluate.py`. Uma detecção acerta um ponto do gabarito quando o ponto cai dentro da caixa (ou a até 30 px, para métodos só de pontos), com casamento um para um. Pessoas marcadas como dúvida não contam nem como acerto nem como erro, e só as vistas conferidas pelo anotador entram.

- **Por ciclo:** total previsto contra o gabarito, e erro absoluto médio (MAE) por divisão.
- **Por pessoa do gabarito:** contada 0, 1 ou 2+ vezes, e falsos positivos que chegaram ao total. Separa erro de detecção de erro de deduplicação, que o total esconde quando os erros se compensam.
- **Por vista:** precisão, revocação e F1.
- **Concordância humana:** diferença de total e F1 dos pontos quando um ciclo tem dois anotadores. Não foi medida: cada ciclo ficou com um rótulo só.
- **Custo:** segundos por ciclo (`cost.json`).

## Gabarito

- Rotulador próprio (`evaluation/annotator/`, Vite + React + FastAPI), rodando na máquina de cada anotador e só em `127.0.0.1`.
- Um ponto no centro da cabeça de cada pessoa visível, em cada vista em que ela aparece. Quem já foi marcado em outra vista aparece como **fantasma**, projetado pela mesma calibração, e clicar nele liga o ponto à mesma pessoa. O total do ciclo é o número de pessoas.
- Rotulado do zero, sem as saídas de nenhum método na tela, para não favorecer ninguém.
- Critério combinado: conta toda pessoa que aparece, sentada ou em pé, inclusive na mesa do fundo e cortada pela borda, desde que a cabeça esteja visível.
- Cada ciclo é rotulado inteiro por uma pessoa, porque as ligações entre vistas só existem dentro do trabalho de um anotador.
- Os arquivos (`evaluation/groundtruth/<run>/<anotador>.json`) têm só coordenadas.

## Experimentos e configurações

| Experimento | Pasta em `results/` | Configuração |
|---|---|---|
| YOLO antes do ajuste | `yolo_pretune` | Código do commit `c9df6f6`, com a deduplicação atual |
| YOLO ajustado | `yolo` | `yolo26m-pose`, entrada de 1280 px, confiança ≥ 0,25. Passada inteira + blocos 2×2 em todas as vistas + 3×3 nas amplas (A, I, J, K, L). Ajustes na próxima seção |
| Qwen3.5-4B sozinho | `qwen4b_ollama` | `qwen3.5:4b` (Q4_K_M) no Ollama da universidade. Grounding: cada vista em 6 blocos (3×2, sobreposição de 15%), lado maior de até 1024 px, temperatura 0. Pede um ponto por cabeça. Pontos a menos de 20 px entre blocos viram um |
| Qwen3.8-27B sozinho | `qwen_ollama` | Igual, com `qwen3.8:27b` (Q4_K_M) |
| YOLO + Qwen3.5-4B | `yolo_qwen4b_ollama` | O YOLO ajustado propõe candidatos com confiança ≥ 0,15. O Qwen vê cada recorte (caixa + 25% de margem) e responde se é uma pessoa. Fica quem tem P(sim) ≥ 0,5, escolhido no desenvolvimento |
| YOLO + Qwen3.8-27B | `yolo_qwen_ollama` | Igual, com `qwen3.8:27b` |

### Ajustes do YOLO

O YOLO de 04/11 contava a mais em todos os ciclos da reunião. Os erros não eram coisas confundidas com gente: eram caixas repetidas sobre a mesma pessoa e pedaços de corpo cortados pela borda da foto ou de um bloco, sobretudo nos close-ups B, F, G e H. Ajustes escolhidos só nos ciclos de desenvolvimento (19h43 e 20h01), comparando com o gabarito. Os valores estão no topo de `occupancy/yolo/count_people.py` e em `occupancy/dedup.py`:

| Ajuste | Valor | O que resolve |
|---|---|---|
| Exigir um ponto do rosto (nariz, olhos ou orelhas) | confiança ≥ 0,2 | Pedaços de corpo sem cabeça: braço, costas, meia pessoa na borda |
| Descartar detecção de bloco cortada pela borda interna do bloco | 4 px | A meia pessoa que um bloco corta; a passada inteira ou o bloco vizinho a veem inteira |
| Blocos 3×3 a mais nas vistas amplas | sobreposição de 20% | Gente pequena no fundo de A, I, J, K e L, onde estava a maioria das perdidas |
| Não juntar caixas sobrepostas com cabeças distantes | > 0,5 largura de corpo | Em fileira cheia, a caixa de quem está atrás fica quase dentro da de quem está na frente |
| Confiança mínima | 0,35 → 0,25 | Recupera gente parcialmente escondida, agora que o ponto do rosto filtra os pedaços |
| Raio de "mesma pessoa" na deduplicação | 0,5 → 0,75 largura | Liga mais pessoas vistas por duas vistas, cujo ombro muda um pouco entre os ângulos |

Os ajustes em si estão no código, mas a escolha deles ainda não é reproduzível: os scripts que compararam as variantes a partir das detecções salvas não estão no repositório.

### Multimodal

- **Grounding** (`ground.py`): o modelo recebe um bloco e devolve um JSON com `point_2d` na grade 0–1000 do bloco, que vira pixel da vista. O prompt pede a cabeça de cada pessoa, inclusive escondida, de costas ou pequena, e nada de cadeiras, bolsas ou casacos. As respostas cruas ficam em `answers.jsonl`.
- **Verificação** (`verify.py`): recorte da caixa do YOLO com 25% de margem, ampliado para pelo menos 96 px. Pergunta: "Is there a real person in this picture, sitting or standing, even if partly hidden? A coat, bag or empty chair is not a person. Answer yes or no." P(sim) vem das log-probabilidades do primeiro token, normalizadas entre "yes" e "no". Todos os candidatos ficam em `candidates.csv`, e `--rethreshold` troca o limiar sem chamar o modelo.
- Antes das imagens reais, o `bench.py` conferiu, em imagens sintéticas, que as coordenadas dos modelos estão na grade 0–1000: 18 de 18 discos acertados pelo 27B (erro mediano de 5 px) e 12 de 18 pelo 4B (10 px).

### Onde rodou

- **YOLO:** CPU de um Mac. O da GPU do Leo dá 1 a 2 pessoas de diferença por ciclo (às 20h32, 115 lá contra 113 aqui).
- **Qwen:** servidor Ollama da universidade (`OLLAMA_URL` no `.env`, fora do git). As imagens de reunião só foram para esse servidor, e nenhuma para API externa.
- **Primeira tentativa, abandonada:** o Qwen3-VL-4B em 4 bits na GPU de 6 GB (RTX 3060) ocupava 3,2 GB e levava ~40 s por bloco de grounding, ~50 min por ciclo. No servidor, um ciclo inteiro leva ~85–100 s.
- **Rodada anterior do YOLO + Qwen3-VL-4B**, com o YOLO de antes do ajuste: 142, 148, 147 e 163 pessoas nos ciclos de 22/10, pior que o YOLO sozinho. Já ali o Qwen aprovava quase todo recorte.

## Resultados

### Teste (20h27 e 20h32)

| Método | Erro 20h27 | Erro 20h32 | MAE | Não contadas | Contadas 2+ vezes | Falsos positivos | F1 por imagem | s por ciclo |
|---|---|---|---|---|---|---|---|---|
| Soma das vistas, sem deduplicar (YOLO ajustado) | +66 | +44 | 55,0 | – | – | – | – | – |
| YOLO antes do ajuste | +13 | +16 | 14,5 | 12 / 16 | 4 / 10 | 21 / 21 | 0,87 | 67 |
| YOLO ajustado | 0 | −12 | 6,0 | 10 / 22 | 2 / 5 | 8 / 4 | 0,92 | 121 |
| Qwen3.5-4B sozinho | +66 | +63 | 64,5 | 25 / 22 | 3 / 9 | 88 / 75 | 0,67 | 84 |
| Qwen3.8-27B sozinho | +13 | +38 | 25,5 | 42 / 21 | 4 / 15 | 51 / 44 | 0,72 | 103 |
| **YOLO + Qwen3.5-4B** | 0 | −10 | **5,0** | 10 / 20 | 2 / 5 | 8 / 4 | 0,92 | 140 |
| YOLO + Qwen3.8-27B | +1 | −10 | 5,5 | 10 / 20 | 2 / 5 | 9 / 4 | 0,92 | 220 |

Os pares de números são 20h27 / 20h32. O F1 por imagem junta as 12 vistas dos dois ciclos. O tempo é a média por ciclo cheio; nos de YOLO + Qwen, inclui rodar o YOLO de novo na CPU.

F1 por vista no teste:

| Método | A | B | C | D | E | F | G | H | I | J | K | L |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| YOLO antes do ajuste | 0,97 | 0,78 | 0,92 | 0,96 | 0,96 | 0,82 | 0,53 | 0,84 | 0,88 | 0,87 | 0,86 | 0,82 |
| YOLO ajustado | 0,98 | 0,90 | 0,87 | 0,96 | 0,89 | 0,83 | 1,00 | 1,00 | 0,98 | 0,94 | 0,86 | 0,88 |
| Qwen3.8-27B sozinho | 0,79 | 0,58 | 0,38 | 0,65 | 0,59 | 0,25 | 0,00 | 0,47 | 0,75 | 0,72 | 0,79 | 0,79 |
| YOLO + Qwen3.5-4B | 0,98 | 0,90 | 0,87 | 0,92 | 0,89 | 0,83 | 1,00 | 1,00 | 0,99 | 0,94 | 0,86 | 0,88 |

### Desenvolvimento (19h43 e 20h01)

| Método | Erro 19h43 | Erro 20h01 | MAE | Não contadas | Falsos positivos |
|---|---|---|---|---|---|
| YOLO antes do ajuste | +11 | +3 | 7,0 | 15 / 18 | 25 / 17 |
| YOLO ajustado | −1 | −1 | 1,0 | 10 / 8 | 8 / 3 |
| Qwen3.5-4B sozinho | +55 | +53 | 54,0 | 24 / 18 | 76 / 67 |
| Qwen3.8-27B sozinho | +4 | +12 | 8,0 | 42 / 30 | 44 / 35 |
| YOLO + Qwen3.5-4B | +2 | +1 | 1,5 | 8 / 7 | 9 / 4 |
| YOLO + Qwen3.8-27B | 0 | +1 | 0,5 | 9 / 7 | 8 / 5 |

Escolhas feitas aqui, antes do teste:

- **Limiar de P(sim) no YOLO + Qwen.** MAE no desenvolvimento por limiar:

  | Limiar | 0,5 | 0,8 | 0,9 | 0,95 |
  |---|---|---|---|---|
  | YOLO + Qwen3.8-27B | **0,5** | 2,0 | 5,0 | 16,0 |
  | YOLO + Qwen3.5-4B | **1,5** | 5,0 | 72,5 | 123,5 |

  Subir o limiar só derruba gente de verdade: o Qwen dá P(sim) > 0,9 a quase todo recorte. Ficou 0,5 nos dois.
- **Blocos no grounding do Qwen3.8-27B** (`ground.py --tiles`). MAE no desenvolvimento: blocos em todas as vistas 8,0, só nas amplas 11,5, sem blocos 12,0. Ficou com blocos em todas as vistas.

### Sala quase vazia (01/10)

MAE nos 3 ciclos completos (19h23 tem só 3 vistas e não entra no total):

| Método | 18h23 (3) | 18h55 (3) | 19h07 (1) | MAE |
|---|---|---|---|---|
| YOLO antes do ajuste | 3 | 4 | 1 | 0,3 |
| YOLO ajustado | 2 | 5 | 1 | 1,0 |
| Qwen3.5-4B sozinho | 4 | 8 | 3 | 2,7 |
| Qwen3.8-27B sozinho | 0 | 2 | 0 | 1,7 |
| YOLO + Qwen3.5-4B | 2 | 4 | 1 | 0,7 |
| YOLO + Qwen3.8-27B | 2 | 4 | 1 | 0,7 |

Com a sala quase vazia, todos ficam a 1 a 3 pessoas do gabarito. O Qwen3.5-4B inventa gente, e o Qwen3.8-27B não vê quase ninguém. Duas das três pessoas de 18h23 e de 18h55 estão cortadas pela borda de cima ou num canto das vistas L, D, E e I.

Na primeira rodada, os anotadores divergiram em 18h23 e 18h55 (3 contra 1 pessoa): só um marcou as cabeças cortadas pela borda. Ficou o gabarito que segue o critério combinado. Cada ciclo ficou com um rótulo só, então a concordância humana não foi medida.

## Conclusões

1. **A deduplicação entre vistas é o que mais pesa.** Somar as vistas erra por ~55 pessoas por ciclo; contar cada pessoa uma vez, pela homografia, leva o erro para ~6.
2. **O YOLO ajustado é o melhor custo-benefício.** MAE de 6,0 no teste, contra 14,5 antes do ajuste. O ajuste resolveu caixas repetidas e pedaços de gente nos close-ups (F1 de G: 0,53 → 1,00; H: 0,84 → 1,00).
3. **O multimodal sozinho perde para o YOLO**, inclusive com 27B: deixa de ver gente no fundo e inventa pessoas, e os erros às vezes se compensam (MAE 8,0 no desenvolvimento, 25,5 no teste). Nos close-ups F e G ele responde "nenhuma pessoa" mesmo vendo a vista inteira.
4. **YOLO + Qwen empata com o YOLO.** MAE de 5,0 e 5,5 contra 6,0, ou uma pessoa em dois ciclos. Os erros que sobram no YOLO são partes de gente de verdade, que um verificador "é uma pessoa?" aprova. O modelo de 27B não ganha do de 4B e custa mais.
5. **O erro que sobra é gente em pé.** Às 20h32, com 28 pessoas em pé, todos os métodos com YOLO deixam de contar 20 a 22 pessoas.

## Limitações

- Desenvolvimento e teste vêm da mesma reunião, com 30 a 45 minutos de diferença: mesmas pessoas, cadeiras e luz. O teste é otimista para outras reuniões, sobretudo o YOLO ajustado.
- O teste do YOLO de antes do ajuste foi visto durante o ajuste (uma rodada por versão), embora as escolhas tenham sido feitas só no desenvolvimento.
- O raio de "mesma pessoa" da deduplicação (0,75) também foi escolhido no desenvolvimento. Ele vale para todos os métodos, mas é mais um parâmetro tirado da mesma reunião do teste.
- São 2 ciclos de teste; diferenças de uma ou duas pessoas entre métodos estão dentro do ruído.
- Cada ciclo tem um anotador só, então não há medida do erro humano. O gabarito é tratado como verdade, sem margem de erro própria.
- Nenhum ciclo de desenvolvimento tem gente em pé marcada (`E`), então a falha das 20h32 ainda não foi atacada.

## Como reproduzir

```bash
python -X utf8 occupancy/yolo/count_room.py                                   # YOLO ajustado -> results/yolo/
python -X utf8 occupancy/multimodal/ground.py                                  # Qwen sozinho (OLLAMA_URL no .env)
python -X utf8 occupancy/multimodal/verify.py                                  # YOLO + Qwen
OLLAMA_MODEL=qwen3.5:4b python -X utf8 occupancy/multimodal/ground.py --out results/qwen4b_ollama
OLLAMA_MODEL=qwen3.5:4b python -X utf8 occupancy/multimodal/verify.py --out results/yolo_qwen4b_ollama
python -X utf8 occupancy/dedup.py results/qwen_ollama results/yolo_qwen_ollama results/qwen4b_ollama results/yolo_qwen4b_ollama
python -X utf8 evaluation/evaluate.py results/yolo results/qwen_ollama results/yolo_qwen_ollama --split test
```

O YOLO antes do ajuste é o `count_room.py` do commit `c9df6f6` (`git worktree add <pasta> c9df6f6`), com `--out results/yolo_pretune` e o `dedup.py` atual por cima.

## Roteiro do pôster

**Mensagem central:** com uma câmera PTZ e homografias entre vistas, dá para contar o auditório com erro de ~5 pessoas em ~125, e um detector clássico (YOLO) bate um modelo multimodal de 27B nessa tarefa.

| Bloco | Conteúdo | Figura |
|---|---|---|
| Problema | Contar pessoas num auditório com a câmera que já existe, sem contar a mesma pessoa duas vezes | Esquema da sala com os 12 enquadramentos |
| Ideia | A câmera gira sobre o próprio centro óptico, então uma homografia leva um ponto de uma vista para outra em qualquer profundidade | Diagrama de um ponto projetado entre duas vistas, desenhado sem foto real |
| Pipeline | Detecção (3 variantes) → `detections.csv` → deduplicação → total | Diagrama de blocos |
| Gabarito | Rotulador próprio, um ponto por cabeça ligado entre vistas, do zero, 8 ciclos, protocolo dev/teste | Captura do rotulador com imagem sintética |
| Resultados | Tabela do teste e gráfico de MAE por método, mais o efeito da deduplicação (55 → 6) | Barras de MAE; barras empilhadas de 0x / 1x / 2x+ / falsos positivos |
| Análise | F1 por vista; onde o Qwen falha (close-ups) e onde todos falham (gente em pé) | Mapa de calor de F1 por vista e método |
| Conclusões e limitações | Os cinco pontos acima, e uma reunião só | – |

Cuidados:

- Nenhuma foto real de reunião no pôster (LGPD). Use diagramas, imagens sintéticas ou fotos anonimizadas, com o rosto borrado e conferidas antes por alguém da equipe.
- Números do pôster só dos ciclos de teste. Os de desenvolvimento servem para explicar as escolhas.

Falta antes do pôster:

- Se der tempo: um segundo anotador em algumas vistas de um ciclo cheio, para medir o erro humano numa sala cheia.
- Se der tempo: uma segunda reunião rotulada como teste independente (próxima seção).

## Rodar de novo com mais ciclos

Os scripts já acham ciclos novos sozinhos. Para uma reunião nova:

1. Capturar com `capture_presets.py` (antes, conferir que a câmera está livre). O ciclo vai para `snapshots/<run>/`.
2. Rotular no rotulador, que lista os ciclos de `snapshots/` sozinho. Cada ciclo é rotulado inteiro por uma pessoa. Para medir a concordância humana, um segundo anotador rotula o mesmo ciclo, e o avaliador compara os dois sem configuração.
3. Pôr o ciclo em `evaluation/splits.json`, por prefixo do nome, em `test` ou numa divisão nova (por exemplo `"test2": ["20261205_"]`). O avaliador aceita qualquer nome de divisão em `--split`.
4. Rodar os mesmos comandos de [Como reproduzir](#como-reproduzir). Sem argumentos, cada script roda todos os ciclos de `snapshots/`.
5. Só ajustar no desenvolvimento. Uma reunião nova como teste só vale se nada for reajustado olhando para ela.

O que ainda não está pronto:

- **Calibração:** as homografias valem enquanto os presets `COUNT_` não mudarem. Se alguém regravar um preset, rode `occupancy/yolo/calibrate_views.py` de novo antes de contar.
- **Varredura do limiar** do YOLO + Qwen: hoje é um laço de `verify.py --rethreshold`, `dedup.py` e `evaluate.py` feito à mão.
- **Tabela final:** montada à mão a partir de `results/<método>/evaluation/<split>_runs.csv`. Um script que junte os métodos pouparia trabalho.
- **YOLO + Qwen roda o YOLO de novo** a cada modelo testado. Reaproveitar os candidatos economizaria uns 2 minutos por ciclo na CPU.
- **Scripts que afinaram o YOLO** não estão no repositório, então o ajuste não é reproduzível a partir das detecções salvas.
- **Pastas de saída:** com outro modelo no Ollama, passe `--out`, senão ele sobrescreve `results/qwen_ollama/`.
