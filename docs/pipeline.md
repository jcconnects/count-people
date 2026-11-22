# Pipeline

Plano v2 (2026-11-22). O sistema recebe as 12 imagens de um ciclo da câmera e devolve o total de pessoas visíveis na sala, sentadas ou em pé, sem contar duas vezes quem aparece em mais de uma vista. A pergunta de pesquisa é comparar um detector convolucional (YOLO) com um modelo multimodal baseado em transformer na mesma tarefa, com a mesma deduplicação e a mesma métrica.

```
12 imagens ─► detecção (intercambiável) ─► detections.csv ─► deduplicação ─► total
                YOLO / Qwen3-VL / YOLO+Qwen     formato comum       homografias
```

Os arquivos entre as etapas estão em [formats.md](formats.md). Quem cuida de cada etapa: [team.md](team.md). O esboço original, de antes do plano v2, está em `pipeline.png`.

## 1. Pegar imagens: pronta

`capture_presets.py` chama cada preset `COUNT_` (duas vezes, por causa do foco), espera a imagem estabilizar e a salva.

- Saída: `snapshots/<run>/COUNT_X.jpg` (1920×1080) e um `manifest.json` com os IDs dos presets, os horários de captura e se cada imagem estabilizou. Um ciclo leva ~90 s.
- Dados existentes: 7 ciclos completos e 1 parcial (`20261001_192304`, só A–C). Três de 01/10 com a sala quase vazia (1 a 4 pessoas) e quatro de 22/10 durante uma reunião.

## 2. Detecção: um método por experimento

Cada método escreve `results/<método>/<run>/detections.csv`. Só esta etapa muda entre os experimentos.

| Experimento | Detecção | O que responde | Situação |
|---|---|---|---|
| **YOLO** | YOLO26m-pose na imagem inteira + blocos 2×2, e 3×3 nas vistas amplas; só conta quem tem um ponto de rosto ([`occupancy/yolo/`](../occupancy/yolo/README.md)) | O quanto um detector convolucional pré-treinado resolve sozinho | Rodando. Erro médio de 5,0 pessoas nos ciclos de teste |
| **Multimodal** | Qwen3-VL-4B em 4 bits, em blocos, pedindo um ponto na cabeça de cada pessoa (`occupancy/multimodal/ground.py`) | Se um modelo multimodal pequeno localiza as pessoas tão bem quanto o YOLO | Escrito, a validar |
| **YOLO + multimodal** | YOLO com limiar baixo propõe; o Qwen3-VL-4B confere cada recorte (`occupancy/multimodal/verify.py`) | Se o modelo multimodal melhora o YOLO filtrando falsos positivos | Rodou (~1 min por ciclo): piorou, porque os falsos positivos do YOLO eram pedaços de gente e o modelo aprova quase tudo |

A soma ingênua das 12 vistas sai de graça do experimento YOLO e entra na tabela como referência, para mostrar o ganho da deduplicação. Tudo roda local, na GPU da equipe (6 GB); nenhuma imagem vai para API externa.

## 3. Deduplicação: pronta, comum a todos os métodos

`occupancy/dedup.py`. A PTZ só gira e dá zoom em torno do próprio centro óptico, então duas vistas se relacionam por uma homografia que vale para qualquer profundidade (não é uma homografia para o plano do chão). As matrizes são calibradas uma vez (`occupancy/yolo/calibrate_views.py`, SIFT somado em 7 ciclos + RANSAC): 15 pares com erro mediano de 1,3 a 2,0 px.

1. O ponto-âncora de cada pessoa é projetado nas outras vistas.
2. A pessoa é contada pela vista mais ampliada que também a detectou ali. Se essa vista não a detectou (oclusão), conta quem detectou.
3. Pessoas a menos de 40 px da borda ficam para uma vista que as veja inteiras.
4. As escolhas são seguidas até uma dona só. Sem isso, perto da margem duas vistas podiam apontar uma para a outra e ninguém contava a pessoa; a correção (2026-11-22) mudou o YOLO de 136/136/143/148 para 137/136/143/152 nos ciclos de 22/10.

Resultados e verificação da deduplicação sem gabarito: [yolo-results.md](yolo-results.md).

## 4. Avaliação: pronta, falta o gabarito

`evaluation/evaluate.py`, contra o gabarito por pessoa (pontos de cabeça ligados entre vistas), rotulado do zero com o [rotulador](../evaluation/annotator/README.md):

