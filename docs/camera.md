# A câmera

Uma câmera PTZ instalada no lado do palco do auditório, voltada para a plateia.

| | |
|---|---|
| Endereço | `192.168.50.205`, acessível só na rede do auditório |
| Modelo | PTZ genérica "IPC", firmware 2.00 (2023-04-19) |
| Vídeo | H.264, stream principal de 1920×1080, substream com 640 de largura |
| Giro horizontal | Cerca de 150°, não uma volta completa: o limite esquerdo aponta para o palco, o direito para o fundo da plateia |
| Portas | 80 interface web e API de controle · 554 RTSP · 2000 ONVIF e snapshots |

## Tirar uma foto

```bash
curl -o frame.jpg http://192.168.50.205:2000/snapshot/PROFILE_000   # 1920×1080, sem login
```

`PROFILE_001` devolve o substream de 640 de largura. Prefira isto ao RTSP, cujas conexões foram derrubadas nos testes.

A URL de snapshot vem do serviço ONVIF da câmera na porta 2000 (device, media, PTZ e imaging), que clientes ONVIF comuns podem usar com as mesmas credenciais.

## Enviar comandos

Todo comando é um POST para um único endpoint. As credenciais vão em base64 em toda requisição; não há sessão.

```bash
curl -s -X POST http://192.168.50.205/cmdparse \
  --data 'ReqUserName=YWRtaW4=&ReqUserPwd=YWRtaW4=&CmdData={"Cmd":"ReqPresetCtrl","Content":{"PresetCmd":"Call","PresetID":34,"PresetName":""}}'
```

A resposta repete o comando com o prefixo `Asw`, por exemplo `{"Cmd":"AswPresetCtrl","Content":{"nResult":0}}`.

| `nResult` | Significado |
|---|---|
| `0` | Sucesso |
| `-55` | Login aceito, mas a câmera pede a troca da senha padrão |
| `-56` | Usuário ou senha errados |

Os comandos que este projeto usa:

| Comando | `Content` | O que faz |
|---|---|---|
| `ReqGetPreset` | `{}` | Lista os presets (`PresetID`, `PresetName`) |
| `ReqPresetCtrl` | `PresetCmd` (`Call`, `Set` ou `Del`), `PresetID`, `PresetName` | Chama, salva ou apaga um preset |
| `ReqPtzCtrl` | `PtzCmd`, `ParamH`, `ParamV` (velocidades) | Inicia um movimento (`Left`, `Up`, `ZoomTele`, `FocusNear`, …) que continua até `Stop` |
| `ReqGetRtspUrl` | `{}` | Lista as URLs dos streams RTSP |

Os 69 comandos, com seus parâmetros: [command-reference.md](command-reference.md).

## Presets

As vistas do projeto são `COUNT_A` a `COUNT_L`. Os IDs têm lacunas, então procure os presets pelo nome com `ReqGetPreset`, nunca pelo ID.

| Presets | IDs | Vista |
|---|---|---|
| `COUNT_A` | 34 | Ampla |
| `COUNT_B` a `COUNT_H` | 37 a 43 | Close-ups de blocos menores de assentos |
| `COUNT_I` a `COUNT_L` | 44 a 47 | Amplas |

Os outros presets da câmera, IDs 0 a 15 (`Palcogeral`, `TRIBUNA`, `MESA`, `PORTA1`, …), são do auditório, que os usa para filmar eventos. Não mexa neles.

## Peculiaridades

- **Chame duas vezes para ter foco.** Depois de uma única chamada, a imagem pode ficar fora de foco indefinidamente. Chamar o mesmo preset de novo, com a câmera já na posição, faz ela refocar. Antes dessa segunda chamada basta o movimento terminar (duas leituras estáveis, a partir de 0,5 s; com 0,2 s e 5% de tolerância a segunda chamada saiu cedo demais, e `COUNT_F` e `COUNT_G` ficaram fora de foco na rodada `20261126_201526`, que foi mantida e tem essa nota no `manifest.json`); antes do snapshot, o foco também (três leituras, a partir de 1 s). As leituras vêm a cada 0,2 s. `capture_presets.py` faz isso por padrão e leva ~55 s nas 12 vistas (eram ~90 s com 2 s de espera fixa antes de cada leitura e leituras a cada 0,5 s).
- **Estabilizar leva de 3 a mais de 5 segundos**, então uma espera fixa não é confiável. Observe o tamanho do JPEG do snapshot: ele cai enquanto a câmera se move, sobe enquanto ela foca e depois fica estável.
- **Rajadas de requisições travam a câmera** por cerca de 30 segundos. Espace as requisições de controle e tente de novo com backoff. Buscar snapshots duas vezes por segundo não deu problema.
- **Uma resposta `200` vazia** significa que a câmera travou ou que falta o `wCmdId` do comando. 33 comandos precisam dele, no nível de cima de `CmdData`; a [referência de comandos](command-reference.md) lista quais são.
- **A posição não pode ser lida.** O ONVIF aceita movimentos absolutos, mas sempre informa pan e tilt como 0, então os presets são o único jeito confiável de voltar a um enquadramento.

## Segurança

- A câmera ainda usa as credenciais de fábrica (`admin` / `admin`), e os snapshots não pedem login, então qualquer pessoa na rede do auditório pode ver a imagem.
- As credenciais trafegam em base64 por HTTP simples, o que equivale a texto puro.
- Se a senha mudar, passe-a para `capture_presets.py` por `CAMERA_USER` e `CAMERA_PASSWORD`.
