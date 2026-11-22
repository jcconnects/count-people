# Resultados da trilha YOLO

Relatório de 2026-11-04. Código e instruções de uso: [`occupancy/yolo/`](../occupancy/yolo/README.md). A avaliação final contra o gabarito, com os três experimentos, está em [experimentos.md](experimentos.md).

> **Atualização de 2026-11-22.** A deduplicação saiu para `occupancy/dedup.py` e passou a seguir as escolhas de dona até uma só. Antes, perto da margem de 40 px, duas vistas podiam apontar uma para a outra e ninguém contava a pessoa. Com isso e a versão atual do `ultralytics`, os ciclos de 22/10 dão **137, 136, 143 e 152** pessoas (soma das vistas: 198, 204, 210, 211). O resto deste relatório é o de 04/11.

> **Primeira avaliação contra o gabarito (2026-11-22).** Com os gabaritos de leo e francisco, o YOLO de 04/11 contava a mais em todos os ciclos da reunião (+7 a +27). Os erros não eram coisas confundidas com gente: eram caixas repetidas sobre a mesma pessoa e pedaços de corpo cortados pela borda da foto ou de um bloco, concentrados nos close-ups `B`, `F`, `G` e `H`. O Qwen3-VL-4B conferindo cada recorte não ajudou, porque esses pedaços são de fato partes de gente (P(sim) ≈ 1). Quatro ajustes, escolhidos só nos ciclos de desenvolvimento (19h43 e 20h01):
>
> - só conta quem tem um ponto de rosto (nariz, olhos ou orelhas) com confiança ≥ 0,2;
> - descarta detecções de um bloco cortadas pela borda interna do bloco;
> - blocos 3×3 a mais nas vistas amplas (`A`, `I` a `L`), onde estava a maioria das pessoas perdidas;
> - confiança mínima 0,35 → 0,25, e raio de ligação entre vistas 0,5 → 0,75 larguras de corpo;
> - duas caixas sobrepostas continuam sendo duas pessoas quando as cabeças estão a mais de 0,5 largura de corpo uma da outra. Em fileira cheia, a caixa de quem está atrás fica quase toda dentro da de quem está na frente, e metade das pessoas ainda perdidas sumia nessa junção.
>
> | Ciclo | Gabarito | Antes | Depois |
> |---|---|---|---|
> | 19h43 (dev) | 121 | 137 | 120 |
> | 20h01 (dev) | 129 | 136 | 129 |
> | 20h27 (teste) | 124 | 142 | 124 |
> | 20h32 (teste) | 125 | 152 | 115 |
>
> Nos ciclos de teste, que nenhum ajuste usou, o erro absoluto médio caiu de 22,5 para 5,0 pessoas, e os erros de contagem (pessoas não contadas, contadas duas vezes ou inventadas) de 94 para 53. O total melhora mais que os erros de contagem: parte dos erros que sobram se cancela. O que sobra: gente pequena ou escondida no fundo das vistas amplas, e às 20h32, com 28 pessoas em pé, 22 pessoas não contadas. Os ciclos de desenvolvimento não têm ninguém marcado em pé, então isso ainda não pôde ser ajustado.

## Resumo

A trilha YOLO já conta as pessoas do auditório num momento, cada uma uma vez só, sem mapa de cadeiras. Na reunião de 22 de outubro ela dá **136 a 148 pessoas**, contra 198 a 210 se as 12 vistas fossem simplesmente somadas. Tudo roda local, numa GPU de 6 GB, em cerca de 4,5 s por captura completa.

O que ainda falta é **gabarito**: os números são coerentes entre si e entre execuções, mas ninguém contou a sala à mão para dizer se 136 está certo.

## O problema

Cada captura tem 12 fotos do mesmo momento, uma por preset (`COUNT_A` a `COUNT_L`), com ângulos diferentes que se sobrepõem. Contar pessoas em cada foto é fácil; o difícil é não contar a mesma pessoa duas vezes quando duas vistas a enxergam.

```
12 fotos do mesmo momento
        │
        ▼
YOLO em cada foto ─► 198 detecções
        │
        ▼
quem é a mesma pessoa em fotos diferentes?   ◄── o problema de verdade
        │
        ▼
136 pessoas
```

## Como resolvemos

### 1. Detectar em cada foto

