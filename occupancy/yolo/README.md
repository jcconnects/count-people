# Trilha YOLO: contagem da sala

Conta as pessoas no auditório num momento, cada pessoa uma vez só, mesmo quando várias vistas a enxergam. Não precisa do mapa de cadeiras ([issue #30](https://github.com/jcconnects/count-people/issues/30)). Roda local, na GPU; nenhuma imagem sai da máquina.

## Como rodar

```bash
pip install -r occupancy/yolo/requirements.txt             # torch com CUDA já instalado antes
python -X utf8 occupancy/yolo/calibrate_views.py           # uma vez, ou quando um preset COUNT_ mudar
python -X utf8 occupancy/yolo/count_room.py                # número da sala, para cada execução em snapshots/
python -X utf8 occupancy/yolo/count_people.py              # só a contagem por vista
python -X utf8 occupancy/yolo/viewer.py                    # interface no navegador, depois do count_room.py
```

Os pesos (`yolo26m-pose.pt`) baixam sozinhos na primeira execução, para `occupancy/yolo/weights/`. A calibração fica em `calibration.json`, que só tem matrizes e vai para o repositório.

Saída em `results/yolo/`: `room_counts.csv` com uma linha por execução e, em cada `<run>/`, `detections.csv` (o [formato comum](../../docs/formats.md#detecções) a todos os métodos), `cost.json`, `counts.csv` por vista e imagens anotadas. As imagens mostram pessoas e ficam fora do git.

A deduplicação entre vistas fica em [`occupancy/dedup.py`](../dedup.py), comum aos três experimentos; `count_room.py` só a chama. Rode a detecção com o Python do `.venv/` (`.venv/Scripts/python`), onde estão `torch` e `ultralytics`.

- `room_COUNT_X.jpg`: verde é contado nesta vista, cinza é contado em outra.
- `COUNT_X.jpg`: verde é sentado, vermelho é em pé, caixa fina é quem só os blocos ampliados acharam.

## Interface

`viewer.py` sobe na primeira porta livre a partir de 8780 e abre o navegador; o terminal mostra o endereço. Se outro programa já usa a porta, ele pula para a seguinte (`--port` fixa uma). Ele só aceita conexões desta máquina e não carrega nada de fora: as fotos não saem do computador.

- No topo, uma execução por cartão, com o total de pessoas.
- Os números da execução: pessoas na sala, sentadas, em pé, a soma ingênua das vistas e a checagem com a prioridade invertida.
- A vista grande e as 12 miniaturas. Caixa verde é contada naquela vista; tracejada cinza é contada em outra.
- Passe o mouse (ou toque) numa pessoa: ela acende em amarelo em todas as vistas em que aparece. Clique para fixar; o painel embaixo diz qual vista a conta e leva até ela.
- Teclado: ← → trocam de vista, Tab percorre as pessoas, Enter fixa, Esc limpa.

Ela lê o `room.json` que o `count_room.py` grava em cada execução, então rode a contagem antes. Feita com HTML, CSS e JavaScript puros, sem framework nem CDN, para rodar offline e caber numa leitura.

## Como funciona

```
uma vez, com as execuções que existirem
┌──────────────────────────────────────────────────────────────┐
│ calibrate_views.py: SIFT em cada vista, casamento entre pares │
│ de vistas somando todas as execuções, homografia por par      │
└───────────────────────────────┬──────────────────────────────┘
                                ▼
                         calibration.json

a cada execução
┌──────────────────────────────────────────────────────────────┐
│ count_people.py, em cada uma das 12 imagens:                  │
│   imagem inteira + 4 blocos ampliados ─► YOLO pose            │
│   ─► junta duplicatas ─► sentado ou em pé                     │
└───────────────────────────────┬──────────────────────────────┘
                                ▼
┌──────────────────────────────────────────────────────────────┐
│ count_room.py, para cada pessoa detectada:                    │
│   ponto entre os ombros ─► projetado em todas as vistas       │
│   ─► dona = a vista mais ampliada que detectou alguém ali     │
│   ─► conta só na dona                                         │
└───────────────────────────────┬──────────────────────────────┘
                                ▼
                    pessoas na sala, cada uma 1 vez
```

- **Por que a homografia é exata aqui.** A câmera PTZ só gira e dá zoom em torno do próprio centro. Nesse caso duas vistas se relacionam por uma homografia, qualquer que seja a profundidade: sem paralaxe. Como os presets voltam sempre ao mesmo enquadramento, a conta é feita uma vez.
- **Por que somar as execuções na calibração.** Paredes, palco e cadeiras casam em todas as execuções; quem se mexeu casa em uma, no máximo. Somando, a sala vence a multidão. Uma execução só deixava pares instáveis e duas ilhas de vistas desligadas; com as sete, os 15 pares ficaram com erro mediano de 1,3 a 2 px e as 12 vistas se ligaram.
- **Por que "a mais ampliada que detectou".** A vista mais ampliada vê a pessoa com mais pixels. Mas se ela não detectou ninguém ali (alguém na frente, por exemplo), quem detectou conta. Assim ninguém se perde na passagem de uma vista para outra.
- **Bordas.** Uma vista só é dona de quem está a mais de 40 px da borda; quem está cortado pela borda fica para uma vista que o veja inteiro.
- **Blocos.** No fundo da sala uma pessoa tem 40 a 80 px de altura. Ver a imagem em quatro pedaços dá ao modelo o dobro de pixels por pessoa.
- **Sentado ou em pé.** Em pé, a coxa fica na vertical e mede ~0,9× o tronco na imagem; sentado, encolhe para 0,2 a 0,4×. O limiar é 0,6. Sem coxa visível, a pessoa conta como sentada.

## Resultados (2026-11-04)

Resultados de antes do gabarito. A avaliação final, com os ajustes e a comparação com o multimodal, está em [docs/experimentos.md](../../docs/experimentos.md).

> Em 2026-11-22 a deduplicação passou a seguir as escolhas de dona até uma só (veja [pipeline.md](../../docs/pipeline.md#3-deduplicação-pronta-comum-a-todos-os-métodos)). Os ciclos de 22/10 passaram a 137, 136, 143 e 152 pessoas; a soma das vistas, com a versão atual do `ultralytics`, a 198, 204, 210 e 211. Depois, com o primeiro gabarito, a detecção ganhou o filtro de rosto, os blocos 3×3 nas vistas amplas e outros ajustes, e os totais passaram a 120, 129, 124 e 115 contra 121, 129, 124 e 125 no gabarito ([yolo-results.md](../../docs/yolo-results.md)). As tabelas abaixo são as de 04/11.

Relatório completo, com método, verificação e limitações: [docs/yolo-results.md](../../docs/yolo-results.md).

Oito execuções em `snapshots/`: quatro de 1º de outubro, com a sala quase vazia (uma delas só com três vistas), e quatro de 22 de outubro, entre 19h43 e 20h32, durante uma reunião. **Não há gabarito ainda**: os números medem coerência, não acerto.

| Execução | Pessoas na sala | Sentadas | Em pé | Soma das 12 vistas | Vista mais cheia | Prioridade invertida |
|---|---|---|---|---|---|---|
| 22/10 19h43 | 136 | 132 | 4 | 198 | 32 | 129 |
| 22/10 20h01 | 136 | 132 | 4 | 204 | 32 | 133 |
| 22/10 20h27 | 143 | 139 | 4 | 210 | 36 | 142 |
| 22/10 20h32 | 148 | 125 | 23 | 209 | 37 | 151 |
| 1º/10 (3 completas) | 1 a 4 | 1 a 4 | 0 a 2 | 2 a 6 | 1 a 2 | 1 a 4 |

"Prioridade invertida" repete a contagem dando a pessoa à vista **menos** ampliada. Se a deduplicação estiver certa, as duas regras contam as mesmas pessoas e só trocam quem conta; a diferença ficou em no máximo 5%.

Verificação da deduplicação na execução das 19h43:

| Par de vistas | Pessoas que caem dentro da outra vista | Casam com uma detecção lá | Distância mediana |
|---|---|---|---|
| `K` ─► `L` | 17 | 17 | 5 px |
| `A` ─► `I` | 18 | 17 | 4 px |
| `I` ─► `J` | 10 | 9 | 4 px |
| `D` ─► `E` | 9 | 8 | 6 px |

Somando todos os pares e as execuções das 19h43 e das 20h32, 83% das pessoas que caem na área de outra vista casam com uma detecção lá. Os outros 17% são pessoas que a outra vista não detectou; essas contam na vista que as viu. Pares ligados só por cadeia (como `B` ─► `I` ─► `J`) não têm nenhuma pessoa em área comum: as sobreposições reais estão todas nos 15 pares calibrados diretamente.

Efeito dos blocos ampliados, por vista, somando as quatro execuções de 22/10:

| Vista | Sem blocos | Com blocos | Ganho |
|---|---|---|---|
| `COUNT_A` | 79 | 96 | +22% |
| `COUNT_I` | 102 | 122 | +20% |
| `COUNT_J` | 100 | 126 | +26% |
| `COUNT_K` | 107 | 117 | +9% |
| `COUNT_L` | 102 | 118 | +16% |
| `COUNT_B` a `COUNT_H` | 218 | 242 | +11% |

Tempo: ~36 s para as oito execuções numa GTX 1660 Ti de 6 GB, ~4,5 s por execução completa. A calibração leva ~1,5 min e roda uma vez.

## Conclusão

1. **A deduplicação funciona.** A mesma pessoa vista em duas vistas cai a 4 a 6 px de si mesma depois da projeção, cerca de 3% da largura do corpo. A rotação pura da PTZ faz a teoria valer na prática. A contagem com a prioridade invertida bate com a normal, com diferença de no máximo 5%.
2. **O número da sala é estável.** Durante a reunião de 22/10 ele fica entre 136 e 148, subindo devagar ao longo de 50 minutos. Com a sala quase vazia, dá de 1 a 4. A soma ingênua das vistas inflava a contagem em ~45% (198 contra 136).
3. **As vistas se sobrepõem menos do que parecia.** Só ~30% das detecções eram repetidas. Os close-ups também quase não têm mais zoom que as vistas amplas (1,0× a 1,5×): parecem maiores porque apontam para as fileiras da frente.
4. **O que ainda não sabemos é se 136 está certo.** Sem gabarito, isto é coerência, não acerto. Os erros que sobram são os do detector: gente escondida atrás de outra que nenhuma vista detecta (conta a menos), e falsos positivos, como a "pessoa" de 44 px colada no canto da `COUNT_I` em 1º/10 (conta a mais).
5. **Sentado ou em pé ainda não está calibrado.** Às 20h32 aparecem 23 pessoas em pé, contra 4 nas anteriores, o que combina com o fim da reunião. Mas os close-ups `COUNT_G` e `COUNT_H` marcam gente em pé em todas as execuções; o limiar provavelmente precisa ser por vista (issue #32).

**Próximos passos:**

1. Contar à mão as pessoas de uma execução de 22/10 (o primeiro gabarito) e comparar com o 136.
2. Com o gabarito, medir quanto os blocos acertam e quanto inventam, e calibrar o limiar de em pé.
3. Refazer a calibração sempre que um preset `COUNT_` for salvo de novo; a matriz daquele preset muda.
