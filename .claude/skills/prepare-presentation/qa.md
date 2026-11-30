# Perguntas prováveis

Respostas curtas, com os números de `docs/experimentos.md`. Se um número mudar lá, mude aqui. Entre parênteses, quem responde, pela parte de cada um; os outros também devem saber o essencial.

**Por que não somar as 12 vistas?** (Leonardo)
A mesma pessoa aparece em várias vistas. Somando, o erro médio no teste é de 29,5 pessoas por ciclo, e de 44 a 66 nos ciclos cheios; contando cada pessoa uma vez, cai para 2,5.

**Como funciona a captura?** (João Pedro)
O `capture_presets.py` acha os presets `COUNT_A` a `COUNT_L` pelo nome e chama cada um duas vezes, porque com uma chamada só a imagem pode ficar fora de foco. Antes do snapshot por HTTP, espera a imagem parar de mudar, olhando o tamanho do JPEG, já que estabilizar leva de 3 a mais de 5 s. Vídeo por RTSP ficou de fora porque a câmera derrubava as conexões. Um ciclo leva cerca de 55 s, e a câmera é do auditório: antes de capturar, conferimos se não há evento, e depois a devolvemos a um preset dele (`--return-to`).

**Por que uma homografia resolve?** (João Pedro)
A câmera só gira e dá zoom em torno do próprio centro óptico. Nesse caso, duas vistas se relacionam por H = K_B · R · K_A⁻¹, exata em qualquer profundidade: não precisa de 3D nem da distância de cada pessoa.

**Como estimaram a homografia sem medir a câmera?** (Anderson)
Das próprias imagens: pontos SIFT, teste de razão de Lowe e RANSAC, somando os casamentos dos 7 ciclos completos para o fundo vencer quem se mexeu. Ficaram 15 pares diretos, com erro mediano de 1,3 a 2,0 px, e os outros encadeados. Uma pessoa projetada de uma vista para outra cai a 4–6 px da detecção dela.

**E se alguém mexer num preset?** (João Pedro)
A calibração vale enquanto os presets `COUNT_` não mudarem. Regravar um preset exige rodar `calibrate_views.py` de novo.

**Por que não treinaram uma rede?** (Anderson)
Há pouco dado rotulado: 8 ciclos de 12 vistas, quase todos de uma reunião. O YOLO26m-pose, pré-treinado no COCO, já detecta pessoas; o ajuste foi de regras e limiares, escolhidos nos ciclos de desenvolvimento.

**Por que um YOLO de pose, e não só de caixas?** (Anderson)
Os pontos do corpo servem três vezes: exigir um ponto do rosto (nariz, olhos ou orelhas) descarta pedaços de corpo; o meio dos ombros vira o ponto-âncora que a deduplicação projeta entre as vistas; e os pontos separam sentado de em pé.

**O que mudou no ajuste do YOLO?** (Leonardo)
Exigir um ponto do rosto, descartar a pessoa cortada pela borda de um bloco, blocos 3×3 nas vistas amplas, não juntar caixas sobrepostas com cabeças distantes e baixar a confiança de 0,35 para 0,25. O erro médio no teste caiu de 7,2 para 2,5.

**Por que o multimodal sozinho perde?** (Francisco)
Ele deixa de ver gente no fundo e inventa pessoas. Nos close-ups F e G, o Qwen de 27B responde que não há ninguém (F1 zero em G). Erro médio no teste: 13,7 com o 27B e 31,7 com o 4B, contra 2,5 do YOLO.

**Então para que serve o Qwen?** (Francisco)
Conferindo os recortes do YOLO, ele empata com o YOLO: 2,2 e 2,3 contra 2,5. O que sobra de erro no YOLO são partes de gente de verdade, que um "é uma pessoa?" aprova. O 27B não ganha do 4B e custa mais.

**Qual é o maior erro que sobra?** (Francisco)
Gente em pé: às 20h32, com 28 pessoas em pé, os métodos com YOLO deixam de contar 20 a 22. Nenhum ciclo de desenvolvimento tem gente em pé marcada, então isso ainda não foi atacado.

**O teste é confiável?** (Leonardo)
Tudo foi escolhido no desenvolvimento, e o teste rodou uma vez. O teste tem 6 ciclos: três com a sala quase vazia e três cheios, dois deles da mesma reunião do desenvolvimento, com 30 a 45 minutos de diferença, então o teste ainda é otimista; e com 6 ciclos, diferenças de 1 ou 2 pessoas estão dentro do ruído. Um dos ciclos cheios de teste é de outra reunião, 26/11 às 20h06, rotulado com tudo já congelado.

**Como fizeram o gabarito?** (Leonardo)
Num rotulador próprio: um ponto por cabeça em cada vista, ligado entre as vistas por "fantasmas" projetados pela mesma homografia. Foi rotulado do zero, sem as saídas dos métodos na tela, contando toda pessoa visível, sentada ou em pé. Cada ciclo tem um anotador só, então a concordância humana não foi medida.

**Quando uma detecção conta como acerto?** (Leonardo)
Quando o ponto da cabeça no gabarito cai dentro da caixa da detecção, ou a até 30 px nos métodos que só dão pontos, com casamento um para um. Pessoas marcadas como dúvida não contam, e só entram as vistas conferidas pelo anotador. O F1 por imagem sai desses casamentos; o MAE compara só os totais de cada ciclo.

**E a privacidade?** (João Pedro)
As imagens mostram pessoas identificáveis (LGPD). Ficam fora do git; o YOLO roda na máquina da equipe e o Qwen no servidor da universidade, sem API externa. O repositório publica só coordenadas.

**Quanto custa rodar?** (Anderson)
A captura de um ciclo leva cerca de 55 s. O YOLO leva uns 2 minutos por ciclo na CPU de um Mac; YOLO + Qwen, de 140 a 220 s.

**Usaram IA generativa?** (Francisco)
Sim, o Claude Code (Claude Opus 5.5 e Sonnet 5.5), em código, documentação e nos esqueletos do relatório, do pôster e dos slides. Os prompts estão no relatório, e cada um explica o código da própria parte.

**E os ciclos de 26/11?** (Francisco)
São 13 ciclos de outra reunião, das 19h03 às 20h35, rodados com tudo congelado. O das 20h06 tem gabarito e é um dos ciclos de teste. Os outros 12 não medem acerto, mas mostram a sala enchendo até ~114 pessoas e esvaziando em minutos. E confirmam o teste: o Qwen3.5-4B aprovou 1513 de 1516 recortes do YOLO, e o YOLO + Qwen ficou a no máximo 3 pessoas do YOLO sozinho.

**As fotos do pôster não ferem a LGPD?** (João Pedro)
Os rostos foram borrados e cada foto foi conferida pela equipe antes de entrar. As fotos ficam fora do repositório, e o vídeo e os slides, que são públicos, não têm foto nenhuma.
