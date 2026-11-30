# Rotulador do gabarito

App web local para rotular o gabarito: um ponto na cabeça de cada pessoa, em cada vista em que ela aparece, com a mesma pessoa ligada entre as vistas. O total do ciclo é o número de pessoas. Plano e métricas: [docs/plano-trabalho.md](../../docs/plano-trabalho.md).

Cada anotador roda o app na própria máquina. O servidor escuta só em `127.0.0.1`, e as imagens nunca saem do computador (LGPD). Para o repositório vão só os rótulos, que são coordenadas.

## Instalar e rodar

Precisa de Python 3.10+ e Node 18+.

```bash
pip install -r evaluation/annotator/backend/requirements.txt
cd evaluation/annotator/frontend && npm install && npm run build && cd -   # uma vez, ou depois de mudar a interface
python evaluation/annotator/backend/app.py                                 # abre http://127.0.0.1:8790
```

- As imagens vêm de `docs/imgs/` ou, se ela não existir, de `snapshots/`. Cada ciclo é uma pasta `<run>/COUNT_X.jpg`; uma vista sem `.jpg` usa `COUNT_X.png` (por exemplo, cópias anonimizadas para prints). Outra pasta: `--images <pasta>`.
- Os rótulos vão para `evaluation/groundtruth/<run>/<anotador>.json` e são salvos sozinhos a cada mudança.
- Para mexer na interface: rode o `app.py` e, em outro terminal, `npm run dev` em `frontend/` (http://127.0.0.1:5173). Testes da lógica: `npm test`.

## Como rotular

1. Digite seu nome de anotador (minúsculas, ex.: `francisco`) e escolha o ciclo.
2. Em cada vista, clique na cabeça de cada pessoa visível, inclusive quem está em pé, nos corredores ou na mesa do fundo. Use a roda do mouse para dar zoom e arraste a imagem para mover.
3. Quem já foi marcado em outra vista aparece aqui como **fantasma**, um círculo tracejado onde a pessoa deveria estar. Clique no fantasma, ou perto dele, para ligar o ponto à mesma pessoa. Clique longe de qualquer fantasma cria uma pessoa nova.
4. Se a ligação automática errou, selecione o ponto e aperte `U` para desligá-lo. Para juntar duas pessoas que são a mesma, selecione uma e dê Alt+clique na outra.
5. Marque `E` para quem está em pé e `Q` quando tiver dúvida (pessoa meio escondida, casaco que parece gente).
6. Ao terminar uma vista, marque-a como conferida (`C`). O ciclo está pronto quando as 12 estiverem conferidas.

Regras:

- O ponto vai no centro da cabeça. De costas, também.
- Marque toda pessoa que aparece, sentada ou em pé, inclusive na mesa do fundo e cortada pela borda, desde que a cabeça esteja visível. Quem não aparece em nenhuma vista fica fora do gabarito.
- As vistas são capturadas em momentos diferentes, então alguém pode se levantar ou andar entre uma e outra. Nesse caso o fantasma não vai estar sobre a pessoa. Se você reconhecer a pessoa, junte os pontos com Alt+clique para ela não ser contada duas vezes.
- Rotule do zero, sem olhar as saídas do YOLO ou do modelo multimodal, para o gabarito não favorecer nenhum dos métodos.
- Confira as ligações: com a pessoa selecionada, as vistas em que ela aparece ganham um ponto amarelo na lista, e os fantasmas dela ganham uma mira.

## Divisão do trabalho

O trabalho é dividido por ciclo, nunca por vista: as ligações entre as vistas de um ciclo só existem se a mesma pessoa rotular o ciclo inteiro. Cada anotador grava o próprio arquivo, então os commits não entram em conflito.

## Arquivo

```json
{
 "format": 1, "run": "20261022_194351", "annotator": "francisco", "image_size": [1920, 1080],
 "views_done": ["COUNT_A"],
 "people": [
  {"id": 1, "standing": false, "uncertain": false,
   "points": {"COUNT_A": {"x": 812.0, "y": 604.0}, "COUNT_I": {"x": 1204.0, "y": 388.0}}}
 ],
 "updated_at": "2026-11-22T17:21:08+00:00"
}
```

- `points`: uma entrada por vista em que a pessoa aparece, em pixels da imagem 1920×1080.
- `views_done`: vistas que o anotador terminou de conferir.

## Como funciona

As homografias entre as vistas vêm de `occupancy/yolo/calibration.json`, as mesmas usadas na contagem. O backend (FastAPI) encadeia os pares calibrados, do mesmo jeito que o `count_room.py`, e manda as 132 matrizes para a interface. A interface projeta os pontos de cada pessoa nas outras vistas para desenhar os fantasmas. Um ponto novo a até 30 px de um fantasma entra na mesma pessoa.
