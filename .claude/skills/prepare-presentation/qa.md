# Perguntas prováveis

Respostas curtas, com os números de `docs/experimentos.md`. Se um número mudar lá, mude aqui.

**Por que não somar as 12 vistas?**
A mesma pessoa aparece em várias vistas. Somando, o erro médio no teste é de 55 pessoas; contando cada pessoa uma vez, cai para cerca de 6.

**Por que uma homografia resolve?**
A câmera só gira e dá zoom em torno do próprio centro óptico. Nesse caso, duas vistas se relacionam por H = K_B · R · K_A⁻¹, exata em qualquer profundidade: não precisa de 3D nem da distância de cada pessoa.

**Como estimaram a homografia sem medir a câmera?**
Das próprias imagens: pontos SIFT, teste de razão de Lowe e RANSAC, somando os casamentos dos 7 ciclos completos para o fundo vencer quem se mexeu. Ficaram 15 pares diretos, com erro mediano de 1,3 a 2,0 px, e os outros encadeados. Uma pessoa projetada de uma vista para outra cai a 4–6 px da detecção dela.

**E se alguém mexer num preset?**
A calibração vale enquanto os presets `COUNT_` não mudarem. Regravar um preset exige rodar `calibrate_views.py` de novo.

**Por que não treinaram uma rede?**
Há pouco dado rotulado: 8 ciclos, de uma reunião só. O YOLO26m-pose, pré-treinado no COCO, já detecta pessoas; o ajuste foi de regras e limiares, escolhidos nos ciclos de desenvolvimento.

**O que mudou no ajuste do YOLO?**
Exigir um ponto do rosto, descartar a pessoa cortada pela borda de um bloco, blocos 3×3 nas vistas amplas, não juntar caixas sobrepostas com cabeças distantes e baixar a confiança de 0,35 para 0,25. O erro médio no teste caiu de 14,5 para 6,0.

**Por que o multimodal sozinho perde?**
Ele deixa de ver gente no fundo e inventa pessoas. Nos close-ups F e G, o Qwen de 27B responde que não há ninguém (F1 zero em G). Erro médio no teste: 25,5 com o 27B e 64,5 com o 4B, contra 6,0 do YOLO.

**Então para que serve o Qwen?**
Conferindo os recortes do YOLO, ele empata com o YOLO: 5,0 e 5,5 contra 6,0. O que sobra de erro no YOLO são partes de gente de verdade, que um "é uma pessoa?" aprova. O 27B não ganha do 4B e custa mais.

**Qual é o maior erro que sobra?**
Gente em pé: às 20h32, com 28 pessoas em pé, os métodos com YOLO deixam de contar 20 a 22. Nenhum ciclo de desenvolvimento tem gente em pé marcada, então isso ainda não foi atacado.

**O teste é confiável?**
Tudo foi escolhido no desenvolvimento, e o teste rodou uma vez. Mas desenvolvimento e teste vêm da mesma reunião, com 30 a 45 minutos de diferença, então o teste é otimista; e com 2 ciclos de teste, diferenças de 1 ou 2 pessoas estão dentro do ruído. Os 13 ciclos de 26/11, ainda sem gabarito, seriam o teste independente.

**Como fizeram o gabarito?**
Num rotulador próprio: um ponto por cabeça em cada vista, ligado entre as vistas por "fantasmas" projetados pela mesma homografia. Foi rotulado do zero, sem as saídas dos métodos na tela, contando toda pessoa visível, sentada ou em pé. Cada ciclo tem um anotador só, então a concordância humana não foi medida.

**E a privacidade?**
As imagens mostram pessoas identificáveis (LGPD). Ficam fora do git; o YOLO roda na máquina da equipe e o Qwen no servidor da universidade, sem API externa. O repositório publica só coordenadas.

**Quanto custa rodar?**
A captura de um ciclo leva cerca de 55 s. O YOLO leva uns 2 minutos por ciclo na CPU de um Mac; YOLO + Qwen, de 140 a 220 s.

**Usaram IA generativa?**
Sim, o Claude Code (Claude Opus 5.5 e Sonnet 5.5), em código, documentação e nos esqueletos do relatório, do pôster e dos slides. Os prompts estão no relatório, e cada um explica o código da própria parte.
