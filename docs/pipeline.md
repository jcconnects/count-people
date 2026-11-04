# Pipeline

![Esboço do pipeline](pipeline.png)

Todas as etapas trabalham sobre as mesmas doze vistas, os presets `COUNT_A` a `COUNT_L` da câmera. Chamar um preset devolve a câmera sempre ao mesmo enquadramento, então uma cadeira aparece nos mesmos pixels em toda captura daquela vista. É isso que permite mapear as cadeiras uma vez por vista e reaproveitar o mapa em todas as reuniões.

Os arquivos que cada etapa entrega à seguinte estão em [formats.md](formats.md). Quem cuida de cada etapa: [team.md](team.md).

## 1. Pegar imagens: pronta

`capture_presets.py` chama cada preset `COUNT_` (duas vezes, por causa do foco), espera a imagem estabilizar e a salva.

- Saída: `snapshots/<timestamp>/COUNT_X.jpg` (1920×1080) e um `manifest.json` com os IDs dos presets, os horários de captura e se cada imagem estabilizou.
- As próximas etapas precisam de dois tipos de captura:
  - **Referência vazia**: o auditório sem ninguém e com a iluminação de reunião, usada para desenhar o mapa de cadeiras. Ainda não foi tirada; a última execução (2026-10-01) ainda mostra algumas pessoas em `COUNT_D`, `COUNT_E` e `COUNT_L`.
  - **Durante reuniões**: o material a contar.

## 2. Mapa de cadeiras (*processar imagens e delimitar cada cadeira*): não iniciada

Objetivo: para cada vista, a região de cada cadeira na referência vazia, cada uma com um ID estável.

