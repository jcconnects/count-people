# Equipe

Quatro papéis, um por pessoa, montados sobre o plano v2 ([pipeline.md](pipeline.md)): captura e avaliação, gabarito, e os dois métodos de detecção. Os papéis se encontram apenas pelos arquivos descritos em [formats.md](formats.md). Cada pessoa trabalha a partir desses formatos, com dados provisórios enquanto os reais não existem, sem esperar o código dos outros.

> Proposta de 2026-11-22, a confirmar no PR do plano v2: o papel B deixa o mapa de cadeiras, que saiu do plano, e passa a cuidar do gabarito, que virou o caminho crítico.

```mermaid
flowchart LR
  A1["A · Captura"] -->|"snapshots/"| C["C · YOLO"]
  A1 -->|"snapshots/"| D["D · Multimodal"]
  A1 -->|"snapshots/"| B["B · Gabarito"]
  C -->|"detections.csv (pré-preenchimento)"| B
  C -->|"detections.csv"| A2["A · Avaliação"]
  D -->|"detections.csv"| A2
  B -->|"groundtruth/"| A2
```

Cada seta é um arquivo que um papel escreve e outro lê. C e D escrevem o mesmo `detections.csv`, e a deduplicação e o avaliador são os mesmos para os dois, então só a detecção muda entre os experimentos.

## Papéis

| Papel | Responsável | Pastas |
|---|---|---|
| A · Captura e avaliação | @jcconnects | `capture_presets.py`, `evaluation/evaluate.py`, `evaluation/splits.json` |
| B · Gabarito | a definir | `evaluation/annotate.py`, `evaluation/annotate/`, `evaluation/groundtruth/` |
| C · Trilha YOLO | a definir | `occupancy/yolo/`, `occupancy/dedup.py` |
| D · Trilha multimodal | a definir | `occupancy/multimodal/` |

### A · Captura e avaliação

Fornece as imagens, avalia os três experimentos e produz a tabela final.

- É a única pessoa que move a câmera e o contato da equipe com o pessoal do auditório.
- Planeja as próximas capturas (uma segunda reunião fortaleceria o MAE) e guarda as imagens no armazenamento privado da equipe.
- Mantém o avaliador e a divisão dos ciclos: desenvolvimento para ajustar, teste reservado para a tabela final.
- Roda os três experimentos nos ciclos de teste e monta a tabela final: erro por vista, casos de falha e custo.
- É o segundo anotador do ciclo das 19h43, rotulando do zero, para medir o erro humano e o viés do pré-preenchimento.

### B · Gabarito

Diz quantas pessoas havia de fato, e onde, em cada ciclo rotulado.

- Mantém a ferramenta de rotulagem (`evaluation/annotate.py`): local, só em 127.0.0.1, com os fantasmas projetados entre as vistas.
- Rotula os ciclos da tabela em [pipeline.md](pipeline.md#4-avaliação-pronta-falta-o-gabarito), começando pelo das 19h43, com o pré-preenchimento do YOLO.
- Marca `em pé` e `dúvida`, e só marca uma vista como conferida depois de passar por todas as pessoas dela.

### C · Trilha YOLO

- Mantém a detecção YOLO, a calibração das vistas e a deduplicação comum (`occupancy/dedup.py`).
- Gera o pré-preenchimento do gabarito (`count_room.py` nos ciclos de 22/10).
- Ajusta limiares (confiança, sentado ou em pé por vista) só nos ciclos de desenvolvimento.

### D · Trilha multimodal

- Roda o Qwen3-VL-4B em 4 bits na GPU e mede VRAM e tempo por bloco (`bench.py`, com imagens sintéticas).
- Faz os dois experimentos: grounding em blocos (`ground.py`) e verificação dos recortes do YOLO (`verify.py`).
- Mantém os prompts versionados no repositório, iguais para todas as vistas.

As trilhas rodam só localmente. Nenhuma imagem de reunião vai para API externa de IA.

## Começar antes das entradas existirem

| Entrada | Quem faz | Quem precisa | Provisório até existir |
|---|---|---|---|
| Imagens de reunião | A | B, C, D | Os 4 ciclos de 22/10, já em `snapshots/` |
| Detecções do YOLO | C | B, A | Já existem para os 8 ciclos |
| Gabarito | B | A, C, D | Um ciclo sintético (pessoas projetadas pela calibração), suficiente para testar o avaliador |

## Fases

Cada fase é um milestone no GitHub.

1. **Gabarito.** B rotula 19h43 e 20h01; A rotula 19h43 do zero. C gera o pré-preenchimento.
2. **Experimentos.** C e D ajustam nos ciclos de desenvolvimento; D valida o Qwen3-VL-4B na GPU.
3. **Teste.** B rotula 20h27, 20h32 e os três ciclos de 01/10. A roda os três experimentos nos ciclos de teste.
4. **Entrega.** Tabela final, demonstração no `viewer.py`, texto e apresentação com imagens anonimizadas.

## Como usamos o GitHub

- **Issues.** Uma por tarefa. Cada papel tem uma issue principal com as tarefas dele como sub-issues, e o PR do plano v2 reúne as mudanças de formato.
- **Labels.** Uma por papel (`A: captura e avaliação`, `B: gabarito`, `C: trilha YOLO`, `D: trilha multimodal`), `formato` para o que toca um formato, e `desbloqueia` para o que outros papéis esperam, que deve vir primeiro.
- **Milestones.** Um por fase, na ordem acima.
- **Dependências.** Quando uma tarefa espera outra, a issue marca a outra como "blocked by". Antes de esperar, veja se a tabela acima já tem um provisório.
- **Pull requests.** Um PR por tarefa, com `Closes #N` na descrição para fechar a issue no merge. Um PR que muda um formato precisa da aprovação dos papéis que leem aquele arquivo.
- **Quadro.** O [projeto count-people](https://github.com/users/jcconnects/projects/1) mostra todas as issues em Todo, In Progress e Done. Mova o cartão para In Progress ao começar; ele vai para Done sozinho quando o PR que fecha a issue entra. Ao criar uma issue nova, escolha o projeto `count-people` no campo Projects.

## Regras

- Só A move a câmera. Quem precisar de uma captura pede para A. As regras de "Antes de mover a câmera", no [README](../README.md), valem para todos.
- Imagens de reunião mostram pessoas identificáveis, o que as torna dados pessoais pela LGPD. Ficam no armazenamento privado e em `snapshots/`, fora do git. O gabarito e as detecções têm só coordenadas e podem ir para o repositório.
- Cada papel trabalha nas próprias pastas, então os PRs raramente se chocam:

  ```
  capture_presets.py        A  só biblioteca padrão
  evaluation/evaluate.py    A  só biblioteca padrão
  evaluation/annotate*      B  só biblioteca padrão
  evaluation/groundtruth/   B
  occupancy/dedup.py        C  só biblioteca padrão, usado por todos
  occupancy/yolo/           C  requirements.txt próprio
  occupancy/multimodal/     D  requirements.txt próprio
  ```

- Cada papel mantém atualizada a sua etapa em [pipeline.md](pipeline.md).
