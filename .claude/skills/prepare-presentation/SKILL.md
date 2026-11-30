---
name: prepare-presentation
description: Preparar a apresentação do grupo (sessão de pôsteres de 02/12 e fala do vídeo), com roteiro, divisão entre os quatro, ensaio e perguntas prováveis do professor. Use quando alguém for montar a fala, ensaiar ou se preparar para as perguntas.
---

# Preparar a apresentação

A sessão de pôsteres (02/12, presencial, diante do pôster impresso) e o vídeo (o grupo apresentando os slides) contam a mesma história, na ordem do roteiro do pôster em `docs/experimentos.md`: problema, ideia (homografia), pipeline, gabarito, resultados, onde cada método erra, conclusões e limitações.

## Passos

1. **Mensagem central**, a do roteiro do pôster: com a câmera PTZ e homografias entre as vistas, dá para contar o auditório com erro médio de 2,5 pessoas por ciclo no teste (4 nos três ciclos cheios, de 111 a 125 pessoas), e um detector (YOLO) bate um modelo multimodal de 27B.
2. **Pitch de 1 minuto** para quem passa pelo pôster: problema, ideia e resultado, escrito em [pitch.md](pitch.md). Os quatro precisam saber dizê-lo, porque quem passa fala com quem estiver diante do pôster. Cronometre.
3. **Divisão entre os quatro**, cada um no que fez (tabela Equipe do README), em blocos seguidos do deck, cada um aberto por uma divisória: João Pedro (problema, câmera e homografia), Leonardo (pipeline, deduplicação e gabarito), Anderson (experimentos e resultados) e Francisco (análise, conclusões e código). Cada parte termina numa frase que passa para a seguinte.
4. **Notas do apresentador** nos slides, com o que cada um fala em cada página (`finish-slides`).
5. **Perguntas prováveis:** cada pergunta de [qa.md](qa.md) tem quem a responde. Treine as suas e acrescente lá as perguntas novas que surgirem nos ensaios.
6. **Código gerado por IA:** o professor pede que cada um explique o código que a IA gerou. Cada integrante prepara, para cada arquivo da própria parte, o que entra, o que sai e a ideia central, partindo da tabela "O código gerado, arquivo por arquivo" do relatório, de `docs/pipeline.md` e de `docs/experimentos.md`. Os arquivos de cada um: João Pedro, `capture_presets.py`; Anderson, `occupancy/yolo/` (`count_people.py`, `count_room.py`, `calibrate_views.py` e `viewer.py`); Leonardo, `occupancy/dedup.py`, `evaluation/evaluate.py` e os ajustes do YOLO; Francisco, `occupancy/multimodal/` e `evaluation/annotator/`.
7. **Ensaio completo** duas vezes, com cronômetro, revezando quem faz as perguntas.
8. **Para o dia 02/12:** o pôster impresso, os slides em PDF no notebook (vale mesmo sem internet) e o link do repositório à mão.

## Pronto quando

- cada um tem a sua parte escrita e cronometrada, e o pitch cabe em 1 minuto;
- cada pergunta de `qa.md` tem alguém que a responde sem ler;
- cada integrante explica de cabeça o código da própria parte.