- **Modelo:** `yolo26m-pose` (Ultralytics 8.4), pré-treinado, sem nenhum treino nosso. Numa passada só dá a caixa da pessoa e 17 pontos do corpo.
- **Blocos ampliados:** além da imagem inteira, o modelo vê quatro pedaços sobrepostos com ~2× de zoom, porque no fundo da sala uma pessoa tem 40 a 80 px de altura. As duplicatas entre passadas são juntadas por NMS.
- **Sentado ou em pé:** pela coxa. Em pé ela fica vertical (~0,9× o tronco na imagem); sentado, quase horizontal (0,2 a 0,4×). Limiar 0,6. Sem coxa visível, a pessoa conta como sentada.

### 2. Calibrar as vistas, uma vez

A câmera PTZ só gira e dá zoom em torno do próprio centro. Nesse caso, duas vistas se relacionam por uma **homografia**: uma matriz 3×3 que leva cada pixel de uma vista ao mesmo ponto na outra, qualquer que seja a profundidade. Como um preset volta sempre ao mesmo enquadramento, a matriz é calculada uma vez e serve para toda reunião.

- Pontos casados com SIFT entre cada par de vistas, homografia estimada com RANSAC (MAGSAC).
- **Truque que fez funcionar:** somar os casamentos das 7 execuções completas. Paredes, palco e cadeiras casam em todas; quem se mexeu casa em uma, no máximo. Com uma execução só, metade dos pares era instável e as vistas `C`, `D`, `E`, `F` ficavam numa ilha separada. Com as sete, tudo se ligou sem nenhum ponto marcado à mão.

| Calibração | Resultado |
|---|---|
| Pares de vistas calibrados | 15 |
| Pontos que sustentam cada par | 197 a 5965 |
| Erro mediano por par | 1,3 a 2,0 px |
| Vistas ligadas | 12 de 12, num grupo só |

### 3. Contar cada pessoa uma vez

Para cada pessoa detectada, o ponto entre os ombros é projetado em todas as outras vistas. A pessoa é contada pela **vista mais ampliada que de fato a detectou ali**; as outras a pulam. Se a vista mais ampliada não detectou ninguém naquele ponto (alguém na frente, por exemplo), quem detectou conta. Quem está a menos de 40 px da borda fica para uma vista que o veja inteiro.

## Resultados

Oito execuções: quatro de 1º de outubro, com a sala quase vazia (uma delas só com três vistas), e quatro de 22 de outubro, durante uma reunião.

| Execução | Pessoas na sala | Sentadas | Em pé | Soma das vistas | Vista mais cheia | Prioridade invertida |
|---|---|---|---|---|---|---|
| 22/10 19h43 | 136 | 132 | 4 | 198 | 32 | 129 |
| 22/10 20h01 | 136 | 132 | 4 | 204 | 32 | 133 |
| 22/10 20h27 | 143 | 139 | 4 | 210 | 36 | 142 |
| 22/10 20h32 | 148 | 125 | 23 | 209 | 37 | 151 |
| 1º/10, 3 execuções completas | 1 a 4 | 1 a 4 | 0 a 2 | 2 a 6 | 1 a 2 | 1 a 4 |

Pessoas por vista na reunião (antes da deduplicação):

| Vista | 19h43 | 20h01 | 20h27 | 20h32 |
|---|---|---|---|---|
| `COUNT_A` | 23 | 24 | 24 | 25 |
| `COUNT_B` a `COUNT_H` (close-ups, somados) | 61 | 61 | 59 | 61 |
| `COUNT_I` | 29 | 32 | 34 | 27 |
| `COUNT_J` | 32 | 30 | 36 | 28 |
| `COUNT_K` | 26 | 30 | 30 | 31 |
| `COUNT_L` | 27 | 27 | 27 | 37 |

## Como sabemos que a deduplicação funciona

Sem gabarito, a deduplicação foi conferida por dois caminhos independentes.

**1. A mesma pessoa cai no mesmo lugar.** Projetando as pessoas de uma vista na outra, a distância até a detecção correspondente é de poucos pixels:

| Par de vistas | Caem dentro da outra vista | Casam com uma detecção lá | Distância mediana |
|---|---|---|---|
| `K` ─► `L` | 17 | 17 | 5 px |
| `A` ─► `I` | 18 | 17 | 4 px |
| `I` ─► `J` | 10 | 9 | 4 px |
| `D` ─► `E` | 9 | 8 | 6 px |

Isso é cerca de 3% da largura de uma pessoa: a rotação pura da PTZ faz a teoria valer na prática. Somando todos os pares, 83% das pessoas que caem na área de outra vista casam com uma detecção lá; os outros 17% são pessoas que a outra vista não detectou. Pares de vistas ligados só por cadeia não têm nenhuma área em comum, então o erro acumulado de cadeia não afeta a contagem.

