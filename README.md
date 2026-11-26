# count-people

Conta quantas pessoas estão no auditório durante uma reunião, a partir de snapshots da câmera PTZ da sala, sem contar duas vezes quem aparece em mais de uma vista. Compara um detector convolucional (YOLO) com um modelo multimodal pequeno (Qwen3-VL-4B) na mesma tarefa.

## Pipeline

Plano v2 (2026-11-22). Todas as etapas trabalham sobre as mesmas doze vistas fixas da câmera: os presets `COUNT_A` a `COUNT_L`.

```
12 imagens ─► detecção (intercambiável) ─► detections.csv ─► deduplicação ─► total
```

| Etapa | O que faz | Situação |
|---|---|---|
| 1. Pegar imagens | Passa a câmera por cada preset `COUNT_` e salva um snapshot de cada um | Pronta: `capture_presets.py` |
| 2. Detecção | Acha as pessoas em cada vista. Três experimentos: YOLO, Qwen3-VL-4B, YOLO + Qwen3-VL-4B | YOLO rodando em [`occupancy/yolo/`](occupancy/yolo/README.md); multimodal escrito em `occupancy/multimodal/`, a validar |
| 3. Deduplicação | Conta cada pessoa uma vez, com as homografias entre vistas | Pronta: `occupancy/dedup.py` |
| 4. Avaliação | Compara cada experimento com o gabarito por pessoa | Avaliador e ferramenta de gabarito prontos em `evaluation/`; falta rotular |

Na reunião de 22/10, contra o primeiro gabarito, o YOLO erra o total por 0 a 10 pessoas (124 contra 124 e 115 contra 125 nos ciclos de teste), contra 46 a 58 a mais somando as vistas. Detalhes, métricas e decisões: [docs/pipeline.md](docs/pipeline.md). Os arquivos que ligam uma etapa à outra: [docs/formats.md](docs/formats.md).

## Equipe

Quatro papéis, um por pessoa. Cada papel cuida das próprias pastas e entrega um tipo de arquivo, e os outros trabalham a partir do formato desse arquivo.

| Papel | Responsável | Entrega |
|---|---|---|
| A · Captura e avaliação | @jcconnects | Imagens de reunião, avaliação e tabela final |
| B · Gabarito | a definir | `evaluation/groundtruth/` |
| C · Trilha YOLO | a definir | `results/yolo/<run>/detections.csv` |
| D · Trilha multimodal | a definir | `results/qwen/` e `results/yolo_qwen/` |

As tarefas estão nas [issues](https://github.com/jcconnects/count-people/issues), com uma label por papel e um milestone por fase, e no [quadro do projeto](https://github.com/users/jcconnects/projects/1). Papéis, fases e regras de trabalho: [docs/team.md](docs/team.md).

## Início rápido

A captura, a deduplicação, o avaliador e a ferramenta de gabarito precisam só de Python 3, sem pacotes. A detecção precisa de uma GPU local, onde os modelos rodam.

```bash
python3 capture_presets.py                          # todos os presets COUNT_ -> snapshots/<timestamp>/
python3 capture_presets.py COUNT_A COUNT_F          # só estes
python3 capture_presets.py --return-to Palcogeral   # deixa a câmera na vista do palco ao terminar
```

Uma execução leva cerca de 55 segundos e grava `COUNT_X.jpg` para cada preset, mais um `manifest.json`.

```bash
python -m venv .venv                                                    # uma vez
.venv/Scripts/python -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128
.venv/Scripts/python -m pip install -r occupancy/yolo/requirements.txt -r occupancy/multimodal/requirements.txt

.venv/Scripts/python -X utf8 occupancy/yolo/count_room.py               # YOLO: detecta e conta cada ciclo
python evaluation/annotator/backend/app.py                               # gabarito, no navegador (veja evaluation/annotator/README.md)
python -X utf8 evaluation/evaluate.py results/yolo                       # avaliação nos ciclos de desenvolvimento
```

## Antes de mover a câmera

A câmera não é só nossa: o auditório a usa para filmar eventos, e uma captura gira a câmera por doze posições.

- Confira antes se ela está livre: abra `http://192.168.50.205:2000/snapshot/PROFILE_000` e veja se não há evento acontecendo.
- Devolva a câmera ao terminar, com `--return-to <preset>`.
- Não altere nem apague os presets do auditório (`Palcogeral`, `TRIBUNA`, `MESA`, …). Só os presets `COUNT_` são deste projeto.

Detalhes da câmera: [docs/camera.md](docs/camera.md).

## Dados e privacidade

Snapshots tirados durante reuniões mostram pessoas identificáveis, o que os torna dados pessoais pela LGPD.

- `snapshots/` fica fora do git. Compartilhe capturas pelo armazenamento privado da equipe, nunca pelo repositório.
- O produto final é uma contagem por reunião. Não guarde imagens de reunião por mais tempo do que a análise exige.
- As imagens são processadas só localmente, na GPU da equipe. Nenhuma vai para API externa de IA.

## Repositório

| Caminho | |
|---|---|
| `capture_presets.py` | Etapa 1: um snapshot por preset `COUNT_` |
| `docs/camera.md` | A câmera: endpoints, presets, peculiaridades |
| `docs/command-reference.md` | Todos os comandos que a câmera aceita, com seus parâmetros |
| `docs/pipeline.md` | As etapas em detalhe, as métricas e as decisões |
| `docs/yolo-results.md` | Resultados da trilha YOLO: método, números e limitações |
| `docs/experimentos.md` | Experimentos, configurações, resultados e roteiro do pôster |
| `docs/formats.md` | Os formatos de arquivo entre as etapas |
| `docs/team.md` | Papéis, fases e regras de trabalho da equipe |
| `occupancy/yolo/` | Detecção YOLO, calibração das vistas e a interface `viewer.py` |
| `occupancy/multimodal/` | Detecção com o Qwen3-VL-4B: grounding (`ground.py`) e verificação dos recortes do YOLO (`verify.py`) |
| `occupancy/dedup.py` | Deduplicação entre vistas, comum a todos os métodos |
| `evaluation/` | Avaliador (`evaluate.py`), divisão dos ciclos e o gabarito |
| `evaluation/annotator/` | Rotulador local do gabarito: um ponto por pessoa em cada vista, ligado entre as vistas |
| `docs/pipeline.excalidraw` | Fonte do esboço original, de antes do plano v2 |
| `snapshots/` | Saída das capturas (fora do git) |
| `CLAUDE.md` | Contexto do projeto para o Claude Code |
