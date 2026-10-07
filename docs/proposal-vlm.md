# Proposta: modelos multimodais pequenos na contagem

## Resumo

O objetivo continua o mesmo: o número de pessoas sentadas no auditório durante uma reunião. A proposta muda **como a etapa de contagem é feita e avaliada**. Em vez de uma trilha clássica contra uma trilha de IA, comparamos métodos de IA que achem pessoas sentadas diretamente na imagem: um detector (YOLO) e modelos multimodais pequenos (até cerca de 10B de parâmetros), rodando local e sem treino. O sistema final embute o melhor método, e a comparação é o conteúdo do trabalho.

## Por que mudar

- Detectores baseados em aprendizado superam os métodos clássicos em contagem de pessoas, então a trilha clássica tem pouca chance de ser a solução. Ela fica, no máximo, como linha de base.
- Contar pessoas sentadas não exige saber onde estão as cadeiras. O mapa de cadeiras, por vista e desenhado à mão, amarra a solução a esta sala.
- Modelos multimodais pequenos são uma pergunta em aberto interessante: são fracos em contar números, mas bons em perguntas locais (essa pessoa está sentada? isso é uma pessoa ou uma bolsa?). Isso é exatamente o que o plano atual trata com heurísticas frágeis de pose.
- Rodam local, então nenhuma imagem de reunião sai da máquina (LGPD).

## Ideia central

Não pedir ao modelo "quantas pessoas há na imagem?", onde modelos pequenos erram. Usá-lo como detector por linguagem: pedir a posição de cada pessoa sentada (pontos ou caixas) e **contar as detecções**. Depois, um segundo passo verifica cada candidato num recorte.

## Pipeline

```
imagens por vista
   │
   ▼
blocos sobrepostos, em alta resolução      (pessoas do fundo têm 20 a 40 px)
   │
   ▼
método de contagem (intercambiável)
   │   A: YOLO em blocos
   │   B: modelo multimodal com grounding
   │   C: YOLO propõe, modelo multimodal verifica o recorte
   ▼
detecções num formato comum
   │
   ▼
deduplicação (bordas dos blocos e entre vistas)
   │
   ▼
contagem por vista e total  ──►  avaliação contra gabarito manual
```

A captura (`capture_presets.py`) fica como está. O mapa de cadeiras sai do caminho principal e pode voltar depois como módulo opcional, se for preciso contar por assento.

## O contrato entre os métodos

Todo método escreve as mesmas colunas, uma linha por pessoa detectada:

```
view,x,y,w,h,score,seated
COUNT_B,812,604,78,104,0.93,1
```

`x,y,w,h` em pixels da imagem de origem, `score` de 0 a 1, `seated` 1 se o método julga a pessoa sentada. A deduplicação, a contagem e a avaliação são escritas uma vez e servem a todos os métodos. Trocar de método não mexe no resto.

## Comparação

| Variante | O que mostra |
|---|---|
| A: YOLO em blocos | Linha de base forte, o número a bater |
| M0: modelo multimodal, "quantas pessoas?" na imagem inteira | Piso. Esperamos que seja ruim, e isso é um resultado |
| B: modelo multimodal com grounding por bloco | A detecção por linguagem resolve a contagem? |
| B+: B com verificação por recorte | O filtro de sentada e de objeto melhora? |
| C: YOLO propõe, modelo verifica | Híbrido, nossa aposta de melhor custo e benefício |

Eixos a variar: tamanho do modelo (por exemplo 2B, 4B, 8B), tamanho do bloco e redação do prompt.

Medidas: erro absoluto por vista e por fileira (para ver se o erro cresce no fundo), erros agrupados por causa (em pé, objeto, escondido, iluminação), tempo por imagem e VRAM.

## Hipóteses

1. A contagem direta pelo modelo multimodal é ruim e piora com a lotação.
2. Grounding por blocos melhora bastante, mas ainda perde para o detector no fundo da sala.
3. A vantagem do modelo multimodal está em classificar (sentada ou não, pessoa ou objeto), não em achar. Por isso o híbrido tende a ganhar.
4. Modelos de 2B a 4B ficam perto dos de 8B nas perguntas de verificação.

Qualquer resultado serve. Se o modelo multimodal perder em tudo, o relatório mostra isso com números e diz onde e por quê.

## O que muda para a equipe

| Papel | Hoje | Na proposta |
|---|---|---|
| A · Captura e avaliação | Referências, gabarito, avaliação | Igual. Precisa do gabarito primeiro |
| B · Mapa de cadeiras | Mapa por vista | Deduplicação entre vistas (zonas por vista) |
| C · Trilha clássica | Visão tradicional | YOLO em blocos (linha de base) |
| D · Trilha de IA | Detector e pose | Modelos multimodais pequenos |

C e D passam a ser duas implementações do mesmo contrato, o que deixa a divisão de trabalho limpa.

## Riscos

- **Sem gabarito não há comparação.** Hoje só existem capturas do auditório quase vazio. É preciso conseguir imagens de reunião (ou de uma sessão encenada) e contar à mão, de preferência duas pessoas nas mesmas imagens para medir o erro humano.
- **Grounding pode não funcionar nas vistas amplas.** Pessoas pequenas e escondidas podem escapar do modelo multimodal. É o que o teste de viabilidade verifica.
- **Hardware.** O tamanho dos modelos que cabem depende da GPU disponível.
- **Escopo.** Para manter o trabalho enxuto, o mapa de cadeiras e o registro entre vistas ficam como trabalho futuro.
- **Uma sala só.** Sem imagens de outro auditório, não dá para afirmar que o método vale além desta sala.

## Teste de viabilidade

Antes de mudar qualquer coisa, rodar 2 ou 3 modelos multimodais nos snapshots existentes de `COUNT_A` a `COUNT_L`:

1. Variante M0 e variante B, nas imagens inteiras e em blocos.
2. Os mesmos modelos em recortes de pessoas sentadas e em pé.
3. Conferir a olho se o grounding encontra as pessoas, principalmente nas vistas amplas.

Se não funcionar nas vistas amplas, a proposta se reduz à variante C (YOLO com verificação), e o resto do plano se mantém. Os snapshots ficam em `snapshots/`, fora do git.
