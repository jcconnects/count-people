# Equipe

Quatro papéis, um por pessoa. O esboço do pipeline já tem quatro caixas de trabalho: pegar imagens, delimitar as cadeiras e as duas trilhas de ocupação. Cada pessoa fica com uma. Como a captura já está pronta, quem cuida dela também cuida da avaliação.

Os papéis se encontram apenas pelos arquivos descritos em [formats.md](formats.md). Cada pessoa trabalha a partir desses formatos, com dados provisórios enquanto os reais não existem, sem esperar o código dos outros.

```mermaid
flowchart LR
  subgraph OC ["Ocupação"]
    C["C · Trilha clássica"]
    D["D · Trilha de IA"]
  end
  A1["A · Captura"] -->|"references/"| B["B · Mapa de cadeiras"]
  A1 -->|"snapshots/ e references/"| OC
  B -->|"chairmap/"| OC
  OC -->|"results/"| A2["A · Avaliação"]
  B -->|"chairmap/"| A2
```

Cada seta é um arquivo que um papel escreve e outro lê. A aparece duas vezes: fornece as imagens no começo e avalia os resultados no fim. C e D leem as mesmas entradas e escrevem o mesmo formato de resultado, então as duas trilhas podem ser comparadas ou combinadas.

## Papéis

| Papel | Responsável | Pastas |
|---|---|---|
| A · Captura e avaliação | @jcconnects | `capture_presets.py`, `references/`, `evaluation/` |
| B · Mapa de cadeiras | a definir | `chairmap/` |
| C · Trilha clássica | a definir | `occupancy/classic/` |
| D · Trilha de IA | a definir | `occupancy/ai/` |

### A · Captura e avaliação

*pegar imagens*, mais a avaliação. Fornece as imagens, registra o que de fato aconteceu na sala, avalia as duas trilhas e produz a contagem final.

- É a única pessoa que move a câmera e o contato da equipe com o pessoal do auditório.
- Captura as referências vazias com a iluminação de reunião. Confere que ninguém aparece, a mesa do fundo inclusive, antes de commitar.
- Planeja as capturas de reunião (quando e com que frequência ainda está em aberto) e guarda as imagens no armazenamento privado da equipe.
- Organiza uma sessão encenada: os quatro sentam em assentos escolhidos, deixam uma bolsa e um casaco em outros, e uma pessoa fica em pé num corredor. Isso dá imagens rotuladas, com consentimento, antes de qualquer reunião real.
- Rotula o gabarito assento por assento e escreve o avaliador: precisão e revocação por assento, erro de contagem por vista e no total, erros agrupados por causa.
- Separa algumas execuções rotuladas como conjunto de teste, que C e D nunca usam para ajustar nada.

A captura já está escrita, o que abre espaço para a avaliação, e quem avalia as duas trilhas não constrói nenhuma delas.

### B · Mapa de cadeiras

*processar imagens e delimitar cada cadeira*. Diz onde está cada cadeira em cada vista e qual vista conta cada assento.

