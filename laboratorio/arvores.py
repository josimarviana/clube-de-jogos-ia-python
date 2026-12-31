"""Aula 17: perguntas em vez de pesos. A árvore de decisão, a floresta e a importância dos atributos.

    python3 -m laboratorio.arvores

Gritaram truco logo depois da primeira vaza. O que se sabe: quem levou a vaza, as duas cartas que
sobraram, as manilhas que já saíram e o placar. O rótulo é 1 se a nossa dupla ganhou a mão, 0 se não.
A previsão é a chance de ganhar, e pela conta do livro 3 aceita-se quando ela passa de um terço.
"""

import random

from laboratorio.avaliar import Media, Regressao, erro_tipico
from laboratorio.truco import BOA, MANILHA, gritos

ATRIBUTOS = ("primeira", "maior", "menor", "sairam", "tentos")
CORRER, TRUCO = 1, 3                                    # tentos que se pagam correndo e que se jogam aceitando
MINIMO = (TRUCO - CORRER) / (2 * TRUCO)                 # a chance a partir da qual aceitar perde menos: 1/3


def mistura(rotulos) -> float:
    """O quanto os rótulos estão misturados: a média dos desvios ao quadrado. Com rótulos 0 e 1 é
    p × (1 − p): zero quando são todos iguais, 0,25 quando é metade de cada."""
    rotulos = list(rotulos)
    if not rotulos:
        raise ValueError("não há mistura sem rótulos")
    media = sum(rotulos) / len(rotulos)
    return sum((r - media) ** 2 for r in rotulos) / len(rotulos)


def melhor_pergunta(exemplos, atributos, rotulo: str = "venceu", minimo: int = 1):
    """A pergunta "atributo >= corte?" que mais separa os rótulos: (quanto a mistura cai, atributo, corte).
    None se nenhuma ajuda, ou se todas deixam menos de `minimo` exemplos de um lado."""
    n, soma = len(exemplos), sum(e[rotulo] for e in exemplos)
    melhor = None
    for a in atributos:
        contas = {}                                     # valor do atributo: [quantos, soma dos rótulos]
        for e in exemplos:
            conta = contas.setdefault(e[a], [0, 0])
            conta[0] += 1
            conta[1] += e[rotulo]
        abaixo, soma_abaixo = 0, 0
        valores = sorted(contas)
        for valor, corte in zip(valores, valores[1:]):
            abaixo += contas[valor][0]
            soma_abaixo += contas[valor][1]
            acima = n - abaixo
            if abaixo < minimo or acima < minimo:
                continue
            # a queda da mistura depende só da distância entre as médias dos dois lados
            distancia = soma_abaixo / abaixo - (soma - soma_abaixo) / acima
            queda = abaixo * acima / n ** 2 * distancia ** 2
            if queda > 1e-12 and (melhor is None or queda > melhor[0] + 1e-12):
                melhor = (queda, a, corte)
    return melhor


