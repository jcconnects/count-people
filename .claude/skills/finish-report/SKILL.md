---
name: finish-report
description: Terminar o relatório em Typst (report/relatorio.typ), escrevendo os blocos "A fazer", citando e gerando o PDF. Use quando alguém for escrever, revisar ou gerar o relatório.
---

# Terminar o relatório

`report/relatorio.typ` já tem capa, seções, tabelas e gráficos. Os números vêm de `results/*/evaluation/` pelas funções de `report/common.typ`. Falta o texto, marcado com blocos `#todo[...]`, que aparecem em amarelo no PDF como "A fazer".

## Passos

1. Gere o PDF para ver o estado, a partir da raiz: `typst compile --root . --font-path report/fonts report/relatorio.typ`. Com `typst watch` no lugar de `compile`, ele é refeito a cada salvamento.
2. Para cada `#todo[...]`, na ordem do arquivo:
   - leia a fonte que o bloco indica (uma seção de `docs/experimentos.md`, `docs/pipeline.md`, `docs/camera.md` ou do README);
   - troque o bloco por texto corrido em português, no tom dos docs: frases curtas, um assunto por parágrafo;
   - escreva cada número do texto com as funções de `common.typ`, como `#fmt(mae("yolo", "test"))`, para ele sempre bater com as tabelas;
   - cite com `@chave`, usando `report/refs.bib`. Referência nova entra no `refs.bib` com os dados conferidos na fonte original (DOI ou página oficial).
3. Figuras: cada `placeholder(...)` vira um diagrama desenhado em Typst ou uma imagem sintética.
4. Seção Uso de IA generativa: cada integrante escreve a ferramenta que usou, os prompts principais e uma explicação, arquivo por arquivo, do código que a IA gerou. É regra da disciplina (`docs/entrega.md`).
5. Seção Links: o link do Google Slides vem de `finish-slides`, e o do YouTube de `record-video`.

## Pronto quando

- `grep -c '#todo\[' report/relatorio.typ` dá 0 e `grep -c 'placeholder(' report/relatorio.typ` dá 0;
- o PDF compila sem avisos e tem de 10 a 20 páginas: `rm -rf /tmp/rel && mkdir /tmp/rel && typst compile --root . --font-path report/fonts --ppi 10 report/relatorio.typ "/tmp/rel/{p}.png" && ls /tmp/rel | wc -l`;
- todos os links da seção Links abrem.