- **Detector, por imagem:** precisão, revocação e F1 por vista. Uma detecção casa com um ponto do gabarito se o ponto cai dentro da caixa (ou a até 30 px do ponto, para métodos só de pontos), um a um.
- **Sistema, por ciclo:** total previsto contra o do gabarito, erro absoluto e relativo, MAE nos ciclos de teste.
- **Deduplicação:** quantas pessoas do gabarito foram contadas 0, 1 ou 2+ vezes, e quantos falsos positivos chegaram ao total. Separa erro de detecção de erro de deduplicação.
- **Concordância humana:** diferença de total e F1 dos pontos entre os dois anotadores dos ciclos rotulados duas vezes. É o piso de erro razoável.
- **Custo:** segundos por ciclo e VRAM de pico.

| Ciclo | Uso | Anotadores |
|---|---|---|
| 22/10 19h43 | Desenvolvimento | leo |
| 22/10 20h01 | Desenvolvimento | francisco |
| 22/10 20h27 | Teste | leo |
| 22/10 20h32 | Teste (mais gente em pé) | francisco |
| 01/10, 4 ciclos | Falso positivo (sala quase vazia) | Os dois (concordância humana) |

## Por que o mapa de cadeiras saiu (2026-11-22)

O plano anterior desenhava uma região (ou um ponto) por cadeira em cada vista e deduplicava por ID de assento. Saiu do caminho principal:

- Rotular ~186 assentos à mão em vários presets, sem pré-rotulagem nas vistas de costas (`COUNT_D` a `COUNT_F`), travava todo o resto.
- Acrescentava erros próprios: associação à cadeira vizinha nas vistas laterais, raio de associação, zonas não-assento para quem está em pé.
- A deduplicação por pessoa, com as homografias, já funcionava sem ele.

Fica como trabalho futuro, se for preciso contar por assento. Outras alternativas descartadas: costurar uma panorâmica (perde resolução, corta pessoas nas emendas e duplica quem se mexeu nos ~90 s do ciclo) e re-identificação por aparência (a mesma pessoa de frente e de costas gera descritores diferentes).

## Por que abandonamos a visão computacional clássica (2026-10-09)

O plano original tinha uma trilha de métodos tradicionais: comparar cada região de cadeira com a mesma região da referência vazia (diferença de pixels, SSIM, histogramas de cor) e aplicar um limiar. Foi abandonada antes de começar, pelos problemas abaixo. Ficam registrados para ninguém propor de novo.

- **Toda sala precisa de uma configuração inicial.** Referência vazia com a iluminação certa, polígonos e limiares ajustados por vista e por cadeira. Nada disso transfere para outra sala.
- **Qualquer mudança no ambiente quebra a comparação.** Uma cadeira que saiu do lugar, um casaco deixado no assento, um cartaz novo na parede: a região fica diferente da referência e o método não sabe dizer se o que mudou é uma pessoa.
- **Pessoas ocupam uma área de pixels muito justa.** Nas vistas amplas, uma pessoa sentada muda poucos pixels da região da cadeira, e quem se inclina ou cruza as pernas sai do polígono. O sinal fica da mesma ordem que o ruído.
- **Sem semântica.** Pessoa, bolsa, sombra e reflexo do projetor são todos "diferente da referência". Separar os casos vira uma pilha de regras manuais que nunca fecha.
- **Iluminação.** Luz do dia, noite, projetor ligado ou cortina aberta mudam a cor e o brilho de toda a imagem. Precisaria de uma referência por condição de luz, ou de uma normalização que também distorce o sinal.
- **Deriva do enquadramento.** Alguns pixels de diferença entre chamadas do mesmo preset já desalinham a comparação pixel a pixel. Precisaria de alinhamento por imagem.
- **Oclusão.** Nas vistas amplas, uma pessoa na frente muda a região da cadeira de trás, ocupada ou não.
- **Manutenção permanente.** Toda vez que o auditório muda o layout ou a referência é recapturada, tudo tem de ser reajustado. O custo de manter superava o de fazer.

Um detector e um modelo multimodal já vêm treinados com a noção de "pessoa sentada", então os casos acima viram prompt ou pós-processamento, não calibração.

## Questões em aberto

- Quem guarda as capturas de reunião, onde e por quanto tempo (veja Dados e privacidade no README).
- Se dá para capturar mais uma reunião: os 4 ciclos de 22/10 são de uma reunião só e correlacionados, o que deixa o MAE fraco estatisticamente.
- Pessoas que nenhuma vista mostra ficam fora do gabarito também; ele mede "pessoas visíveis". Numa próxima captura, contar as pessoas na porta daria o total real.
- Se o grounding do Qwen3-VL-4B funciona no fundo da sala, nas vistas amplas. Se não funcionar, isso é um resultado do experimento, não um bloqueio.
