# Trilha multimodal: Qwen3-VL-4B

Dois experimentos com o mesmo modelo, Qwen3-VL-4B-Instruct em 4 bits, rodando na GPU local (6 GB) ou no servidor Ollama da universidade (abaixo). Nenhuma imagem vai para API externa. Os pesos (~8 GB) baixam do Hugging Face no primeiro uso.

```bash
.venv/Scripts/python -X utf8 occupancy/multimodal/bench.py     # antes de tudo: coordenadas, tempo e VRAM, com imagens sintéticas
.venv/Scripts/python -X utf8 occupancy/multimodal/ground.py    # multimodal: um ponto por cabeça  -> results/qwen/
.venv/Scripts/python -X utf8 occupancy/multimodal/verify.py    # YOLO propõe, Qwen confere      -> results/yolo_qwen/
python -X utf8 occupancy/dedup.py results/qwen results/yolo_qwen
```

- **`ground.py`**: corta cada vista em 6 blocos sobrepostos e pede ao modelo um ponto na cabeça de cada pessoa. Pontos repetidos na sobreposição são juntados. Saída só com pontos (`x1..y2` vazios). As respostas cruas ficam em `answers.jsonl`, para depurar a leitura.
- **`verify.py`**: o YOLO roda com confiança 0,15 (contra 0,35 sozinho) e o modelo responde, para cada recorte, se há uma pessoa. `score` é a probabilidade de "yes". Todos os candidatos ficam em `candidates.csv`; `--rethreshold P` refaz o `detections.csv` com outro limiar sem rodar o modelo de novo. Ajuste o limiar só nos ciclos de desenvolvimento.
- **`bench.py`**: confere em imagens sintéticas que as coordenadas do modelo estão na grade 0–1000 (`COORDINATE_SCALE` em `qwen.py`) e mede segundos e VRAM por bloco e por recorte.
- **`ground.py --tiles all|wide|none`**: blocos em todas as vistas (padrão), só nas amplas, ou nenhum. No desenvolvimento, com o 27B, o padrão foi o melhor.

Resultados e configurações dos experimentos: [docs/experimentos.md](../../docs/experimentos.md).

## No servidor Ollama da universidade

Os três scripts rodam o modelo no servidor Ollama da universidade quando `OLLAMA_URL` está definido. O endereço é privado e fica só no `.env`, que está fora do git:

```bash
cp .env.example .env          # preencha OLLAMA_URL e confira OLLAMA_MODEL
python -X utf8 occupancy/multimodal/bench.py      # antes de tudo: as coordenadas precisam acertar os discos
python -X utf8 occupancy/multimodal/ground.py     # -> results/qwen_ollama/
.venv/Scripts/python -X utf8 occupancy/multimodal/verify.py   # YOLO aqui, Qwen no servidor -> results/yolo_qwen_ollama/
```

- O certificado HTTPS do servidor é de uma autoridade privada, então as requisições não o verificam (`verify=False`).
- `OLLAMA_MODEL` precisa ser o nome exato que o servidor lista em `GET <OLLAMA_URL>/api/tags`. O padrão é `qwen3.8:27b`. `OLLAMA_API_KEY`, opcional, vai como token `Bearer`.
- O `ground.py` no servidor precisa só de `requests`, `pillow` e `opencv-python`, sem `torch`. O `verify.py` ainda roda o YOLO na máquina local.
- As saídas vão para pastas próprias (`qwen_ollama`, `yolo_qwen_ollama`), para não sobrescrever as do Qwen3-VL-4B local. O `cost.json` guarda o nome do modelo, e `vram_peak_mb` fica vazio, porque a memória é a do servidor.
- O `bench.py` confere se o modelo do servidor usa a grade 0–1000 do Qwen3-VL. Se os pontos errarem os discos, ajuste `COORDINATE_SCALE` antes de rodar nas imagens reais.
- O `P(yes)` do `verify.py` vem das log-probabilidades do primeiro token. Se o servidor não as devolver, o script avisa e usa 0 ou 1 a partir da resposta em texto, e o `--rethreshold` deixa de ter efeito.
