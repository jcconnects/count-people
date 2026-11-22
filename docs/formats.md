# Formatos

Os quatro papéis da equipe ([team.md](team.md)) se encontram apenas por estes arquivos. Cada um trabalha a partir do formato, com dados provisórios enquanto os reais não existem, sem esperar o código dos outros.

Um formato só muda por pull request aprovado pelos papéis que leem aquele arquivo.

| Formato | Quem escreve | Quem lê |
|---|---|---|
| [Execução de captura](#execução-de-captura) | A | B, C, D |
| [Mapa de cadeiras](#mapa-de-cadeiras) | B | C, D, A |
| [Resultado de ocupação](#resultado-de-ocupação) | C, D | A |
| [Gabarito](#gabarito) | A | A, e C e D no subconjunto de desenvolvimento |

## Execução de captura

```
references/COUNT_X.jpg         auditório vazio, no repositório
snapshots/<run>/COUNT_X.jpg    1920×1080, armazenamento privado
snapshots/<run>/manifest.json  ganha "kind": empty | meeting | staged
```

- `capture_presets.py` já escreve isto, exceto `references/` e o campo `kind`.
- `<run>` é o horário da captura, no formato `YYYYMMDD_HHMMSS`.
- `kind` diz o que a execução contém: `empty` (auditório vazio), `meeting` (reunião real) ou `staged` (sessão encenada pela equipe).
- As referências podem ir para o repositório porque não mostram ninguém. Confira cada imagem antes, a mesa do fundo inclusive. Imagens de reunião e de sessão encenada nunca vão para o repositório.

## Mapa de cadeiras

Um arquivo por vista, `chairmap/COUNT_X.json`:

```json
{
  "preset": "COUNT_B",
  "reference": "references/COUNT_B.jpg",
  "chairs": [
    {"id": "R03-S07", "owner": true,
     "polygon": [[812, 604], [890, 598], [902, 701], [818, 709]]},
    {"id": "R03-S08", "owner": false,
     "polygon": [[905, 600], [981, 596], [990, 699], [910, 705]]}
  ]
}
```

- `id` é o assento físico, igual em todas as vistas que o mostram. Esquema: `R<fileira>-S<assento>` com dois dígitos, fileiras contadas a partir do palco e assentos da esquerda para a direita como a câmera vê. Se as cadeiras tiverem numeração própria, use a delas.
- Exatamente uma vista por assento tem `"owner": true`. Só essas aparições entram na contagem, então nenhum assento conta duas vezes. Listar as aparições com `"owner": false` é opcional; elas ajudam quando o assento está escondido na vista responsável.
- Os polígonos estão em coordenadas de pixel da referência de 1920×1080.
- `chairmap/seats.csv` lista todos os assentos da sala, o que torna a cobertura verificável:

  ```
  id,note
  R01-S01,
  R01-S02,
  R12-S01,longarina
  ```

## Resultado de ocupação

As duas trilhas rodam do mesmo jeito e escrevem as mesmas colunas:

```
python3 -m occupancy.yolo       snapshots/<run>    # -> results/<run>/yolo.csv
python3 -m occupancy.multimodal snapshots/<run>    # -> results/<run>/multimodal.csv
```

```
preset,id,score,occupied
COUNT_B,R03-S07,0.93,1
COUNT_B,R03-S08,0.12,0
```

- Uma linha por cadeira do mapa, responsável ou não.
- `score` vai de 0 (certamente vazia) a 1 (certamente ocupada). `occupied` aplica o limiar da própria trilha. Na trilha YOLO o score vem da confiança da detecção associada à cadeira; na multimodal, da probabilidade da resposta "sim" (ou 0/1 quando o modelo só devolve texto).
- Como as duas trilhas usam o mesmo comando e as mesmas colunas, A pode rodar qualquer uma delas em execuções que C e D nunca viram, comparar as duas ou combinar os scores.

## Gabarito

Por pessoa, não por assento ([plano de trabalho](plano-trabalho.md)). Um arquivo por ciclo e por anotador, `evaluation/groundtruth/<run>/<anotador>.json`, escrito pelo [rotulador](../evaluation/annotator/README.md):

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

- Cada pessoa tem um ponto no centro da cabeça em cada vista em que aparece. O total do ciclo é o número de pessoas.
- `standing` marca quem está em pé; `uncertain`, os casos duvidosos.
- `views_done` lista as vistas que o anotador terminou de conferir. O ciclo está pronto com as 12.
- Os arquivos só têm coordenadas e vão para o repositório. As imagens não.
