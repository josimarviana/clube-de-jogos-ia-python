# Clube de Jogos: IA em Python

Repositório do livro **Inteligência Artificial com Python**, da série Clube de Jogos do Córrego Rico, de Josimar Viana Silva. O livro e as aulas estão em <https://cursos.corregorico.com.br>.

Este é o **laboratório do clube**: programas que jogam milhares de partidas, guardam os resultados e respondem perguntas com eles.

## O que tem aqui

| Arquivo | O que é |
|---|---|
| `laboratorio/damas.py` | o motor das damas brasileiras, com as regras do livro 1. Vem pronto. |
| `laboratorio/vinte_e_um.py` | uma mão de 21 contra a banca, com as regras do livro 3. Vem pronto. |
| `laboratorio/partidas.py` | aula 1: joga muitas partidas e grava uma linha por partida |
| `laboratorio/turma.py` | aula 2: monta os quatro arquivos que a turma juntou, com os defeitos deles. Vem pronto. |
| `laboratorio/limpeza.py` | aula 2: junta os arquivos, arruma os nomes, tira as repetidas e resume, com o pandas |
| `laboratorio/graficos.py` | aula 3: barras, histogramas e pontos com a tabela limpa, com o matplotlib |
| `laboratorio/medidas.py` | aula 5: média, mediana, desvio padrão, valores suspeitos e a duração do torneio |
| `laboratorio/poquer.py` | aula 6: a chance de cada mão de pôquer, quanto a sorte varia e a curva normal |
| `laboratorio/torneio.py` | aula 7: as quarenta partidas do torneio de sábado. Vem pronto. |
| `laboratorio/amostra.py` | aula 7: erro padrão, intervalo de confiança, sorteio da própria amostra e quantas partidas bastam |
| `laboratorio/hipotese.py` | aula 8: o valor-p por sorteio, na conta e pela curva, e quantas partidas são precisas para perceber |
| `laboratorio/arena.py` | aula 9: a temporada de dezesseis robôs de damas, com o Elo de cada um antes da partida. Vem pronto. |
| `laboratorio/relacao.py` | aula 9: a correlação, a reta de regressão, o que sobra dela e o palpite do Elo |
| `laboratorio/relatorio.py` | aula 10: refaz tudo do zero, enche as lacunas do modelo e avisa se algum número mudou |
| `relatorio/` | aula 10: o texto do relatório, com uma lacuna em cada número (`modelo.html`), e os números aceitos pelo clube (`numeros.json`) |
| `laboratorio/busca.py` | aula 11: a árvore de jogo, com o minimax, a poda alfa-beta e um robô que olha vários lances à frente |
| `laboratorio/escondidas.py` | aula 12: a chance no pôquer sorteando as cartas que não se veem, e a decisão de pagar ou correr conforme o que a outra pessoa fez |
| `laboratorio/xadrez.py` | o motor de xadrez, com as regras do livro 2, conferido pelas contagens que os motores usam para se testar. Vem pronto. |
| `laboratorio/mcts.py` | aula 13: a busca em árvore Monte Carlo, para o xadrez e para as damas, e o duelo com quem olha tudo |
| `laboratorio/aprender.py` | aula 14: um modelo de tabela que aprende com exemplos, o acerto no treino e no teste, e a linha de base |
| `laboratorio/classificar.py` | aula 15: prever o vencedor no lance 20 da liga dos robôs, com os vizinhos próximos, a regressão logística e a matriz de confusão |
| `laboratorio/avaliar.py` | aula 16: os atributos de uma posição, a regressão que acha quanto vale cada um e a nota aprendida dentro da busca |
| `laboratorio/truco.py` | o truco mineiro do livro 3, só as cartas, as vazas e o registro dos gritos. Vem pronto. |
| `laboratorio/arvores.py` | aula 17: a árvore de decisão que escolhe as próprias perguntas, a fundura certa, a floresta e a importância dos atributos |
| `laboratorio/mesa.py` | os sessenta robôs de truco da turma: as fichas do envelope e as mãos que cada um jogou. Vem pronto. |
| `laboratorio/estilos.py` | aula 18: o k-médias, quantos grupos usar, a silhueta, a tabela embaralhada e quanto confiar num grupo |
| `laboratorio/clube.py` | as partidas do clube contra o robô de damas, com a hora de cada uma. Os sócios são inventados. Vem pronto. |
| `laboratorio/metricas.py` | aula 19: a precisão, a revocação e o F1, a validação cruzada por partida e por sócio, e o erro de cada grupo |
| `laboratorio/rede.py` | aula 20: a primeira rede neural, com a ida, a volta e o gradiente descendente, no par ou ímpar e no 21 da aula 15 |
| `laboratorio/tabuleiro.py` | aula 21: o tabuleiro em 128 entradas, a rede que avalia damas em Python puro e quanto vale cada peça em cada casa |
| `laboratorio/rede-damas.json` | aula 21: os pesos já treinados, para jogar sem instalar nada |
| `laboratorio/treino.py` | aula 21: o treino da rede, com o PyTorch. É o único arquivo que precisa dele |
| `laboratorio/reforco.py` | aula 22: um robô que aprende a jogar 21 com a recompensa do fim da mão, e a conta exata da estratégia básica |
| `laboratorio/regras.json` | aula 23: o livro de regras do clube, com os textos dos manuais "Como jogar" do site. Vem pronto. |
| `laboratorio/perguntas.json` | aula 23: vinte e quatro dúvidas, cada uma com as palavras do livro e com as de casa. Vem pronto. |
| `laboratorio/textos.py` | aula 23: os pedaços de um texto, os vetores, o cosseno e a busca da regra parecida, sem modelo pronto |
| `laboratorio/modelos.py` | aula 24: uma porta só para falar com um modelo de linguagem, no seu computador (Ollama), num serviço pago (Claude, OpenAI) ou nas respostas gravadas |
| `laboratorio/comentarista.py` | aula 24: os lances viram fatos conferidos pelo motor, e um modelo narra |
| `laboratorio/narracoes.json` | aula 24: 72 narrações, como vieram de quatro modelos, com a data, os parâmetros e o erro que a leitura achou. Vem pronto. |
| `laboratorio/pedidos.py` | aula 25: quatro versões do pedido ao comentarista, o resumo feito pelo motor, a conta do que cabe e a medida aos pares |
| `laboratorio/pedidos-gravados.json` | aula 25: 557 respostas, como vieram dos modelos. No grupo `mate`, o campo `erro` diz só se a narração contou um xeque-mate que não houve. Vem pronto. |
| `tests/` | os testes, em pytest |
| `dados/` | onde ficam os seus arquivos CSV. Não vai para o Git: a semente refaz tudo. |

