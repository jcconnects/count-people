# Entrega da disciplina

Visão Computacional (INE410159), UFSC, 2026.2. Tudo vai pelo Moodle, nas tarefas do **Grupo 1**: basta um integrante enviar, e a nota vale para os quatro.

| Quando | O quê |
|---|---|
| Terça, 01/12, 12:00 | Prazo das cinco tarefas no Moodle |
| Quarta, 02/12 | Sessão de pôsteres, presencial |

## As cinco tarefas

| Tarefa | O que o Moodle pede | Onde está | Como gerar |
|---|---|---|---|
| Relatório | PDF de 10 a 20 páginas, com links para o dataset, o código (e a rede), os slides no Google Slides e o vídeo no YouTube. O PDF do pôster vai junto, nesta mesma tarefa | `report/relatorio.typ` | `typst compile --root . --font-path report/fonts --input photos=1 report/relatorio.typ` |
| Código | .zip do repositório, dizendo de onde vem a rede neural usada | O repositório; a rede está na seção Modelos do README | Com tudo já na `main`: `git fetch && git archive --format=zip -o count-people.zip origin/main` |
| Slides | PPTX ou ODP, mais o link do Google Slides. O último slide traz os links do YouTube e do GitHub | `slides/slides/count-people/`; no [Google Slides](https://docs.google.com/presentation/d/1C3vRMyPC4mGWCsL5JQO5OiltwhcO_fJB/edit?usp=sharing) | Exportar o image PPTX pela barra do deck e abrir no Google Slides (skill `finish-slides`) |
| Vídeo | MP4 em 1920×1080 e H.265 (`-crf 28`), com o grupo apresentando os slides e exemplos de uso do código. A tela final mostra o endereço do vídeo no YouTube | No YouTube, [youtu.be/1TfBZCvtDVU](https://youtu.be/1TfBZCvtDVU); o arquivo fica fora do repositório | Passos na skill `record-video` |
| Pôster | PDF A1, em duas colunas | `report/poster.typ` | `typst compile --root . --font-path report/fonts --input photos=1 report/poster.typ` (com as fotos de `docs/imgs/entrega/`) |

Slides e pôster têm regras visuais: Roboto em todo o texto (outra fonte só numa marca do próprio trabalho, como o logotipo `count-people_`), cores e elementos do Material Design v2, e nada do modelo de slides ou de pôster da UFSC.

## Regras que valem para todas

- **Fotos de reunião só com os rostos borrados, e só no relatório e no pôster.** As fotos mostram pessoas identificáveis (LGPD). Slides e vídeo ficam só com diagramas, tabelas, gráficos e imagens sintéticas, porque o vídeo é público no YouTube e os slides vão para o Google Slides.
  - As fotos anonimizadas ficam em `docs/imgs/entrega/`, fora do git: `vista-anonimizada/COUNT_A.png` a `COUNT_L.png` (as 12 vistas de um ciclo rotulado) e `rotulagem-anonimizada/1.png` a `4.png` (o rotulador nos quatro passos: pontos marcados, fantasmas na vista seguinte, fantasma ligado à mesma pessoa, total do ciclo). Alguém da equipe confere cada uma antes de ela entrar.
  - O PDF usa cópias em JPEG ao lado dos PNGs (1280 px nas vistas), para o arquivo ficar com ~3 MB em vez de ~36 MB. Depois de trocar uma foto, gere a cópia de novo: `.venv/bin/python -c "from PIL import Image; im = Image.open('X.png').convert('RGB'); im.thumbnail((1280, 1280)); im.save('X.jpg', quality=85)"`.
  - Nunca substitua as fotos de `snapshots/` pelas anonimizadas: os métodos precisam dos originais para rodar de novo.
  - Elas só entram compilando com `--input photos=1`. Sem isso, o relatório e o pôster usam os desenhos no lugar, e qualquer um compila.
- **IA generativa:** a disciplina exige assumir o uso, dizer qual ferramenta e quais prompts, e explicar em detalhes o código gerado. A ferramenta está na seção Uso de IA generativa do README. A seção Prompts usados do relatório lista os prompts da equipe, e cada integrante precisa saber explicar o código da própria parte. Para acrescentar prompts à lista: o Claude Code guarda o que cada um digitou em `~/.claude/history.jsonl`, e este comando lista os deste projeto, com a data (no Windows, `python` no lugar de `python3`):

  ```bash
  python3 -c "import json,os,datetime as d;[print(d.datetime.fromtimestamp(e['timestamp']/1000).strftime('%d/%m'),e['display']) for e in map(json.loads,open(os.path.expanduser('~/.claude/history.jsonl'),encoding='utf-8')) if 'count-people' in e.get('project','')]"
  ```
- **Números do teste** no pôster e nos slides. Os do desenvolvimento explicam as escolhas. Todos saem de `results/*/evaluation/` e batem com `docs/experimentos.md`.

## Com o Claude Code

As skills de `.claude/skills/` entram sozinhas quando o assunto aparece, ou pelo nome:

| Skill | Para quê |
|---|---|
| `/delivery-guide` | Ver o que falta em cada tarefa e por onde começar |
| `/finish-report` | Terminar o relatório |
| `/finish-poster` | Terminar o pôster |
| `/finish-slides` | Terminar e exportar os slides |
| `/prepare-presentation` | Montar a fala, dividir entre os quatro e treinar as perguntas |
| `/record-video` | Gravar, converter e publicar o vídeo |
