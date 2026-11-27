# Entrega da disciplina

Visão Computacional (INE410159), UFSC, 2026.2. Tudo vai pelo Moodle, nas tarefas do **Grupo 1**: basta um integrante enviar, e a nota vale para os quatro.

| Quando | O quê |
|---|---|
| Terça, 01/12, 12:00 | Prazo das cinco tarefas no Moodle |
| Quarta, 02/12 | Sessão de pôsteres, presencial |

## As cinco tarefas

| Tarefa | O que o Moodle pede | Onde está | Como gerar |
|---|---|---|---|
| Relatório | PDF de 10 a 20 páginas, com links para o dataset, o código (e a rede), os slides no Google Slides e o vídeo no YouTube. O PDF do pôster vai junto, nesta mesma tarefa | `report/relatorio.typ` | `typst compile --root . --font-path report/fonts report/relatorio.typ` |
| Código | .zip do repositório, dizendo de onde vem a rede neural usada | O repositório; a rede está na seção Modelos do README | Com tudo já na `main`: `git fetch && git archive --format=zip -o count-people.zip origin/main` |
| Slides | PPTX ou ODP, mais o link do Google Slides. O último slide traz os links do YouTube e do GitHub | `slides/slides/count-people/` | Exportar o PPTX pela barra do deck e importar no Google Slides |
| Vídeo | MP4 em 1920×1080 e H.265 (`-crf 28`), com o grupo apresentando os slides e exemplos de uso do código. A tela final mostra o endereço do vídeo no YouTube | Gravado pelo grupo, fora do repositório | Passos na skill `record-video` |
| Pôster | PDF A1, em duas colunas | `report/poster.typ` | `typst compile --root . --font-path report/fonts report/poster.typ` |

Slides e pôster têm regras visuais: Roboto em todo o texto (outra fonte só numa marca do próprio trabalho, como o logotipo `count-people_`), cores e elementos do Material Design v2, e nada do modelo de slides ou de pôster da UFSC.

## Regras que valem para todas

- **Só diagramas, tabelas, gráficos e imagens sintéticas** em relatório, pôster, slides e vídeo. As fotos das reuniões mostram pessoas identificáveis (LGPD), e o vídeo fica público no YouTube.
- **IA generativa:** a disciplina exige assumir o uso, dizer qual ferramenta e quais prompts, e explicar em detalhes o código gerado. A ferramenta está na seção Uso de IA generativa do README. Cada integrante põe os próprios prompts no relatório e precisa saber explicar o código da própria parte.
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
