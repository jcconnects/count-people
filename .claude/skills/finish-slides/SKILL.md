---
name: finish-slides
description: Terminar e exportar os slides do open-slide (slides/slides/count-people/), completando as pendências e as notas, gerando o PPTX e o link do Google Slides. Use quando alguém for editar, exportar ou rodar os slides.
---

# Terminar os slides

O deck é `slides/slides/count-people/index.tsx`, em React, numa tela de 1920×1080. Para escrever ou mudar páginas, siga as skills do próprio open-slide em `slides/.claude/skills/`: a `slide-authoring` explica layout, notas do apresentador e transições.

## Rodar

```bash
cd slides && npm install && npm run dev
```

Precisa do Node 20.19+ ou 22.12+ (`node -v`). O erro `ERR_UNKNOWN_BUILTIN_MODULE` quer dizer que o terminal está num Node antigo; com o nvm, `nvm use system` ou `nvm install 22` resolve.

## Passos

1. Liste as pendências: `grep -nE 'A PREENCHER|a definir' slides/slides/count-people/index.tsx`.
2. Os números ficam no bloco `N`, no topo do `index.tsx`. Se algo mudar em `results/`, atualize o bloco para bater com `docs/experimentos.md`.
3. Escreva uma nota do apresentador por página, com o que a pessoa fala ali (roteiro em `prepare-presentation`). Elas aparecem na visão do apresentador.
4. Mantenha o visual do deck: a paleta e os componentes do topo do arquivo, texto em Roboto e a Space Grotesk só no logotipo `count-people_`. As figuras são desenhadas no código.
5. Exporte pelo ícone de download na barra de cima do deck: **Export as image PPTX** (cada página vira uma imagem, com as notas junto) e **Export as PDF** (cópia para o dia). O **Export as PPTX** editável desformata no Google Slides, que refaz as caixas de texto e as quebras de linha.
6. No Google Drive, envie o PPTX e abra com o Google Slides. Compartilhe como "qualquer pessoa com o link pode ver" e passe o link para a seção Links do relatório e para `docs/entrega.md`. Os links do último slide fazem parte da imagem; para ficarem clicáveis, ponha um link por cima deles no Google Slides.

## Pronto quando

- o `grep` do passo 1 não acha nada;
- o PPTX abre no Google Slides igual ao deck;
- o último slide tem o link do YouTube e o do GitHub, e o link do Google Slides está no relatório.
