# Plano de Trabalho — Contador de Pessoas no Auditório (v2, enxuto)

Atualizado em 22/11/2026 · Francisco

Substitui a v1 de 13/11/2026, que deduplicava pelo mapa de assentos. A v2 deduplica por pessoa, com as homografias entre vistas que já estão implementadas em `occupancy/yolo/`, e põe o gabarito no caminho crítico.

## Contexto e objetivo

O sistema recebe as 12 imagens de um ciclo da câmera do auditório e devolve o total de pessoas na sala, sem contar duas vezes quem aparece em mais de um preset.

- **Câmera:** PTZ no teto (host 192.168.50.205), 12 presets fixos (`COUNT_A` a `COUNT_L`), capturados em sequência. Um ciclo leva ~90 s.
- **Sobreposição:** vários presets cobrem a mesma região. Somar as detecções das 12 imagens superconta em ~45%.
- **Dados:** 7 ciclos completos e 1 parcial (`20261001_192304`, só A–C).
  - 01/10: 3 ciclos completos com a sala quase vazia (1 a 4 pessoas).
  - 22/10: 4 ciclos durante uma reunião (YOLO atual: 136 a 148 pessoas).
- **Pergunta de pesquisa:** comparar YOLO (convolucional) com modelos multimodais baseados em transformer na mesma tarefa, com a mesma deduplicação e a mesma métrica.
- **Escopo de contagem:** todas as pessoas visíveis na sala, sentadas ou em pé.

## Abordagem

**Deduplicação por pessoa, via homografia entre vistas.** A PTZ só gira e dá zoom em torno do próprio centro óptico. Nesse caso, duas vistas se relacionam por uma homografia que vale para qualquer profundidade (não é uma homografia para o plano do chão). Como os presets se repetem, as matrizes são calibradas uma vez (`calibrate_views.py`, SIFT somado em 7 ciclos + RANSAC).

**Evidência já medida:** 15 pares calibrados com erro mediano de 1,3 a 2,0 px. A mesma pessoa projetada de uma vista para a outra cai a 4–6 px da detecção correspondente. Inverter a regra de prioridade muda o total em no máximo 5%.

**Pipeline (a cada ciclo):**

```
12 imagens ─► detector (intercambiável) ─► detections.csv ─► deduplicação ─► total
                 YOLO / Qwen3-VL / YOLO+Qwen     formato comum     homografias
```

1. **Detectar:** cada método escreve as detecções no formato comum (abaixo). Só esta etapa muda entre os métodos.
2. **Deduplicar:** projetar o ponto-âncora de cada pessoa nas outras vistas. A pessoa é contada pela vista mais ampliada que também a detectou ali. Se essa vista não a detectou (oclusão), conta quem detectou. Pessoas a menos de 40 px da borda ficam para uma vista que as veja inteiras.
3. **Contar:** total = número de pessoas que sobram, cada uma contada uma vez.

**Alternativas descartadas:**

| Abordagem | Motivo |
| --- | --- |
| Mapa de assentos + união de IDs (v1) | Rotular ~186 assentos à mão em vários presets, sem pré-rotulagem nas vistas de costas. Trava o caminho crítico e acrescenta erros próprios (cadeira vizinha, raio, zonas não-assento). Fica como trabalho futuro. |
| Stitching / panorama | Perde resolução, corta pessoas nas emendas e duplica quem se mexeu durante os ~90 s do ciclo |
| Re-ID por aparência | A mesma pessoa de frente (B) e de costas (D/E) gera embeddings diferentes |

## Contrato entre os métodos

Cada método escreve `results/<método>/<run>/detections.csv`, com uma linha por pessoa detectada em cada vista:

```
view,x1,y1,x2,y2,px,py,score
COUNT_B,812,604,890,708,851,630,0.93
COUNT_I,,,,,1204,388,1.00
```

