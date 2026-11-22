# count-people

Conta quantas pessoas estão sentadas no auditório durante uma reunião, a partir de snapshots da câmera PTZ da sala.

![Esboço do pipeline](docs/pipeline.png)

## Pipeline

O esboço acima é o plano. Todas as etapas trabalham sobre as mesmas doze vistas fixas da câmera: os presets `COUNT_A` a `COUNT_L`.

| Etapa | O que faz | Situação |
|---|---|---|
| 1. Pegar imagens | Passa a câmera por cada preset `COUNT_` e salva um snapshot de cada um | Pronta: `capture_presets.py` |
| 2. Mapa de cadeiras (*processar imagens e delimitar cada cadeira*) | Marca a região de cada cadeira numa imagem do auditório vazio, em cada vista | Não iniciada |
| 3. Ocupação (*decidir se cada cadeira está ocupada*) | Decide, para cada região de cadeira, se há alguém sentado, com duas trilhas de IA: um detector YOLO e um modelo multimodal pequeno, os dois rodando na GPU da equipe | Em andamento: contagem da sala com YOLO, sem mapa, em [`occupancy/yolo/`](occupancy/yolo/README.md) |

Entradas, saídas, abordagens candidatas e os problemas já vistos em capturas reais: [docs/pipeline.md](docs/pipeline.md). Os arquivos que ligam uma etapa à outra: [docs/formats.md](docs/formats.md).

## Equipe

Quatro papéis, um por pessoa. Cada papel cuida das próprias pastas e entrega um tipo de arquivo, e os outros trabalham a partir do formato desse arquivo.

| Papel | Responsável | Entrega |
|---|---|---|
| A · Captura e avaliação | @jcconnects | Referências vazias, imagens de reunião, gabarito, avaliação e contagem final |
| B · Mapa de cadeiras | a definir | `chairmap/` |
| C · Trilha YOLO | a definir | `results/<run>/yolo.csv` |
| D · Trilha multimodal | a definir | `results/<run>/multimodal.csv` |

As tarefas estão nas [issues](https://github.com/jcconnects/count-people/issues), com uma label por papel e um milestone por fase, e no [quadro do projeto](https://github.com/users/jcconnects/projects/1). Papéis, fases e regras de trabalho: [docs/team.md](docs/team.md).

## Início rápido

A captura precisa de Python 3 (sem pacotes) e de uma máquina na rede do auditório. A etapa 2 só precisa das imagens capturadas; a etapa 3 precisa delas e de uma GPU local, onde os modelos rodam.

```bash
python3 capture_presets.py                          # todos os presets COUNT_ -> snapshots/<timestamp>/
python3 capture_presets.py COUNT_A COUNT_F          # só estes
python3 capture_presets.py --return-to Palcogeral   # deixa a câmera na vista do palco ao terminar
```

Uma execução leva cerca de 90 segundos e grava `COUNT_X.jpg` para cada preset, mais um `manifest.json`.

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
| `docs/pipeline.md` | As etapas em detalhe |
| `docs/yolo-results.md` | Resultados da trilha YOLO: método, números e limitações |
| `docs/formats.md` | Os formatos de arquivo entre as etapas |
| `docs/team.md` | Papéis, fases e regras de trabalho da equipe |
| `occupancy/yolo/` | Etapa 3, trilha YOLO: contagem da sala, com cada pessoa contada uma vez entre as vistas |
| `evaluation/annotator/` | Rotulador local do gabarito: um ponto por pessoa em cada vista, ligado entre as vistas |
| `docs/pipeline.excalidraw` | Fonte do esboço. Abra em excalidraw.com para editar e exporte de novo o `pipeline.png` |
| `snapshots/` | Saída das capturas (fora do git) |
| `CLAUDE.md` | Contexto do projeto para o Claude Code |
