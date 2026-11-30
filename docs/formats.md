# Formatos

Os quatro papéis da equipe ([team.md](team.md)) se encontram apenas por estes arquivos. Cada um trabalha a partir do formato, com dados provisórios enquanto os reais não existem, sem esperar o código dos outros.

Um formato só muda por pull request aprovado pelos papéis que leem aquele arquivo.

| Formato | Quem escreve | Quem lê |
|---|---|---|
| [Execução de captura](#execução-de-captura) | A | B, C, D |
| [Detecções](#detecções) | C, D | A |
| [Gabarito](#gabarito) | B | A, e C e D no subconjunto de desenvolvimento |
| [Divisão dos ciclos](#divisão-dos-ciclos) | A | todos |

Até 2026-11-22 havia também um mapa de cadeiras (`chairmap/`) e um resultado por cadeira. Saíram com o plano v2: a contagem deduplica por pessoa, com as homografias entre vistas, e não precisa saber onde estão as cadeiras ([pipeline.md](pipeline.md)).

## Execução de captura

```
snapshots/<run>/COUNT_X.jpg    1920×1080, armazenamento privado
snapshots/<run>/manifest.json  IDs dos presets, horários, se cada imagem estabilizou
```

- `capture_presets.py` já escreve isto.
- `<run>` é o horário da captura, no formato `YYYYMMDD_HHMMSS`. Um ciclo é uma execução: as 12 vistas do mesmo momento.
- Imagens de reunião e de sessão encenada mostram pessoas e nunca vão para o repositório.

## Detecções

Todo método escreve o mesmo arquivo, `results/<método>/<run>/detections.csv`, com uma linha por pessoa detectada em cada vista:

```
view,x1,y1,x2,y2,px,py,score
COUNT_B,812,604,890,708,851,630,0.93
COUNT_I,,,,,1204,388,1.00
```

- `x1..y2`: caixa em pixels da imagem de 1920×1080. Fica vazia nos métodos que só devolvem pontos (o modelo multimodal apontando cabeças).
- `px,py`: ponto-âncora, que deve ser o mesmo ponto 3D em todas as vistas. O YOLO usa o meio dos ombros (também no experimento YOLO + multimodal); o modelo multimodal usa o ponto da cabeça que devolve.
- `score`: de 0 a 1, ou 1 quando o método não dá confiança.
- Ao lado, opcional, `cost.json`: `{"seconds": ..., "vram_peak_mb": ...}` da execução, lido pela métrica de custo.

Métodos e pastas: `results/yolo/`, `results/qwen/` (multimodal) e `results/yolo_qwen/` (YOLO + multimodal). A deduplicação (`occupancy/dedup.py`) e o avaliador (`evaluation/evaluate.py`) leem só este arquivo, então trocar o método não muda o resto. O arquivo tem só coordenadas; as imagens anotadas em `results/` ficam fora do git.

## Gabarito

`evaluation/groundtruth/<run>/<anotador>.json`, escrito pelo [rotulador](../evaluation/annotator/README.md) (`evaluation/annotator/`), sempre do zero:

```json
{
 "format": 1, "run": "20261022_194351", "annotator": "francisco", "image_size": [1920, 1080],
 "views_done": ["COUNT_A", "COUNT_B"],
 "people": [
  {"id": 1, "standing": false, "uncertain": false,
   "points": {"COUNT_A": {"x": 812.0, "y": 604.0}, "COUNT_I": {"x": 1204.0, "y": 388.0}}}
 ],
 "updated_at": "2026-11-22T17:21:08+00:00"
}
```

- Uma pessoa por objeto, com um ponto no centro da cabeça em cada vista em que aparece. O `id` só precisa ser único no arquivo. O total do ciclo é o número de pessoas.
- Conta toda pessoa que aparece, sentada ou em pé, inclusive na mesa do fundo e cortada pela borda, desde que a cabeça esteja visível.
- `standing`: em pé. `uncertain`: o anotador não tem certeza de que é uma pessoa; o avaliador não conta essas nem como acerto nem como erro.
- `views_done`: vistas que o anotador conferiu por inteiro. Só elas são avaliadas, e o total do ciclo só é comparado com as 12 conferidas.
- Tem só coordenadas e pode ir para o repositório. O das execuções de teste também, porque os limiares não são ajustados nelas (veja a divisão abaixo).

## Divisão dos ciclos

`evaluation/splits.json` diz qual ciclo serve para quê, por prefixo do nome:

```json
{"dev": ["20261022_1943", "20261022_2001"],
 "test": ["20261001_1823", "20261001_1855", "20261001_1907", "20261022_2027", "20261022_2032", "20261126_2006"]}
```

- `dev`: limiares e parâmetros só são ajustados aqui.
- `test`: reservado para a tabela final. Ninguém ajusta nada olhando para ele. Junta a sala quase vazia (01/10), dois ciclos de 22/10 e um de outra reunião (26/11), num MAE só.