- `x1..y2`: caixa em pixels da imagem 1920×1080. Fica vazia em métodos que só devolvem pontos (VLM apontando).
- `px,py`: ponto-âncora, que deve ser o mesmo ponto 3D em todas as vistas. O YOLO-pose usa o meio dos ombros (também no experimento YOLO + multimodal). O VLM usa o ponto que devolve.
- `score`: de 0 a 1 (1 quando o método não dá confiança).

A deduplicação (`dedup.py`) e o avaliador (`evaluate.py`) leem só esse arquivo. Trocar o método não muda o resto.

## Gabarito

**Unidade:** uma pessoa com ID, com um ponto na cabeça em cada vista em que aparece. Cada pessoa pode receber as marcas `em-pe` e `duvida`.

**Ferramenta:** `evaluation/annotate.py`, um servidor local só com a biblioteca padrão do Python, escutando apenas em 127.0.0.1. Nenhuma imagem sai da máquina.

- Clique marca a cabeça; arrastar move; zoom e pan na imagem.
- **Fantasmas:** cada pessoa já marcada em outra vista aparece projetada (pela homografia) na vista atual, como um círculo vazado. Clicar no fantasma liga o ponto à mesma pessoa.
- **Ligação automática:** um ponto novo perto de uma projeção já existente entra na mesma pessoa. A tecla `U` desfaz a ligação.
- Botão "vista conferida" por vista, desfazer (Ctrl+Z) e salvamento automático.
- Sem pré-preenchimento: tudo é marcado do zero, para o gabarito não herdar os acertos e erros de nenhum dos métodos comparados.

**Arquivo:** `evaluation/groundtruth/<run>/<anotador>.json`

```json
{
  "format": 1, "run": "20261022_194351", "annotator": "francisco",
  "image_size": [1920, 1080],
  "views_done": ["COUNT_A", "COUNT_B"],
  "people": [
    {"id": 1, "standing": false, "uncertain": false,
     "points": {"COUNT_A": {"x": 812, "y": 604},
                "COUNT_I": {"x": 1204, "y": 388}}}
  ]
}
```

O arquivo só tem coordenadas e pode ir para o repositório. As imagens continuam fora do git.

**Ciclos a rotular:**

| Ciclo | Uso | Anotadores |
| --- | --- | --- |
| 22/10 19h43 | Desenvolvimento | Um. Se houver tempo, um segundo anotador refaz algumas vistas para medir o erro humano. |
| 22/10 20h01 | Desenvolvimento | Um |
| 22/10 20h27 | Teste | Um |
| 22/10 20h32 | Teste (mais gente em pé) | Um |
| 01/10, 3 ciclos | Teste de falso positivo (sala quase vazia) | Um, rápido |

Limiares e parâmetros só são ajustados nos ciclos de desenvolvimento. Os de teste ficam reservados para a tabela final.

## Experimentos

Três experimentos, todos com a mesma deduplicação, o mesmo gabarito e as mesmas métricas:

| Experimento | Detecção | O que responde |
| --- | --- | --- |
| **YOLO** | YOLO26m-pose em imagem inteira + blocos ampliados (o que já existe) | O quanto um detector convolucional pré-treinado resolve sozinho |
| **Multimodal** | Qwen3-VL-4B em blocos, pedindo um ponto na cabeça de cada pessoa (grounding) | Se um VLM pequeno consegue localizar as pessoas tão bem quanto o YOLO |
| **YOLO + multimodal** | YOLO com limiar de confiança mais baixo propõe candidatos; o Qwen3-VL-4B confere cada recorte ("há uma pessoa aqui?") | Se o VLM melhora o YOLO filtrando falsos positivos, o que permite baixar o limiar e recuperar quem o YOLO perderia |

A soma ingênua das 12 vistas sai de graça do experimento YOLO e entra na tabela como referência, para mostrar o ganho da deduplicação.

**VLM: Qwen3-VL-4B-Instruct.** Faz grounding nativo (devolve caixas e pontos), é forte em contagem para o tamanho e, quantizado em 4 bits, ocupa ~3 GB, o que deixa folga na GTX 1660 Ti de 6 GB para os tokens da imagem. Tudo roda local, e nenhuma imagem vai para API externa (LGPD).

