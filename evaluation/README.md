# Avaliação e gabarito

O avaliador usa só a biblioteca padrão do Python. Formatos: [docs/formats.md](../docs/formats.md#gabarito). Métricas: [docs/pipeline.md](../docs/pipeline.md#4-avaliação-pronta-falta-o-gabarito).

## Rotular

Com o rotulador local em [`annotator/`](annotator/README.md) (Vite + React + FastAPI, só em 127.0.0.1), sempre do zero. Ele grava `evaluation/groundtruth/<run>/<anotador>.json`.

Só marque uma vista como conferida depois de passar por todas as pessoas dela: o avaliador ignora as vistas não conferidas.

## Avaliar (`evaluate.py`)

```bash
python -X utf8 evaluation/evaluate.py results/yolo                                         # ciclos de desenvolvimento
python -X utf8 evaluation/evaluate.py results/yolo results/qwen results/yolo_qwen --split test   # tabela final
```

Escreve `results/<método>/evaluation/<split>_views.csv` e `<split>_runs.csv` e imprime o resumo. A divisão dos ciclos está em `splits.json`; ajuste limiares só no `dev`.
