---
name: finish-poster
description: Terminar o pôster A1 em Typst (report/poster.typ), completando as figuras, conferindo que cabe numa página e gerando o PDF para o Moodle e a impressão. Use quando alguém for mexer no pôster ou prepará-lo para imprimir.
---

# Terminar o pôster

`report/poster.typ` monta um A1 em duas colunas, com os blocos do roteiro do pôster em `docs/experimentos.md`. Cores, fontes, tabelas e gráficos vêm de `report/common.typ`, e os números são só dos ciclos de teste.

## Passos

1. Gere e abra o PDF, a partir da raiz: `typst compile --root . --font-path report/fonts report/poster.typ` gera `report/poster.pdf`.
2. Troque cada `placeholder(...)` por um desenho em Typst:
   - **A ideia:** duas vistas lado a lado, um ponto na vista A e o mesmo ponto na vista B, ligados por uma seta com o rótulo H. Para a seta, use `arrow` de `common.typ`: a Roboto não tem o caractere da seta.
   - **O gabarito:** a tela do rotulador imitada, com uma vista, pontos nas cabeças e um "fantasma" projetado de outra vista. Uma captura de tela só serve se o rotulador estiver aberto com imagens sintéticas.
3. Ajuste os textos dos cards se quiserem, mantendo os números nas funções de `common.typ`.
4. Confira que tudo cabe numa página: `rm -rf /tmp/poster && mkdir /tmp/poster && typst compile --root . --font-path report/fonts --ppi 10 report/poster.typ "/tmp/poster/{p}.png" && ls /tmp/poster | wc -l` deve dar 1. Os cards não quebram entre colunas; se der 2, encurte o texto ou a figura do card que cresceu.

## Pronto quando

- o pôster tem uma página e nenhum `placeholder(`;
- o texto está em Roboto, com a Space Grotesk só no logotipo `count-people_`, e as cores são as da paleta de `common.typ`;
- o `report/poster.pdf` foi anexado à tarefa do relatório no Moodle e, se o pôster for impresso para 02/12, mandado à gráfica em A1 (594 × 841 mm).
