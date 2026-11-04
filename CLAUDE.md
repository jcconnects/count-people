# count-people

Conta quantas pessoas estão sentadas num auditório durante reuniões, a partir de snapshots da câmera PTZ da sala. Visão geral e situação: `README.md`. Detalhes das etapas: `docs/pipeline.md`. Formatos entre as etapas: `docs/formats.md`. Papéis e fluxo de trabalho da equipe: `docs/team.md`. Referência da câmera: `docs/camera.md`.

## Pipeline

1. Captura: `capture_presets.py`. Pronta.
2. Mapa de cadeiras: uma região por cadeira numa imagem do auditório vazio, em cada vista. Não iniciada.
3. Ocupação: para cada região de cadeira, decidir se há alguém sentado, com duas trilhas de IA: um detector YOLO e um modelo multimodal pequeno. As duas rodam localmente, na GPU da equipe. Em andamento: contagem da sala em `occupancy/yolo/` (`calibrate_views.py` uma vez, depois `count_room.py`; `viewer.py` abre a interface local). A visão computacional clássica foi abandonada em 2026-10-09; os motivos estão em `docs/pipeline.md`.

Todas as etapas usam as mesmas 12 vistas, os presets `COUNT_A` a `COUNT_L` da câmera. Um preset volta sempre ao mesmo enquadramento, e é isso que permite desenhar o mapa de cadeiras uma vez por vista.

## Equipe

Quatro papéis (detalhes em `docs/team.md`): A captura e avaliação (@jcconnects), B mapa de cadeiras, C trilha YOLO, D trilha multimodal. As tarefas são issues no GitHub, com uma label por papel e um milestone por fase. Um formato de `docs/formats.md` só muda por PR aprovado pelos papéis que leem aquele arquivo.

## A câmera é compartilhada

- O auditório filma seus eventos com ela. Antes de qualquer coisa que a mova (`capture_presets.py`, `ReqPresetCtrl` `Call`, `ReqPtzCtrl`), busque um snapshot e olhe; se parecer que há um evento acontecendo, pare e pergunte.
- Nunca use `Set` ou `Del` em presets que não sejam `COUNT_<letra>`. Os IDs 0 a 15 são do auditório.
- Fique em leituras, chamadas de preset e movimentos PTZ. Os comandos marcados com ⚠ em `docs/command-reference.md` (reinicialização, restauração de fábrica, firmware, rede, usuários) precisam do aval explícito do usuário.
- Ela só é acessível na rede do auditório (`192.168.50.205`). Se não responder, diga isso em vez de sondar outras portas ou insistir.

## Fatos da câmera que pegam

- Encontre presets pelo nome exato, `^COUNT_[A-Z]$`, via `ReqGetPreset`; nunca fixe IDs no código (hoje são 34 e 37 a 47).
- Chame um preset duas vezes, esperando a imagem estabilizar depois de cada chamada, senão ela pode ficar fora de foco. Estável quer dizer que o tamanho do JPEG do snapshot fica dentro de ~2% em três leituras seguidas; estabilizar leva de 3 a mais de 5 s, então não use esperas fixas.
- Imagens: `GET http://192.168.50.205:2000/snapshot/PROFILE_000`, sem autenticação. Conexões RTSP são derrubadas; não use.
- Controle: `POST /cmdparse` com as credenciais em base64 em toda requisição. `nResult` 0 é sucesso, -55 é sucesso com aviso de senha padrão, -56 é credencial errada.
- Rajadas de requisições travam a câmera por ~30 s. Espace as requisições de controle e tente de novo com backoff (`with_retries` em `capture_presets.py`).
- Os 69 comandos: `docs/command-reference.md`. Quando ele lista um `wCmdId` para um comando, envie; sem ele a câmera responde `200` com o corpo vazio.

## Comandos

```bash
python3 capture_presets.py [COUNT_A ...] [--recalls N] [--min-wait S] [--max-wait S] [--return-to PRESET]
```

## Convenções

- `capture_presets.py` usa só a biblioteca padrão, para rodar em qualquer máquina na rede do auditório. Mantenha assim.
- As credenciais vêm de `CAMERA_USER` e `CAMERA_PASSWORD` (padrão `admin` / `admin`). Não fixe outras no código.
- A documentação é em português. Identificadores (pastas, arquivos, campos, comandos) ficam em inglês.
- Quando uma mudança afeta o que a documentação descreve (presets, situação das etapas, comportamento da câmera, formatos), atualize `README.md` e `docs/` na mesma mudança.

## Dados

Snapshots de reunião mostram pessoas identificáveis, o que é dado pessoal pela LGPD. Nunca commite imagens que mostrem pessoas; `snapshots/` está no `.gitignore`. Nenhuma imagem de reunião vai para API externa: os modelos das duas trilhas rodam na GPU da equipe. Isso inclui abrir as fotos ou as imagens anotadas em `results/` numa conversa com IA; confira resultados pelos CSVs. Para testar a interface (`viewer.py`) com prints, use imagens sintéticas no lugar das reais. O `viewer.py` escuta só em `127.0.0.1`; não troque para `0.0.0.0`. `docs/imgs/` guarda capturas reais e está no `.gitignore`. As referências vazias em `references/` podem ser commitadas depois de conferir que ninguém aparece nelas.