class Arvore:
    """Uma pergunta de cada vez, até a fundura pedida ou até não haver o que separar.
    Cada nó guarda quantos exemplos chegaram ali e a média dos rótulos deles."""

    def __init__(self, atributos=ATRIBUTOS, rotulo: str = "venceu", fundura: int | None = None,
                 minimo: int = 1, sorteia: int | None = None, rng: random.Random | None = None):
        if not atributos:
            raise ValueError("a árvore precisa de ao menos um atributo")
        if (fundura is not None and fundura < 0) or minimo < 1:
            raise ValueError("a fundura não é negativa, e a folha tem ao menos um exemplo")
        if sorteia is not None and not 1 <= sorteia <= len(atributos):
            raise ValueError("não dá para sortear essa quantidade de atributos")
        self.atributos, self.rotulo = tuple(atributos), rotulo
        self.fundura, self.minimo, self.sorteia = fundura, minimo, sorteia
        self.rng, self.raiz = rng or random.Random(0), None

    def treina(self, exemplos) -> "Arvore":
        exemplos = list(exemplos)
        if not exemplos:
            raise ValueError("não dá para treinar sem exemplos")
        self.raiz = self._cresce(exemplos, 0)
        return self

    def _cresce(self, exemplos, fundo: int) -> dict:
        no = {"n": len(exemplos), "media": sum(e[self.rotulo] for e in exemplos) / len(exemplos)}
        if fundo == self.fundura:
            return no
        atributos = self.rng.sample(self.atributos, self.sorteia) if self.sorteia else self.atributos
        achou = melhor_pergunta(exemplos, atributos, self.rotulo, self.minimo)
        if achou is None:
            return no
        no["queda"], no["atributo"], no["corte"] = achou
        a, corte = no["atributo"], no["corte"]
        no["sim"] = self._cresce([e for e in exemplos if e[a] >= corte], fundo + 1)
        no["nao"] = self._cresce([e for e in exemplos if e[a] < corte], fundo + 1)
        return no

    def caminho(self, exemplo: dict) -> list:
        """Os nós por onde o exemplo passa, da raiz à folha: é a explicação da resposta."""
        if self.raiz is None:
            raise ValueError("o modelo ainda não foi treinado")
        faltam = [a for a in self.atributos if a not in exemplo]
        if faltam:
            raise ValueError(f"o exemplo não tem {', '.join(faltam)}")
        nos = [self.raiz]
        while "atributo" in nos[-1]:
            no = nos[-1]
            nos.append(no["sim"] if exemplo[no["atributo"]] >= no["corte"] else no["nao"])
        return nos

    def preve(self, exemplo: dict) -> float:
        return self.caminho(exemplo)[-1]["media"]

    def nos(self) -> list:
        """Todos os nós, cada um com a fundura dele: [(0, raiz), ...], o lado do sim antes."""
        if self.raiz is None:
            raise ValueError("o modelo ainda não foi treinado")
        lista, pilha = [], [(0, self.raiz)]
        while pilha:
            fundo, no = pilha.pop()
            lista.append((fundo, no))
            if "atributo" in no:
                pilha += [(fundo + 1, no["nao"]), (fundo + 1, no["sim"])]
        return lista

    def folhas(self) -> int:
        return sum("atributo" not in no for _, no in self.nos())

    def desenha(self) -> str:
        linhas = []

        def mostra(no, recuo, resposta):
            pergunta = f"{no['atributo']} >= {no['corte']}?" if "atributo" in no else f"{no['media']:.2f}"
            linhas.append(f"{recuo}{resposta}{pergunta}  ({no['n']})")
            if "atributo" in no:
                mostra(no["sim"], recuo + "    ", "sim: ")
                mostra(no["nao"], recuo + "    ", "não: ")
        self.nos()                                      # reclama se ainda não treinou
        mostra(self.raiz, "", "")
        return "\n".join(linhas)


class Floresta:
    """Muitas árvores, cada uma treinada num sorteio dos exemplos (com repetição, como na aula 7) e
    escolhendo cada pergunta entre poucos atributos sorteados. A resposta é a média das árvores."""

    def __init__(self, atributos=ATRIBUTOS, rotulo: str = "venceu", quantas: int = 60, sorteia: int = 2,
                 fundura: int | None = None, minimo: int = 1, semente: int = 2026):
        if quantas < 1:
            raise ValueError("a floresta precisa de ao menos uma árvore")
        self.atributos, self.rotulo = tuple(atributos), rotulo
        rng = random.Random(semente)
        self.rng = rng
        self.arvores = [Arvore(atributos, rotulo, fundura, minimo, sorteia, rng) for _ in range(quantas)]

    def treina(self, exemplos) -> "Floresta":
        exemplos = list(exemplos)
        if not exemplos:
            raise ValueError("não dá para treinar sem exemplos")
        for arvore in self.arvores:
            arvore.treina(self.rng.choices(exemplos, k=len(exemplos)))
        return self

    def preve(self, exemplo: dict) -> float:
        return sum(arvore.preve(exemplo) for arvore in self.arvores) / len(self.arvores)


def da_mesa(grito: dict) -> bool:
    """A árvore que os três escreveram na aula 28 do livro 3, com as cartas que sobraram na mão:
    tenho o zap? tenho outra manilha? tenho duas entre A, 2 e 3? Se não, corro."""
    return grito["maior"] >= MANILHA or grito["menor"] >= BOA


def aceita(modelo):
    """A decisão de um modelo: aceitar quando a chance de ganhar passa de um terço."""
    return lambda grito: modelo.preve(grito) > MINIMO


def saldo(decide, exemplos) -> float:
    """Tentos a cada cem gritos: correr paga 1, aceitar joga 3."""
    exemplos = list(exemplos)
    if not exemplos:
        raise ValueError("não dá para medir sem exemplos")
    vale = {"ganhou": TRUCO, "perdeu": -TRUCO, "ninguém": 0}
    return 100 * sum(vale[e["fim"]] if decide(e) else -CORRER for e in exemplos) / len(exemplos)


