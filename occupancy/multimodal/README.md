# Trilha multimodal: Qwen3-VL-4B

Dois experimentos com o mesmo modelo, Qwen3-VL-4B-Instruct em 4 bits, rodando na GPU local (6 GB). Nenhuma imagem vai para API externa. Os pesos (~8 GB) baixam do Hugging Face no primeiro uso.

```bash
.venv/Scripts/python -X utf8 occupancy/multimodal/bench.py     # antes de tudo: coordenadas, tempo e VRAM, com imagens sintéticas
.venv/Scripts/python -X utf8 occupancy/multimodal/ground.py    # multimodal: um ponto por cabeça  -> results/qwen/
.venv/Scripts/python -X utf8 occupancy/multimodal/verify.py    # YOLO propõe, Qwen confere      -> results/yolo_qwen/
python -X utf8 occupancy/dedup.py results/qwen results/yolo_qwen
```

- **`ground.py`**: corta cada vista em 6 blocos sobrepostos e pede ao modelo um ponto na cabeça de cada pessoa. Pontos repetidos na sobreposição são juntados. Saída só com pontos (`x1..y2` vazios). As respostas cruas ficam em `answers.jsonl`, para depurar a leitura.
- **`verify.py`**: o YOLO roda com confiança 0,15 (contra 0,35 sozinho) e o modelo responde, para cada recorte, se há uma pessoa. `score` é a probabilidade de "yes". Todos os candidatos ficam em `candidates.csv`; `--rethreshold P` refaz o `detections.csv` com outro limiar sem rodar o modelo de novo. Ajuste o limiar só nos ciclos de desenvolvimento.
- **`bench.py`**: confere em imagens sintéticas que as coordenadas do modelo estão na grade 0–1000 (`COORDINATE_SCALE` em `qwen.py`) e mede segundos e VRAM por bloco e por recorte.
