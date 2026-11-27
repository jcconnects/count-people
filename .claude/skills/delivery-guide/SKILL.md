---
name: delivery-guide
description: Situação da entrega da disciplina (relatório, pôster, slides, vídeo, código) e por onde começar. Use quando perguntarem o que falta, quais são os prazos ou as regras do Moodle, ou como se localizar no projeto.
---

# Guia da entrega

Prazos, regras do Moodle e onde fica cada tarefa estão em `docs/entrega.md`; o mapa das pastas está na tabela Repositório do `README.md`. Leia os dois antes de responder.

## Montar a situação

1. Confira cada tarefa no estado atual do repositório:
   - **Relatório:** `grep -c '#todo\[' report/relatorio.typ` conta os blocos "A fazer" que faltam.
   - **Pôster:** `grep -n 'placeholder(' report/poster.typ` lista as figuras que faltam.
   - **Slides:** `grep -nE 'A PREENCHER|a definir' slides/slides/count-people/index.tsx` lista as pendências.
   - **Código:** o .zip sai da `main`. `git fetch -q && git log --oneline origin/main..HEAD` vazio quer dizer que o seu trabalho já está nela; `gh pr list` mostra o que ainda espera merge.
   - **Vídeo:** pergunte se já foi gravado e publicado; ele não fica no repositório.
2. Responda com uma tabela das cinco tarefas do Moodle: situação, próximo passo e a skill que ajuda (`finish-report`, `finish-poster`, `finish-slides`, `record-video`; `prepare-presentation` para a sessão de pôsteres e a fala do vídeo).

Pronto quando as cinco tarefas e a declaração de IA generativa aparecem cada uma com um próximo passo concreto.
