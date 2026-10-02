# Pipeline

![Esboço do pipeline](pipeline.png)

Todas as etapas trabalham sobre as mesmas doze vistas, os presets `COUNT_A` a `COUNT_L` da câmera. Chamar um preset devolve a câmera sempre ao mesmo enquadramento, então uma cadeira aparece nos mesmos pixels em toda captura daquela vista. É isso que permite mapear as cadeiras uma vez por vista e reaproveitar o mapa em todas as reuniões.

Os arquivos que cada etapa entrega à seguinte estão em [formats.md](formats.md). Quem cuida de cada etapa: [team.md](team.md).

## 1. Pegar imagens: pronta

`capture_presets.py` chama cada preset `COUNT_` (duas vezes, por causa do foco), espera a imagem estabilizar e a salva.

- Saída: `snapshots/<timestamp>/COUNT_X.jpg` (1920×1080) e um `manifest.json` com os IDs dos presets, os horários de captura e se cada imagem estabilizou.
- As próximas etapas precisam de dois tipos de captura:
  - **Referência vazia**: o auditório sem ninguém e com a iluminação de reunião. Ainda não foi tirada; a última execução (2026-10-01) ainda mostra algumas pessoas em `COUNT_D`, `COUNT_E` e `COUNT_L`.
  - **Durante reuniões**: o material a contar.

## 2. Mapa de cadeiras (*processar imagens e delimitar cada cadeira*): não iniciada

Objetivo: para cada vista, a região de cada cadeira na referência vazia, cada uma com um ID estável.

- Com doze vistas fixas, anotar à mão uma única vez (CVAT, Label Studio, LabelMe, …) é uma opção realista. A outra é detecção automática com correção manual: as cadeiras têm estofado azul sobre um piso claro, o que favorece segmentação por cor, e detectores de objetos de uso geral têm a classe "chair".
- As vistas se sobrepõem, então a mesma cadeira aparece em mais de uma imagem. Cada cadeira física deve ser contada em exatamente uma vista; decida qual vista é responsável por ela.
- Confira a cobertura: todo assento da sala deve pertencer a alguma vista. O primeiro levantamento mostrou que a câmera não gira o bastante para ver de frente os assentos do extremo direito.
- Saída: um arquivo por vista, `chairmap/COUNT_X.json`, no [formato do mapa de cadeiras](formats.md#mapa-de-cadeiras).

## 3. Ocupação (*comparar imagem do auditório vazio com ele cheio*): não iniciada

Objetivo: decidir para cada região de cadeira se há alguém sentado nela e somar entre as vistas. O esboço prevê duas trilhas, para comparar.

**Métodos tradicionais (*usando métodos tradicionais*).** Comparar cada região de cadeira com a mesma região da referência vazia (diferença de pixels, SSIM, histogramas de cor) e aplicar um limiar. Espere precisar de normalização de iluminação, e de alinhamento se o enquadramento variar um pouco entre chamadas do preset.

**IA (*usando IA*).** Detectar pessoas (por exemplo com um modelo da família YOLO) e associá-las às regiões de cadeira por sobreposição, ou classificar cada recorte de cadeira como ocupado ou vazio.

As duas trilhas escrevem o mesmo [formato de resultado](formats.md#resultado-de-ocupação), então podem ser comparadas ou combinadas.

O que já apareceu em capturas reais e que as duas trilhas precisam tratar:

- Bolsas, casacos e notebooks deixados nos assentos: a região mudou, mas ninguém está sentado ali.
- Pessoas em pé ou andando nos corredores, e a equipe na mesa do fundo: presentes, mas não sentadas.
- A iluminação muda com a hora do dia; capturas à noite saem mais escuras e azuladas.
- Nas vistas amplas (`COUNT_A`, `COUNT_I` a `COUNT_L`), pessoas na frente podem esconder as fileiras de trás.

**Avaliação.** Contar à mão as pessoas sentadas em algumas capturas de reunião e comparar cada trilha com essas contagens, por vista e no total. O [gabarito](formats.md#gabarito) é por assento, para que erros que se cancelam no total não passem despercebidos.

## Questões em aberto

- Quem guarda as capturas de reunião, onde e por quanto tempo (veja Dados e privacidade no README).
- Quando as capturas acontecem durante uma reunião, e com que frequência.
