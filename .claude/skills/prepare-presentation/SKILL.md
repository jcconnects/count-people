---
name: prepare-presentation
description: Preparar a apresentação do grupo (sessão de pôsteres de 02/12 e fala do vídeo), com roteiro, divisão entre os quatro, ensaio e perguntas prováveis do professor. Use quando alguém for montar a fala, ensaiar ou se preparar para as perguntas.
---

# Preparar a apresentação

A sessão de pôsteres (02/12, presencial, diante do pôster impresso) e o vídeo (o grupo apresentando os slides) contam a mesma história, na ordem do roteiro do pôster em `docs/experimentos.md`: problema, ideia (homografia), pipeline, gabarito, resultados, onde cada método erra, conclusões e limitações.

## Passos

1. **Mensagem central**, a do roteiro do pôster: com a câmera PTZ e homografias entre as vistas, dá para contar o auditório com erro de cerca de 5 pessoas em 125, e um detector (YOLO) bate um modelo multimodal de 27B.
2. **Pitch de 1 minuto** para quem passa pelo pôster: problema, ideia e resultado. Escreva e cronometre.
3. **Divisão entre os quatro**, cada um na parte que fez (tabela Equipe do README): câmera e captura; trilha YOLO; plano, deduplicação e gabarito; multimodal, rotulador e resultados. Cada parte termina numa frase que passa para a seguinte.
4. **Notas do apresentador** nos slides, com o que cada um fala em cada página (`finish-slides`).
5. **Perguntas prováveis:** treine as respostas de [qa.md](qa.md) e acrescente lá as perguntas novas que surgirem nos ensaios.
6. **Código gerado por IA:** o professor pede que cada um explique o código que a IA gerou. Cada integrante prepara, para cada arquivo da própria parte, o que entra, o que sai e a ideia central, a partir de `docs/pipeline.md` e `docs/experimentos.md`.
7. **Ensaio completo** duas vezes, com cronômetro, revezando quem faz as perguntas.
8. **Para o dia 02/12:** o pôster impresso, os slides em PDF no notebook (vale mesmo sem internet) e o link do repositório à mão.

## Pronto quando

- cada um tem a sua parte escrita e cronometrada, e o pitch cabe em 1 minuto;
- cada pergunta de `qa.md` tem alguém que a responde sem ler;
- cada integrante explica de cabeça o código da própria parte.
