---
name: record-video
description: Gravar, converter (MP4 1920×1080 em H.265) e publicar no YouTube o vídeo da entrega. Use quando alguém for gravar, editar, converter ou subir o vídeo.
---

# Gravar o vídeo

O Moodle pede o grupo apresentando os slides, com exemplos de uso do código, em MP4 1920×1080 com codec H.265 (`-crf 28`), e uma tela final com o endereço do vídeo no YouTube. O roteiro e a divisão das falas vêm de `prepare-presentation`.

## Passos

1. **Endereço da tela final, antes de gravar.** O link de um vídeo só existe depois do upload, e o YouTube não troca o arquivo de um vídeo já enviado. Crie uma playlist do projeto no YouTube e ponha o endereço dela na tela final; no passo 7, o vídeo entra nessa playlist.
2. **Gravação em 1920×1080:** OBS (Windows, macOS e Linux), com tela e saída em 1920×1080; no Mac também serve Cmd+Shift+5. Os slides vão em tela cheia, pelo modo Present do open-slide. Cada pessoa pode gravar o próprio trecho.
3. **Exemplos de uso do código**, mostrando só texto e números, porque o vídeo é público:
   - `python3 -X utf8 evaluation/evaluate.py results/yolo --split test`, que imprime a tabela do teste;
   - `python3 capture_presets.py --help`, que mostra as opções da captura;
   - o `typst compile` do relatório, que monta as tabelas a partir dos resultados.
   Snapshots, imagens anotadas de `results/` e o `viewer.py` com ciclos reais ficam fora (LGPD).
4. **Montagem:** junte os trechos num editor (iMovie, DaVinci Resolve, Shotcut ou CapCut), termine com a tela final do passo 1 por alguns segundos e exporte em 1920×1080.
5. **Conversão para H.265** (instale o ffmpeg com `brew install ffmpeg` no Mac ou `winget install Gyan.FFmpeg` no Windows):
   ```bash
   ffmpeg -i montado.mp4 -vf "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2" -c:v libx265 -crf 28 -tag:v hvc1 -c:a aac -b:a 128k video.mp4
   ```
   O `scale` e o `pad` garantem 1920×1080 mesmo se a gravação saiu em outra resolução, e o `-tag:v hvc1` faz o arquivo abrir no QuickTime.
6. **Conferência:** `ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,width,height -of csv=p=0 video.mp4` deve dar `hevc,1920,1080`.
7. **Publicação:** suba o `video.mp4` no YouTube como "não listado" (quem tem o link assiste), ponha-o na playlist do passo 1 e copie o link do vídeo.
8. **Onde vai o link:** último slide (`finish-slides`), seção Links do relatório (`finish-report`) e a tarefa do vídeo no Moodle, junto com o `video.mp4`.

## Pronto quando

- o `ffprobe` dá `hevc,1920,1080`;
- o endereço da tela final leva ao vídeo;
- o link está no último slide, no relatório e na tarefa do Moodle.
