# count-people

Conta quantas pessoas estão num auditório durante reuniões, sentadas ou em pé, a partir de snapshots da câmera PTZ da sala. Visão geral e situação: `README.md`. Detalhes das etapas: `docs/pipeline.md`. Formatos entre as etapas: `docs/formats.md`. Papéis e fluxo de trabalho da equipe: `docs/team.md`. Referência da câmera: `docs/camera.md`. Entrega da disciplina (prazos, regras do Moodle, onde está cada tarefa): `docs/entrega.md`.

## Pipeline

Plano v2 (2026-11-22): `12 imagens ─► detecção ─► detections.csv ─► deduplicação ─► total`.

1. Captura: `capture_presets.py`. Pronta.
2. Detecção, três experimentos que só trocam esta etapa: YOLO (`occupancy/yolo/`), Qwen por grounding (`occupancy/multimodal/ground.py`) e YOLO + Qwen verificando recortes (`occupancy/multimodal/verify.py`). Todos escrevem `results/<método>/<run>/detections.csv`. O YOLO roda local; o Qwen, no servidor Ollama da universidade (`OLLAMA_URL` no `.env`) ou na GPU local. Feitos; resultados em `docs/experimentos.md`.
3. Deduplicação: `occupancy/dedup.py`, comum a todos, com as homografias entre vistas de `occupancy/yolo/calibration.json`. Pronta.
4. Avaliação: `evaluation/evaluate.py` contra o gabarito por pessoa, rotulado com `evaluation/annotator/`. 8 ciclos rotulados (7 de 22/10 e 01/10, 1 de 26/11); divisão em `evaluation/splits.json`, e o teste só roda com tudo congelado.

O mapa de cadeiras saiu do plano em 2026-11-22 e a visão computacional clássica em 2026-10-09; os motivos estão em `docs/pipeline.md`. Todas as etapas usam as mesmas 12 vistas, os presets `COUNT_A` a `COUNT_L` da câmera. Um preset volta sempre ao mesmo enquadramento, e é isso que permite calibrar as homografias uma vez.

Os pacotes de GPU (`torch` com CUDA, `ultralytics`, `transformers`, `bitsandbytes`) ficam em `.venv/`; rode a detecção com `.venv/Scripts/python`. Deduplicação, avaliador e ferramenta de gabarito usam só a biblioteca padrão.

## Equipe

Quatro papéis (detalhes em `docs/team.md`): A captura e avaliação (@jcconnects), B gabarito, C trilha YOLO, D trilha multimodal. Um formato de `docs/formats.md` só muda por PR aprovado pelos papéis que leem aquele arquivo.

## A câmera é compartilhada

- O auditório filma seus eventos com ela. Antes de qualquer coisa que a mova (`capture_presets.py`, `ReqPresetCtrl` `Call`, `ReqPtzCtrl`), busque um snapshot e olhe; se parecer que há um evento acontecendo, pare e pergunte.
- Nunca use `Set` ou `Del` em presets que não sejam `COUNT_<letra>`. Os IDs 0 a 15 são do auditório.
- Fique em leituras, chamadas de preset e movimentos PTZ. Os comandos marcados com ⚠ em `docs/command-reference.md` (reinicialização, restauração de fábrica, firmware, rede, usuários) precisam do aval explícito do usuário.
- Ela só é acessível na rede do auditório (`192.168.50.205`). Se não responder, diga isso em vez de sondar outras portas ou insistir.

## Fatos da câmera que pegam

- Encontre presets pelo nome exato, `^COUNT_[A-Z]$`, via `ReqGetPreset`; nunca fixe IDs no código (hoje são 34 e 37 a 47).
- Chame um preset duas vezes, esperando a imagem estabilizar depois de cada chamada, senão ela pode ficar fora de foco. Estável quer dizer que o tamanho do JPEG do snapshot fica dentro de ~2% em leituras seguidas: duas antes da segunda chamada, que só espera o movimento terminar (`--move-wait`), e três antes do snapshot, que espera também o foco (`--min-wait`). Encurtar a espera antes da segunda chamada (0,2 s com 5% de tolerância) deixou close-ups fora de foco; foco vale mais que velocidade. Estabilizar leva de 3 a mais de 5 s, então não use esperas fixas.
- Imagens: `GET http://192.168.50.205:2000/snapshot/PROFILE_000`, sem autenticação. Conexões RTSP são derrubadas; não use.
- Controle: `POST /cmdparse` com as credenciais em base64 em toda requisição. `nResult` 0 é sucesso, -55 é sucesso com aviso de senha padrão, -56 é credencial errada.
- Rajadas de requisições travam a câmera por ~30 s. Espace as requisições de controle e tente de novo com backoff (`with_retries` em `capture_presets.py`).
- Os 69 comandos: `docs/command-reference.md`. Quando ele lista um `wCmdId` para um comando, envie; sem ele a câmera responde `200` com o corpo vazio.

## Comandos

```bash
python3 capture_presets.py [COUNT_A ...] [--recalls N] [--move-wait S] [--min-wait S] [--max-wait S] [--return-to PRESET]
```

## Convenções

- `capture_presets.py`, `occupancy/dedup.py` e `evaluation/` usam só a biblioteca padrão, para rodar em qualquer máquina. Mantenha assim.
- As credenciais vêm de `CAMERA_USER` e `CAMERA_PASSWORD` (padrão `admin` / `admin`). Não fixe outras no código.
- A documentação é em português. Identificadores (pastas, arquivos, campos, comandos) ficam em inglês.
- Quando uma mudança afeta o que a documentação descreve (presets, situação das etapas, comportamento da câmera, formatos), atualize `README.md` e `docs/` na mesma mudança.

## Dados

Snapshots de reunião mostram pessoas identificáveis, o que é dado pessoal pela LGPD. Nunca commite imagens que mostrem pessoas; `snapshots/` está no `.gitignore`. Nenhuma imagem de reunião vai para API externa: os modelos rodam na GPU da equipe ou no servidor Ollama da universidade, cujo endereço fica só no `.env` (fora do git). As estatísticas de uso do Ultralytics ficam desligadas: `count_people.py` grava `sync=False` nas configurações dele ao ser importado. Isso inclui abrir as fotos ou as imagens anotadas em `results/` numa conversa com IA; confira resultados pelos CSVs. Para testar as interfaces (`viewer.py`, `evaluation/annotator/`) com prints, use imagens sintéticas no lugar das reais. As duas escutam só em `127.0.0.1`; não troque para `0.0.0.0`. O gabarito (`evaluation/groundtruth/`) e os `detections.csv` têm só coordenadas e podem ser commitados. `docs/imgs/` guarda capturas reais e está no `.gitignore`.
