# count-people

Conta quantas pessoas estão no auditório durante uma reunião, a partir de snapshots da câmera PTZ da sala, sem contar duas vezes quem aparece em mais de uma vista. Compara um detector convolucional (YOLO) com modelos multimodais (Qwen) na mesma tarefa, sozinhos e combinados.

Trabalho final da disciplina Visão Computacional (INE410159, UFSC), semestre 2026.2.

## Pipeline

Plano v2 (2026-11-22). Todas as etapas trabalham sobre as mesmas doze vistas fixas da câmera: os presets `COUNT_A` a `COUNT_L`.

```
12 imagens ─► detecção (intercambiável) ─► detections.csv ─► deduplicação ─► total
```

| Etapa | O que faz | Situação |
|---|---|---|
| 1. Pegar imagens | Passa a câmera por cada preset `COUNT_` e salva um snapshot de cada um | Pronta: `capture_presets.py` |
| 2. Detecção | Acha as pessoas em cada vista. Três experimentos: YOLO, Qwen sozinho e YOLO + Qwen | Feita: [`occupancy/yolo/`](occupancy/yolo/README.md) e `occupancy/multimodal/` |
| 3. Deduplicação | Conta cada pessoa uma vez, com as homografias entre vistas | Pronta: `occupancy/dedup.py` |
| 4. Avaliação | Compara cada experimento com o gabarito por pessoa | Feita: 8 ciclos rotulados de 12 vistas (950 cabeças), de duas reuniões, e teste rodado uma vez, com `evaluation/` |

Detalhes das etapas, métricas e decisões: [docs/pipeline.md](docs/pipeline.md). Os arquivos que ligam uma etapa à outra: [docs/formats.md](docs/formats.md).

## Resultados

Nos seis ciclos de teste (01/10, com a sala quase vazia; 22/10 às 20h27 e 20h32; e 26/11 às 20h06, de outra reunião; de 1 a 125 pessoas), com tudo escolhido antes nos ciclos de desenvolvimento:

| Método | Erro médio no total (MAE) | F1 por imagem |
|---|---|---|
| Soma das 12 vistas do YOLO ajustado, sem deduplicar | 29,5 | – |
| YOLO antes do ajuste | 7,2 | 0,88 |
| YOLO ajustado | 2,5 | 0,93 |
| Qwen3.5-4B sozinho | 31,7 | 0,68 |
| Qwen3.8-27B sozinho | 13,7 | 0,74 |
| YOLO + Qwen3.5-4B | 2,2 | 0,93 |
| YOLO + Qwen3.8-27B | 2,3 | 0,93 |

- A deduplicação entre vistas é o que mais pesa: somar as vistas erra por 29,5 pessoas por ciclo (44 a 66 nos ciclos cheios), e contar cada pessoa uma vez leva o erro a 2,5.
- O YOLO ajustado é o melhor custo-benefício. O Qwen sozinho perde para ele, e YOLO + Qwen empata com ele.
- O erro que sobra é gente em pé: às 20h32, com 28 pessoas em pé, os métodos com YOLO deixam de contar 20 a 22 pessoas.
- No ciclo de teste da outra reunião (26/11, 111 pessoas), a ordem se repete: YOLO 0, YOLO + Qwen +1, Qwen sozinho +26 e +53, soma das vistas +64.
- O desenvolvimento e dois dos três ciclos cheios de teste vêm da mesma reunião, então o teste ainda é otimista para outras reuniões.

Configurações, tabelas completas, limitações e como reproduzir: [docs/experimentos.md](docs/experimentos.md). Em 26/11 foram capturados 13 ciclos de outra reunião: o das 20h06 tem gabarito e é um dos ciclos de teste, e os outros 12, sem gabarito, mostram a lotação ao longo do evento.

## Modelos

Nenhuma rede foi treinada pela equipe; todas são pré-treinadas e públicas.