**2. Inverter a regra quase não muda o total.** Dando cada pessoa à vista **menos** ampliada em vez da mais ampliada, o total muda no máximo 5% (136 contra 129, 148 contra 151). Se a deduplicação estivesse falhando, as duas regras divergiriam muito mais.

## O que aprendemos

1. **O gargalo nunca foi detectar; foi a sobreposição.** O YOLO pré-treinado acha as pessoas bem. A soma ingênua das vistas inflava a contagem em ~45%.
2. **A matemática da panorâmica resolve, sem gerar a panorâmica.** Costurar as fotos e detectar na imagem costurada perderia resolução, cortaria gente nas emendas e duplicaria quem se mexeu entre as fotos (as 12 levam ~90 s). Detectar em cada foto e usar as homografias só para saber quem é quem preserva tudo.
3. **As vistas se sobrepõem menos do que parecia.** Só ~30% das detecções eram repetidas. Os "close-ups" também quase não têm mais zoom que as vistas amplas (1,0× a 1,5×): parecem maiores porque apontam para as fileiras da frente.
4. **Os blocos ampliados valem nas vistas amplas:** de 9% a 26% mais pessoas, e quase nada nos close-ups.

| Vista | Sem blocos | Com blocos | Ganho |
|---|---|---|---|
| `COUNT_A` | 79 | 96 | +22% |
| `COUNT_I` | 102 | 122 | +20% |
| `COUNT_J` | 100 | 126 | +26% |
| `COUNT_K` | 107 | 117 | +9% |
| `COUNT_L` | 102 | 118 | +16% |
| `COUNT_B` a `COUNT_H` | 218 | 242 | +11% |

*Soma das quatro execuções de 22/10.*

## Limitações

- **Sem gabarito.** Isto mede coerência, não acerto. Pessoas escondidas que nenhuma vista detecta contam a menos; falsos positivos contam a mais.
- **Sentado ou em pé ainda não está calibrado.** A última execução (20h32) tem 23 pessoas em pé contra 4 nas anteriores, o que combina com o fim da reunião. Mas os close-ups `COUNT_G` e `COUNT_H` marcam gente em pé em todas as execuções; o limiar provavelmente precisa ser por vista ([issue #32](https://github.com/jcconnects/count-people/issues/32)).
- **Bordas.** Na `COUNT_I`, as três execuções de 1º/10 têm a mesma "pessoa" de 44 px colada no canto superior esquerdo. Pode ser alguém cortado pela borda ou um objeto.
- **Fronteira entre vistas.** Uma pessoa exatamente na fronteira pode ser contada zero ou duas vezes, dentro do erro da homografia (poucos pixels).
- **Calibração presa aos presets.** Se alguém salvar de novo um preset `COUNT_`, a calibração precisa rodar outra vez.

## Custo

| | |
|---|---|
| GPU | GTX 1660 Ti, 6 GB |
| Contagem | ~36 s para as oito execuções, ~4,5 s por captura completa |
| Calibração | ~1,5 min, uma vez |
| Dependências | `ultralytics`, `torch` com CUDA, `opencv` |
| Dados que saem da máquina | nenhum |

## YOLO sem multimodal

Para uma solução leve, a trilha YOLO já entrega o essencial: um número por momento, estável, verificável e barato de rodar. [opinião] Um modelo multimodal entraria onde o YOLO é fraco, não no lugar dele: decidir casos ambíguos (pessoa ou casaco, sentada ou em pé) num recorte que o YOLO já achou. Com 6 GB de GPU, isso limita a busca a modelos de ~2B a 4B parâmetros, ou 7B quantizado no limite.

## Interface

`occupancy/yolo/viewer.py` abre uma interface local para conferir a contagem: escolher a execução, navegar pelas 12 vistas e apontar uma pessoa para vê-la acesa em todas as vistas em que aparece, com a indicação de qual vista a conta. Ela só aceita conexões da própria máquina e não carrega nada de fora.

## Próximos passos

1. Contar à mão as pessoas de uma execução de 22/10, o primeiro gabarito, e comparar com o 136 ([issue #16](https://github.com/jcconnects/count-people/issues/16)).
2. Com o gabarito, medir quanto os blocos acertam e quanto inventam, e calibrar o limiar de em pé por vista ([issue #28](https://github.com/jcconnects/count-people/issues/28), [issue #32](https://github.com/jcconnects/count-people/issues/32)).
3. Levar o resultado para a decisão do [PR #35](https://github.com/jcconnects/count-people/pull/35): esta trilha mostra que dá para deduplicar entre vistas sem mapa de cadeiras.