- Lista todos os assentos da sala com um ID físico ([formato](formats.md#mapa-de-cadeiras)), incluindo as longarinas junto à parede da direita.
- Mapeia por completo uma vista close-up nos primeiros dias, escolhendo uma sem ninguém nas execuções de 1º de outubro, para C e D começarem.
- Desenha um polígono por cadeira por vista nas referências, à mão (CVAT, Label Studio, LabelMe) ou detectando o estofado azul e corrigindo o resultado.
- Dá a cada assento exatamente uma vista responsável. Por padrão, o close-up em que ele aparece maior e menos escondido.
- Confere a cobertura e aponta os assentos que nenhuma vista cobre bem, como os do extremo direito, que a câmera não vê de frente. A pode salvar um novo preset `COUNT_` para eles.
- Compara o mesmo preset entre execuções para medir a deriva. Se as cadeiras se moverem mais que alguns pixels, adiciona um alinhamento que leva os polígonos para cada imagem.
- Escreve um validador do mapa, um carregador que recorta qualquer cadeira de qualquer imagem e um overlay que desenha polígonos e IDs sobre uma imagem. C e D usam o carregador em vez de escrever o próprio.

### C · Trilha clássica

*usando métodos tradicionais*. Decide se cada cadeira está ocupada comparando-a com a mesma cadeira no auditório vazio.

- Compara o recorte de cada cadeira na imagem de reunião com o recorte dela na referência.
- Testa diferença de pixels, SSIM, distância entre histogramas de cor e a fração do azul do assento que continua visível: uma cadeira vazia mostra o estofado, e uma pessoa sentada cobre a maior parte dele.
- Normaliza a iluminação, já que capturas à noite saem mais escuras e azuladas: casamento de histogramas, ou uma referência por condição de luz.
- Ajusta os limiares nos rótulos de A, começando pela sessão encenada.
- Separa bolsas e casacos de pessoas. A região mudou, mas ninguém está sentado ali.

### D · Trilha de IA

*usando IA*. Encontra pessoas sentadas com um modelo pré-treinado e associa cada uma a uma cadeira.

- Começa no primeiro dia, sem mapa: roda um detector de pessoas pré-treinado (família YOLO) nas imagens existentes e conta pessoas por vista.
- Associa cada pessoa à cadeira cujo polígono contém o quadril dela ou a base da caixa, no máximo uma pessoa por cadeira.
- Descarta quem está em pé, nos corredores ou na mesa do fundo, usando pontos-chave de pose ou o formato da caixa.
- Trata pessoas pequenas ou parcialmente escondidas nas vistas amplas (`COUNT_A`, `COUNT_I` a `COUNT_L`), por exemplo com inferência em blocos.
- Também testa um classificador pequeno sobre recortes de cadeira (ocupada ou vazia), treinado com os rótulos de A.

A carga muda com o tempo. O trabalho de B pesa mais no começo, o de C e D quando as reuniões forem capturadas, e o de A segue o calendário da sala. Quando o mapa ficar pronto, B ajuda A a rotular.

## Começar antes das entradas existirem

Toda entrada que um papel precisa de outro tem um provisório, então ninguém espera outro papel terminar.

| Entrada | Quem faz | Quem precisa | Provisório até existir |
|---|---|---|---|
| Referências vazias | A | B, C | As três execuções completas de 1º de outubro. Estão quase vazias, e um preset volta sempre ao mesmo enquadramento, então os polígonos desenhados nelas devem continuar valendo. A medição de deriva de B confirma. |
| Mapa de cadeiras | B | C, D, A | Uma vista close-up mapeada nos primeiros dias. |
| Imagens de reunião | A | C, D | A sessão encenada, mais as poucas pessoas que já aparecem nas imagens de 1º de outubro. D também pode começar contando pessoas sem mapa nenhum. |
| Rótulos por assento | A | C, D, A | A sessão encenada, em que se sabe quem sentou onde. |
| Resultados | C, D | A | Um arquivo fictício que marca todas as cadeiras como vazias, suficiente para construir o avaliador. |

## Fases

Cada fase é um milestone no GitHub.

1. **Kickoff.** Uma reunião com os quatro para confirmar os formatos de [formats.md](formats.md), o esquema de IDs de assento e as pastas.
2. **Construir sobre provisórios.** Em paralelo. B mapeia uma vista close-up. A captura as referências, faz a sessão encenada e escreve o avaliador contra o arquivo fictício. C e D fazem uma primeira versão na vista mapeada.
3. **Dados reais.** B mapeia as vistas restantes. A captura reuniões e as rotula, com ajuda de B quando o mapa estiver pronto. C e D ajustam nas execuções de desenvolvimento.
4. **Comparar e entregar.** A roda as duas trilhas nas execuções reservadas e as avalia. A equipe fica com uma trilha ou combina as duas, e `count.py` dá o número de cada reunião.

## Como usamos o GitHub

- **Issues.** Uma por tarefa. Cada papel tem uma issue principal com as tarefas dele como sub-issues, e a issue do kickoff reúne as quatro issues de formato.
- **Labels.** Uma por papel (`A: captura e avaliação`, `B: mapa de cadeiras`, `C: trilha clássica`, `D: trilha de IA`), `formato` para o que toca um formato, e `desbloqueia` para o que outros papéis esperam, que deve vir primeiro.
- **Milestones.** Um por fase, na ordem acima.
- **Dependências.** Quando uma tarefa espera outra, a issue marca a outra como "blocked by". Antes de esperar, veja se a tabela acima já tem um provisório.
- **Pull requests.** Um PR por tarefa, com `Closes #N` na descrição para fechar a issue no merge. Um PR que muda um formato precisa da aprovação dos papéis que leem aquele arquivo.
- **Quadro.** O [projeto count-people](https://github.com/users/jcconnects/projects/1) mostra todas as issues em Todo, In Progress e Done. Mova o cartão para In Progress ao começar; ele vai para Done sozinho quando o PR que fecha a issue entra. Ao criar uma issue nova, escolha o projeto `count-people` no campo Projects.

## Regras

- Só A move a câmera. Quem precisar de uma captura pede para A. As regras de "Antes de mover a câmera", no [README](../README.md), valem para todos.
- Imagens de reunião e da sessão encenada mostram pessoas identificáveis, o que as torna dados pessoais pela LGPD. Ficam no armazenamento privado. C e D recebem um subconjunto de desenvolvimento, e A guarda as execuções reservadas para teste.
- Cada papel trabalha nas próprias pastas, então os PRs raramente se chocam:

  ```
  capture_presets.py   A  só biblioteca padrão
  references/          A
  evaluation/          A  gabarito, avaliador, count.py
  chairmap/            B  mapa, lista de assentos, carregador, overlay
  occupancy/classic/   C  requirements.txt próprio
  occupancy/ai/        D  requirements.txt próprio
  ```

- Cada papel mantém atualizada a sua etapa em [pipeline.md](pipeline.md).