| Modelo | Uso | Onde está |
|---|---|---|
| YOLO26m-pose (Ultralytics 8.4), pré-treinado no COCO | Detecta as pessoas, com 17 pontos do corpo | [docs.ultralytics.com/models/yolo26](https://docs.ultralytics.com/models/yolo26/). O `count_people.py` baixa o `yolo26m-pose.pt` na primeira execução, para `occupancy/yolo/weights/` |
| Qwen3.5-4B e Qwen3.8-27B, em Q4_K_M | Grounding (`ground.py`) e verificação dos recortes do YOLO (`verify.py`) | [`qwen3.5:4b`](https://ollama.com/library/qwen3.5) e [`qwen3.8:27b`](https://ollama.com/library/qwen3.8) na biblioteca do Ollama, servidos pelo Ollama da universidade |
| Qwen3-VL-4B-Instruct, em 4 bits | Primeira tentativa, na GPU local, abandonada por levar ~50 min por ciclo | [Qwen/Qwen3-VL-4B-Instruct](https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct) no Hugging Face |

## Uso de IA generativa

A disciplina pede que o uso de IA generativa seja declarado. A equipe usou o Claude Code (Anthropic), com os modelos Claude Opus 5.5 e Claude Sonnet 5.5, para:

- escrever e revisar código: captura, deduplicação, avaliação, rotulador, ajustes do YOLO e cliente do Ollama;
- levantar os comandos da câmera ([docs/command-reference.md](docs/command-reference.md));
- redigir a documentação e as mensagens de commit;
- montar os esqueletos do relatório, do pôster e dos slides.

O gabarito foi rotulado à mão pela equipe, no rotulador. O que cada parte do código faz está explicado em [docs/pipeline.md](docs/pipeline.md), [docs/experimentos.md](docs/experimentos.md), nos READMEs das pastas e, arquivo por arquivo, na seção Uso de IA generativa do relatório.

## Equipe

| Integrante | GitHub | Principais contribuições |
|---|---|---|
| Anderson Simioni Assunção | [@andersonsimioni](https://github.com/andersonsimioni) | Primeira versão da trilha YOLO: detecção, calibração das vistas e `viewer.py` |
| Francisco Bortolanza | [@franciscobortolanza](https://github.com/franciscobortolanza) | Rotulador, gabarito, experimentos multimodais e documentação dos resultados |
| João Pedro Schmidt Cordeiro | [@jcconnects](https://github.com/jcconnects) | Câmera e captura (`capture_presets.py`, `docs/camera.md`) e as capturas das reuniões |
| Leonardo Fonseca Franchini | [@Leoffran](https://github.com/Leoffran) | Plano v2, deduplicação, ajuste do YOLO e gabarito |

Papéis, fases e regras de trabalho: [docs/team.md](docs/team.md). Prazos, regras do Moodle e o que falta na entrega: [docs/entrega.md](docs/entrega.md). Quem usa o Claude Code tem skills para cada parte da entrega, a começar por `/delivery-guide`.

## Início rápido

A captura, a deduplicação e o avaliador precisam só de Python 3, sem pacotes. O rotulador precisa também de Node 18+ e de alguns pacotes ([evaluation/annotator/README.md](evaluation/annotator/README.md)). O YOLO roda na máquina local, com GPU ou só CPU; o Qwen, num servidor Ollama (`OLLAMA_URL` no `.env`).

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

No Linux e no macOS, use `.venv/bin/python` no lugar de `.venv/Scripts/python`; no macOS, instale o `torch` sem o `--index-url`, que é o de CUDA. Os comandos dos três experimentos estão em [docs/experimentos.md](docs/experimentos.md#como-reproduzir).

O relatório e o pôster são escritos em [Typst](https://typst.app), e as tabelas e os gráficos saem direto dos CSVs de `results/`:

```bash
typst compile --root . --font-path report/fonts report/relatorio.typ   # -> report/relatorio.pdf
typst compile --root . --font-path report/fonts report/poster.typ      # pôster A1 -> report/poster.pdf
```

Com `typst watch` no lugar de `compile`, o PDF é refeito a cada vez que o arquivo é salvo. Para a versão entregue, com as fotos anonimizadas de `docs/imgs/entrega/` (fora do git), acrescente `--input photos=1`; sem ele, desenhos ocupam o lugar das fotos.

Os slides são feitos com o [open-slide](https://open-slide.dev), em React, no deck `slides/slides/count-people/`. Precisam do Node 20.19+ ou 22.12+:

```bash
cd slides && npm install && npm run dev   # edita e apresenta no navegador
```

A exportação para PPTX ou PDF é pelo ícone de download na barra de cima do deck.

## Antes de mover a câmera

A câmera não é só nossa: o auditório a usa para filmar eventos, e uma captura gira a câmera por doze posições.

- Confira antes se ela está livre: abra `http://192.168.50.205:2000/snapshot/PROFILE_000` e veja se não há evento acontecendo.
- Devolva a câmera ao terminar, com `--return-to <preset>`.
- Não altere nem apague os presets do auditório (`Palcogeral`, `TRIBUNA`, `MESA`, …). Só os presets `COUNT_` são deste projeto.

Detalhes da câmera: [docs/camera.md](docs/camera.md).

## Dados e privacidade

Snapshots tirados durante reuniões mostram pessoas identificáveis, o que os torna dados pessoais pela LGPD.

- `snapshots/` fica fora do git. Compartilhe capturas pelo armazenamento privado da equipe, nunca pelo repositório.
- Do dataset, o repositório traz só coordenadas: o gabarito (`evaluation/groundtruth/`) e as detecções de cada método (`results/`). As imagens não são publicadas.
- O produto final é uma contagem por reunião. Não guarde imagens de reunião por mais tempo do que a análise exige.
- O YOLO roda na máquina da equipe, e o Qwen no servidor Ollama da universidade. Nenhuma imagem vai para API externa de IA, e as estatísticas de uso do Ultralytics ficam desligadas.

## Repositório

| Caminho | |
|---|---|
| `capture_presets.py` | Etapa 1: um snapshot por preset `COUNT_` |
| `docs/camera.md` | A câmera: endpoints, presets, peculiaridades |
| `docs/command-reference.md` | Todos os comandos que a câmera aceita, com seus parâmetros |
| `docs/pipeline.md` | As etapas em detalhe, as métricas e as decisões |
| `docs/plano-trabalho.md` | Plano v2: experimentos, métricas, situação, pendências e riscos |
| `docs/yolo-results.md` | Resultados da trilha YOLO: método, números e limitações |
| `docs/experimentos.md` | Experimentos, configurações, resultados e roteiro do pôster |
| `docs/formats.md` | Os formatos de arquivo entre as etapas |
| `docs/team.md` | Papéis, fases e regras de trabalho da equipe |
| `docs/entrega.md` | Entrega da disciplina: prazos, regras do Moodle e onde fica cada tarefa |
| `occupancy/yolo/` | Detecção YOLO, calibração das vistas e a interface `viewer.py` |
| `occupancy/multimodal/` | Detecção com o Qwen: grounding (`ground.py`) e verificação dos recortes do YOLO (`verify.py`) |
| `occupancy/dedup.py` | Deduplicação entre vistas, comum a todos os métodos |
| `evaluation/` | Avaliador (`evaluate.py`), divisão dos ciclos e o gabarito |
| `evaluation/annotator/` | Rotulador local do gabarito: um ponto por pessoa em cada vista, ligado entre as vistas |
| `results/` | Detecções, contagens e avaliação de cada método, só com coordenadas |
| `report/` | Relatório e pôster em Typst, com tabelas e gráficos lidos de `results/` |
| `slides/` | Slides da apresentação, no open-slide |
| `docs/pipeline.excalidraw` | Fonte do esboço original, de antes do plano v2 |
| `snapshots/` | Saída das capturas (fora do git) |
| `CLAUDE.md` | Contexto do projeto para o Claude Code |
| `.claude/skills/` | Skills do Claude Code para terminar e apresentar a entrega |