- Com doze vistas fixas, anotar à mão uma única vez (CVAT, Label Studio, LabelMe, …) é uma opção realista. A outra é detecção automática com correção manual: as cadeiras têm estofado azul sobre um piso claro, o que favorece segmentação por cor, e detectores de objetos de uso geral têm a classe "chair".
- As vistas se sobrepõem, então a mesma cadeira aparece em mais de uma imagem. Cada cadeira física deve ser contada em exatamente uma vista; decida qual vista é responsável por ela.
- Confira a cobertura: todo assento da sala deve pertencer a alguma vista. O primeiro levantamento mostrou que a câmera não gira o bastante para ver de frente os assentos do extremo direito.
- Saída: um arquivo por vista, `chairmap/COUNT_X.json`, no [formato do mapa de cadeiras](formats.md#mapa-de-cadeiras).

## 3. Ocupação (*decidir se cada cadeira está ocupada*): em andamento

Objetivo: decidir para cada região de cadeira se há alguém sentado nela e somar entre as vistas. O esboço prevê duas trilhas de IA, para comparar. As duas rodam localmente, na GPU da equipe: nenhuma imagem de reunião sai da máquina, o que resolve a questão da LGPD sem anonimização.

**YOLO (*usando YOLO*).** Detectar pessoas com um modelo pré-treinado da família YOLO e associar cada detecção a uma cadeira pela sobreposição com o polígono do mapa, no máximo uma pessoa por cadeira. Pontos-chave de pose ou o formato da caixa separam quem está sentado de quem está em pé.

**Multimodal (*usando IA multimodal*).** Perguntar a um modelo de visão e linguagem pequeno, para cada recorte de cadeira, se há alguém sentado nela. O modelo ainda não foi escolhido; a restrição é caber na GPU de casa da equipe, então a busca fica nos modelos de poucos bilhões de parâmetros (até ~7B, com quantização se precisar). O modelo entende a cena em vez de medir pixels, e por isso lida com bolsa, casaco e sombra sem regra escrita à mão.

A contagem da sala, sem mapa, já roda: [`occupancy/yolo/`](../occupancy/yolo/README.md), com resultados e conclusões. Como a câmera só gira em torno do próprio centro, uma homografia calibrada uma vez leva cada pixel de uma vista para as outras; cada pessoa é contada só na vista mais ampliada que a detectou. Na reunião de 22/10 isso dá de 136 a 148 pessoas, contra 198 a 210 somando as vistas. Ainda falta gabarito para medir o acerto. Relatório completo: [yolo-results.md](yolo-results.md).

As duas trilhas escrevem o mesmo [formato de resultado](formats.md#resultado-de-ocupação), então podem ser comparadas ou combinadas, por exemplo com o YOLO propondo e o modelo multimodal verificando cada recorte.

O que já apareceu em capturas reais e que as duas trilhas precisam tratar:

- Bolsas, casacos e notebooks deixados nos assentos: a região mudou, mas ninguém está sentado ali.
- Pessoas em pé ou andando nos corredores, e a equipe na mesa do fundo: presentes, mas não sentadas.
- A iluminação muda com a hora do dia; capturas à noite saem mais escuras e azuladas.
- Nas vistas amplas (`COUNT_A`, `COUNT_I` a `COUNT_L`), pessoas na frente podem esconder as fileiras de trás.

**Avaliação.** Contar à mão as pessoas sentadas em algumas capturas de reunião e comparar cada trilha com essas contagens, por vista e no total. O [gabarito](formats.md#gabarito) é por assento, para que erros que se cancelam no total não passem despercebidos.

### Por que abandonamos a visão computacional clássica (2026-10-09)

O plano original tinha uma trilha de métodos tradicionais: comparar cada região de cadeira com a mesma região da referência vazia (diferença de pixels, SSIM, histogramas de cor) e aplicar um limiar. Foi abandonada antes de começar, pelos problemas abaixo. Ficam registrados para ninguém propor de novo.

- **Toda sala precisa de uma configuração inicial.** Referência vazia com a iluminação certa, polígonos e limiares ajustados por vista e por cadeira. Nada disso transfere para outra sala.
- **Qualquer mudança no ambiente quebra a comparação.** Uma cadeira que saiu do lugar, um casaco deixado no assento, um cartaz novo na parede: a região fica diferente da referência e o método não sabe dizer se o que mudou é uma pessoa.
- **Pessoas ocupam uma área de pixels muito justa.** Nas vistas amplas, uma pessoa sentada muda poucos pixels da região da cadeira, e quem se inclina ou cruza as pernas sai do polígono. O sinal fica da mesma ordem que o ruído.
- **Sem semântica.** Pessoa, bolsa, sombra e reflexo do projetor são todos "diferente da referência". Separar os casos vira uma pilha de regras manuais que nunca fecha.
- **Iluminação.** Luz do dia, noite, projetor ligado ou cortina aberta mudam a cor e o brilho de toda a imagem. Precisaria de uma referência por condição de luz, ou de uma normalização que também distorce o sinal.
- **Deriva do enquadramento.** Alguns pixels de diferença entre chamadas do mesmo preset já desalinham a comparação pixel a pixel. Precisaria de alinhamento por imagem.
- **Oclusão.** Nas vistas amplas, uma pessoa na frente muda a região da cadeira de trás, ocupada ou não.
- **Manutenção permanente.** Toda vez que o auditório muda o layout ou a referência é recapturada, tudo tem de ser reajustado. O custo de manter superava o de fazer.

Um detector e um modelo multimodal já vêm treinados com a noção de "pessoa sentada", então os casos acima viram prompt ou pós-processamento, não calibração.

## Questões em aberto

- Quem guarda as capturas de reunião, onde e por quanto tempo (veja Dados e privacidade no README).
- Quando as capturas acontecem durante uma reunião, e com que frequência.
- Qual GPU a equipe tem (modelo e memória), que define o tamanho máximo do modelo multimodal.
- Qual modelo multimodal cabe nela com precisão aceitável na sessão encenada.
- Se o mapa de cadeiras continua no caminho principal, ou se a contagem passa a ser por detecção (uma linha por pessoa, deduplicação entre vistas, sem mapa), como propõe o [PR #35](https://github.com/jcconnects/count-people/pull/35). Muda o formato de resultado e o papel B.