def escolhe_fundura(treino, valida, funduras=range(1, 11), atributos=ATRIBUTOS) -> tuple:
    """Uma árvore de cada fundura; fica a de menor erro típico na validação (a mais rasa, no empate)."""
    erros = [(round(erro_tipico(Arvore(atributos, fundura=f).treina(treino), valida), 6), f) for f in funduras]
    return min(erros)[1], erros


def importancia(modelo, exemplos, semente: int = 2026) -> dict:
    """Quanto o erro típico sobe quando a coluna de um atributo é embaralhada entre os exemplos.
    Perto de zero: o modelo não precisava dele."""
    exemplos = list(exemplos)
    antes, rng, subiu = erro_tipico(modelo, exemplos), random.Random(semente), {}
    for a in modelo.atributos:
        coluna = [e[a] for e in exemplos]
        rng.shuffle(coluna)
        subiu[a] = erro_tipico(modelo, [{**e, a: v} for e, v in zip(exemplos, coluna)]) - antes
    return subiu


def quedas(arvores) -> dict:
    """A parte de cada atributo na queda da mistura, contada só no treino. Soma 1."""
    total = {}
    for arvore in arvores:
        for _, no in arvore.nos():
            if "atributo" in no:
                peso = no["queda"] * no["n"] / arvore.raiz["n"]
                total[no["atributo"]] = total.get(no["atributo"], 0) + peso
    tudo = sum(total.values())
    return {a: total.get(a, 0) / tudo for a in arvores[0].atributos} if tudo else {}


def partes(treino: int = 3_000, valida: int = 2_000, teste: int = 20_000, semente: int = 2026) -> tuple:
    """Gritos novos em cada parte: cada mão tem a sua semente, e nenhuma se repete."""
    todos = gritos(treino + valida + teste, semente)
    return todos[:treino], todos[treino:treino + valida], todos[treino + valida:]


def main() -> None:
    treino, valida, teste = partes()
    print(f"{len(treino)} gritos no treino, {len(valida)} na validação, {len(teste)} no teste")
    print("\ntentos a cada cem gritos, no teste")
    for nome, decide in (("corre sempre", lambda e: False), ("aceita sempre", lambda e: True),
                         ("a máquina da Mesa", da_mesa)):
        print(f"  {nome:<34}{saldo(decide, teste):>7.1f}")
    print("\nduas perguntas:\n" + Arvore(fundura=2).treina(treino).desenha())
    print(f"\n  {'fundura':<14}{'folhas':>7}{'treino':>8}{'validação':>11}")
    melhor, _ = escolhe_fundura(treino, valida)
    for f in (1, 2, 3, 4, 5, 6, 8, 10, None):
        arvore = Arvore(fundura=f).treina(treino)
        print(f"  {'sem limite' if f is None else f:<14}{arvore.folhas():>7}{erro_tipico(arvore, treino):>8.3f}"
              f"{erro_tipico(arvore, valida):>11.3f}")
    print(f"  escolhida na validação: {melhor}")
    floresta = Floresta().treina(treino)
    podada = Floresta(minimo=10).treina(treino)
    print(f"\n  {'modelo':<34}{'erro no teste':>14}{'tentos':>8}")
    for nome, modelo in (("sempre a média", Media("venceu").treina(treino)),
                         ("uma árvore sem limite", arvore),
                         ("uma pergunta: levou a primeira?", Arvore(fundura=1).treina(treino)),
                         (f"uma árvore de fundura {melhor}", Arvore(fundura=melhor).treina(treino)),
                         ("60 árvores sem limite", floresta),
                         ("60 árvores, 10 ou mais na folha", podada),
                         ("a soma com pesos da aula 16", Regressao(ATRIBUTOS, "venceu").treina(treino))):
        print(f"  {nome:<34}{erro_tipico(modelo, teste):>14.3f}{saldo(aceita(modelo), teste):>8.1f}")
    print(f"\n  {'atributo':<12}{'queda no treino':>16}{'embaralhado':>13}")
    queda, subiu = quedas(floresta.arvores), importancia(floresta, valida)
    for a in ATRIBUTOS:
        print(f"  {a:<12}{100 * queda[a]:>15.0f}%{subiu[a]:>+13.3f}")


if __name__ == "__main__":
    main()