## Como usar

Você precisa do Python 3.12 ou mais novo. No Windows, troque `python3` por `py`.

```bash
python3 -m laboratorio.partidas damas 10000 --semente 2026
```

Da aula 2 em diante, o laboratório usa o [pandas](https://pandas.pydata.org) e, da aula 3 em diante, o [matplotlib](https://matplotlib.org). Crie um ambiente só para ele, uma vez:

```bash
python3 -m venv .venv
source .venv/bin/activate        # no Windows: .venv\Scripts\activate
python3 -m pip install pandas matplotlib pytest
```

E rode a limpeza:

```bash
python3 -m laboratorio.turma
python3 -m laboratorio.limpeza
```

Com a tabela limpa, desenhe os gráficos. Eles ficam em `dados/graficos`:

```bash
python3 -m laboratorio.graficos
```

E veja a que horas acaba o torneio, com as medidas da aula 5:

```bash
python3 -m laboratorio.medidas
```

Para saber de quantas em quantas mãos sai uma trinca, com a aula 6:

```bash
python3 -m laboratorio.poquer
```

Para saber quanto vale a média de poucas partidas, com a aula 7:

```bash
python3 -m laboratorio.amostra
```

Para saber se a vantagem das brancas pode ser acaso, com a aula 8:

```bash
python3 -m laboratorio.hipotese
```

Para jogar a temporada dos robôs (uns dez segundos) e saber se o Elo prevê o resultado, com a aula 9:

```bash
python3 -m laboratorio.arena
python3 -m laboratorio.relacao
```

Para refazer o relatório da temporada, do primeiro sorteio à última frase (uns vinte segundos), com a aula 10:

```bash
python3 -m laboratorio.relatorio
```

A página sai em `dados/relatorio/relatorio.html`. Se um número não for mais o que está em `relatorio/numeros.json`, o programa diz qual. Mudou de propósito? Rode de novo com `--registra`.

Para ver quantas posições a poda deixa de olhar (uns quinze segundos), com a aula 11:

```bash
python3 -m laboratorio.busca
```

Para decidir sem ver as cartas da Carla (uns dez segundos), com a aula 12:

```bash
python3 -m laboratorio.escondidas
```

Para ver o robô de xadrez diante da dama de graça, olhando tudo e sorteando (uns quinze segundos), com a aula 13:

```bash
python3 -m laboratorio.mcts
```

Para ver o que cada modelo acerta no treino e no teste, nas damas e no 21 (uns dez segundos), com a aula 14 e a tabela limpa:

```bash
python3 -m laboratorio.aprender
```

Para prever, no lance 20, quem vence cada partida da liga dos robôs (uns quinze segundos), com a aula 15:

```bash
python3 -m laboratorio.classificar
```

Para achar quanto vale uma dama e pôr a nota aprendida no robô (uns trinta segundos), com a aula 16:

```bash
python3 -m laboratorio.avaliar
```

Para ver a máquina escolher as perguntas do truco (uns quinze segundos), com a aula 17:

```bash
python3 -m laboratorio.arvores
```

Para saber quantos jeitos de jogar truco aparecem entre os robôs da turma (uns cinco segundos), com a aula 18:

```bash
python3 -m laboratorio.estilos
```

Para ver por que o modelo da hora erra todas as vitórias da noite (uns dez segundos), com a aula 19:

```bash
python3 -m laboratorio.metricas
```

Para ver a rede aprender par ou ímpar e o 21 que um neurônio sozinho não aprendia (uns trinta segundos), com a aula 20:

```bash
python3 -m laboratorio.rede
```

Para ver a rede de damas dar valor às peças e jogar contra as notas das aulas 11 e 16 (perto de um minuto, sem PyTorch), com a aula 21:

```bash
python3 -m laboratorio.tabuleiro
```

Para treinar a rede de novo (de meio a dois minutos), instale antes o PyTorch, na versão só para o processador. Ele ocupa perto de 1 GB. No Linux:

```bash
python3 -m pip install torch --index-url https://download.pytorch.org/whl/cpu
```

No Windows, o mesmo comando com `py` no lugar de `python3`. No Mac, `python3 -m pip install torch`. Depois:

```bash
python3 -m laboratorio.treino
```

O treino grava os pesos por cima de `laboratorio/rede-damas.json`. Para voltar aos que vieram no repositório, `git restore laboratorio/rede-damas.json`.

Para ver um robô aprender 21 jogando um milhão de mãos (perto de meio minuto), com a aula 22:

```bash
python3 -m laboratorio.reforco
```

Para ver como uma máquina corta um texto em pedaços e acha a regra mais parecida com uma dúvida, com a aula 23:

```bash
python3 -m laboratorio.textos
python3 -m laboratorio.textos "posso bater com uma canastra suja?"
```

Para ouvir o comentarista da Arena, com a aula 24, sem rede e sem chave, pelas respostas gravadas:

```bash
python3 -m laboratorio.comentarista
```

O resto é opcional. Com um modelo no seu computador, pelo [Ollama](https://ollama.com) (baixa uns 3,4 GB, uma vez, e inventa demais para narrar sem alguém conferir):

```bash
ollama pull qwen3.5:4b
python3 -m laboratorio.comentarista damas "23-18 11-15" --modelo ollama
```

Com um serviço pago, ponha a chave no ambiente do terminal, e nunca num arquivo do repositório. No Linux e no Mac, o primeiro comando espera você colar a chave, e não a mostra:

```bash
read -rs ANTHROPIC_API_KEY && export ANTHROPIC_API_KEY
python3 -m laboratorio.comentarista damas "23-18 11-15" --modelo claude
```

Para a OpenAI, a variável é `OPENAI_API_KEY`, e o modelo, `openai`. No Windows, no PowerShell: `$env:ANTHROPIC_API_KEY = Read-Host "Chave"`. O pedido inteiro sai do seu computador e é cobrado por token.

Para ver se mudar o pedido diminuiu as invenções, com a aula 25, também pelas respostas gravadas. O segundo comando mostra o pedido de uma partida, sem mandá-lo a ninguém:

```bash
python3 -m laboratorio.pedidos
python3 -m laboratorio.pedidos damas "23-18 11-15" --versao resumo
```

## Como rodar os testes

```bash
python3 -m pip install pandas matplotlib pytest
python3 -m pytest tests
```

Os testes de `tests/test_treino.py` precisam do PyTorch. Sem ele, o pytest pula esse arquivo e roda os outros. Nenhum teste usa a rede, chave ou modelo de linguagem.

## Por onde começar

Cada aula com código neste repositório tem uma etiqueta (`aula-01`...), com os arquivos **no fim** daquela aula. A aula 4 fica inteira na página do livro, e não tem etiqueta. A etiqueta `inicio` tem só os dois jogos prontos. Para fazer a aula 1, comece dela, num ramo seu:

```bash
git switch -c minha-aula-01 inicio
```

## Licença

O código é MIT (veja `LICENSE`). Textos e imagens são CC BY 4.0.
