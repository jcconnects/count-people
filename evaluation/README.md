# Avaliação e gabarito

Tudo aqui usa só a biblioteca padrão do Python. Formatos: [docs/formats.md](../docs/formats.md#gabarito). Métricas: [docs/pipeline.md](../docs/pipeline.md#4-avaliação-pronta-falta-o-gabarito).

## Rotular (`annotate.py`)

```bash
python -X utf8 evaluation/annotate.py --annotator francisco          # pré-preenchido pelo YOLO
python -X utf8 evaluation/annotate.py --annotator ana --prefill none # do zero (segundo anotador das 19h43)
```

Abre no navegador uma página local (porta 8790 em diante, só em 127.0.0.1). As imagens vêm de `snapshots/` e não saem da máquina.

- Clique numa cabeça para marcar. Quem já foi marcado em outra vista aparece como **fantasma** (círculo vazado), projetado pela calibração; clicar nele, ou perto dele, liga o ponto à mesma pessoa.
- Arraste um ponto para movê-lo, arraste o fundo para mover a imagem, roda do mouse para zoom.
- `E` em pé, `D` dúvida, `U` desliga o ponto da pessoa, `Del` apaga, `C` marca a vista como conferida, `Ctrl+Z` desfaz, `←` `→` trocam de vista.
- Laranja é ponto do pré-preenchimento ainda não mexido; azul, marcado ou movido à mão.
- Salva sozinho em `evaluation/groundtruth/<run>/<anotador>.json`. O pré-preenchimento lê `results/yolo/<run>/detections.csv`: rode `occupancy/yolo/count_room.py` antes.

Só marque uma vista como conferida depois de passar por todas as pessoas dela: o avaliador ignora as vistas não conferidas.

## Avaliar (`evaluate.py`)

```bash
python -X utf8 evaluation/evaluate.py results/yolo                                         # ciclos de desenvolvimento
python -X utf8 evaluation/evaluate.py results/yolo results/qwen results/yolo_qwen --split test   # tabela final
```

Escreve `results/<método>/evaluation/<split>_views.csv` e `<split>_runs.csv` e imprime o resumo. A divisão dos ciclos está em `splits.json`; ajuste limiares só no `dev`.