## Métricas

- **Detector, por imagem:** precisão, revocação e F1 por preset. Uma detecção casa com um ponto do gabarito se o ponto cai dentro da caixa (ou a até 30 px do ponto, para métodos só de pontos), com casamento um a um.
- **Sistema, por ciclo:** total previsto contra total do gabarito, com erro absoluto e relativo, e MAE nos ciclos de teste.
- **Deduplicação:** quantas pessoas do gabarito foram contadas 0, 1 ou 2+ vezes, mais os falsos positivos contados. Separa erro de detecção de erro de deduplicação, que o total sozinho esconde.
- **Concordância humana (se houver segundo anotador):** F1 dos pontos entre os dois anotadores nas vistas refeitas do ciclo 19h43. É o piso de erro razoável.
- **Custo:** segundos por ciclo e VRAM de pico.

## O que precisa ser feito

**Gabarito**

- [ ] Ferramenta de gabarito (`evaluation/annotate.py`)
- [ ] Rotular os ciclos da tabela de gabarito, do zero

**Infraestrutura comum**

- [ ] Separar a detecção da deduplicação: `detections.csv` + `dedup.py`
- [ ] Avaliador (`evaluation/evaluate.py`) com as métricas abaixo

**Experimentos**

- [ ] YOLO: gerar `detections.csv` a partir do `count_people.py` e avaliar (com a soma ingênua como referência)
- [ ] Rodar o Qwen3-VL-4B em 4 bits na GPU e medir VRAM e tempo por bloco
- [ ] Multimodal: grounding em blocos, saída em pontos no `detections.csv`
- [ ] YOLO + multimodal: verificação dos recortes do YOLO pelo Qwen3-VL-4B

**Entrega**

- [ ] Tabela final nos ciclos de teste, erro por vista, casos de falha e custo
- [ ] Demonstração no `viewer.py`
- [ ] Texto e apresentação, com imagens anonimizadas
- [ ] Atualizar README e `docs/` do repositório para a v2 (`formats.md`, `pipeline.md`, `team.md`): sai o mapa de assentos, entra o gabarito por pessoa

## Decisões e riscos

**Decisões tomadas:**

- Contar todas as pessoas visíveis, sentadas ou em pé.
- Deduplicar por pessoa com as homografias entre vistas. O mapa de assentos sai do plano.
- Três experimentos (YOLO, multimodal, YOLO + multimodal), trocando só a detecção. Deduplicação, gabarito e métricas são os mesmos para todos.
- O gabarito é por pessoa (pontos de cabeça ligados entre vistas), não por assento, e é rotulado do zero.

**Riscos:**

| Risco | Mitigação |
| --- | --- |
| Uma única reunião (4 ciclos correlacionados): MAE fraco estatisticamente | Ênfase nas métricas por imagem (centenas de pessoas). Capturar mais uma reunião se possível. |
| Pessoas invisíveis em todas as vistas ficam fora do gabarito também | Declarar o gabarito como "pessoas visíveis". Numa próxima captura, contar as pessoas na porta para ter o total real. |
| Gabarito enviesado a favor de um método | Rotular do zero, sem detecções de nenhum método na tela |
| Qwen3-VL-4B lento ou impreciso em 6 GB | Limitar a resolução por bloco (`max_pixels`). No experimento YOLO + multimodal, o VLM vê só recortes pequenos, o que é barato. Se o grounding falhar no fundo da sala, isso é um resultado do experimento multimodal, não um bloqueio. |
| Erro de casamento em fileiras densas nas vistas amplas | Medido pela métrica de deduplicação (0, 1, 2+ vezes) |
| Calibração presa aos presets | Recalibrar se alguém salvar de novo um preset `COUNT_` |
| LGPD | Imagens só locais. Figuras da apresentação com rostos borrados ou sobre a sala vazia. Conferir se o rotulador de assentos no claude.ai recebeu imagens com pessoas. |
