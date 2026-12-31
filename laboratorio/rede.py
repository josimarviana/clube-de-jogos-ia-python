"""Aula 20: a primeira rede neural. O neurônio, a camada, a ida, a volta e o gradiente descendente.

    python3 -m laboratorio.rede

Um neurônio é a regressão logística da aula 15. A rede põe vários lado a lado, todos olhando os
mesmos atributos, e mais um no fim, que olha só o que eles responderam.
"""

import random
from collections import Counter
from math import log, tanh

from laboratorio.aprender import acerto
from laboratorio.classificar import Logistica, Modelo, liga, partes, sigmoide
from laboratorio.vinte_e_um import distribui, pontos

# cada ativação: a função e a inclinação dela, calculada a partir da própria resposta
ATIVACOES = {"sigmoide": (sigmoide, lambda y: y * (1 - y)),
             "tanh": (tanh, lambda y: 1 - y * y),
             "relu": (lambda z: max(0.0, z), lambda y: 1.0 if y > 0 else 0.0),
             "nenhuma": (lambda z: z, lambda y: 1.0)}


def neuronio(pesos, altura, entradas, ativacao=sigmoide) -> float:
    """Uma soma com pesos, mais a altura, passada pela ativação."""
    return ativacao(altura + sum(p * x for p, x in zip(pesos, entradas, strict=True)))


class Rede(Modelo):
    """Uma camada escondida e um neurônio no fim, que dá a chance do `sim`."""

    def __init__(self, atributos, escondidos: int = 2, sim=1, rotulo: str = "venceu", padronizar: bool = True,
                 passos: int = 1_000, taxa: float = 1.0, ativacao: str = "sigmoide", semente: int = 2026):
        super().__init__(atributos, rotulo, padronizar)
        if escondidos < 1:
            raise ValueError("a camada escondida precisa de ao menos um neurônio")
        if ativacao not in ATIVACOES:
            raise ValueError(f"ativação desconhecida: {ativacao}")
        self.escondidos, self.sim, self.passos, self.taxa = escondidos, sim, passos, taxa
        self.f, self.inclinacao = ATIVACOES[ativacao]
        self.semente, self.nao, self.custos = semente, None, []
        self.camada, self.saida = [], None              # cada neurônio é um par (pesos, altura)

    def sorteia(self) -> "Rede":
        """Os pesos do começo, pequenos e diferentes: neurônios iguais aprenderiam sempre a mesma coisa."""
        rng = random.Random(self.semente)
        novo = lambda quantos: ([rng.uniform(-1, 1) for _ in range(quantos)], rng.uniform(-1, 1))
        self.camada = [novo(len(self.atributos)) for _ in range(self.escondidos)]
        self.saida = novo(self.escondidos)
        return self

    def ida(self, x) -> tuple:
        """O que cada neurônio escondido respondeu e a chance que saiu no fim."""
        meio = [neuronio(pesos, altura, x, self.f) for pesos, altura in self.camada]
        return meio, neuronio(*self.saida, meio)

    def volta(self, x, meio, erro) -> tuple:
        """Quanto o custo deste exemplo sobe com cada peso. O erro do fim volta pelos mesmos pesos."""
        na_saida = [erro * y for y in meio]
        culpas = [erro * p * self.inclinacao(y) for p, y in zip(self.saida[0], meio)]
        return [([c * v for v in x], c) for c in culpas], (na_saida, erro)

    def gradiente(self, dados) -> tuple:
        """A média das voltas de todos os exemplos, e o custo médio, para acompanhar.
        Cada linha de `dados` é (entradas, alvo, quantos exemplos iguais a este)."""
        n, custo = sum(vezes for *_, vezes in dados), 0.0
        camada = [[[0.0] * len(self.atributos), 0.0] for _ in self.camada]
        saida = [[0.0] * len(self.camada), 0.0]
        for x, alvo, vezes in dados:
            meio, chance = self.ida(x)
            custo -= vezes * log(max(chance if alvo else 1 - chance, 1e-300))
            dos_meios, do_fim = self.volta(x, meio, chance - alvo)
            for total, (pesos, altura) in zip(camada + [saida], dos_meios + [do_fim]):
                for i, g in enumerate(pesos):
                    total[0][i] += vezes * g / n
                total[1] += vezes * altura / n
        return camada, saida, custo / n

    def treina(self, exemplos) -> "Rede":
        exemplos = self._comeca(exemplos)
        outros = Counter(e[self.rotulo] for e in exemplos if e[self.rotulo] != self.sim)
        if not outros or sum(outros.values()) == len(exemplos):
            raise ValueError(f"o treino precisa de exemplos com e sem {self.sim}")
        self.nao = outros.most_common(1)[0][0]
        iguais = Counter((tuple(self.ponto(e)), float(e[self.rotulo] == self.sim)) for e in exemplos)
        dados = [(x, alvo, vezes) for (x, alvo), vezes in iguais.items()]
        self.sorteia()
        self.custos = []
        desce = lambda neuronio, g: ([p - self.taxa * d for p, d in zip(neuronio[0], g[0])], neuronio[1] - self.taxa * g[1])
        for _ in range(self.passos):
            camada, saida, custo = self.gradiente(dados)
            self.custos.append(custo)
            self.camada = [desce(n, g) for n, g in zip(self.camada, camada)]
            self.saida = desce(self.saida, saida)
        return self

    def chance(self, exemplo: dict) -> float:
        return self.ida(self.ponto(exemplo))[1]

    def preve(self, exemplo: dict):
        return self.sim if self.chance(exemplo) >= 0.5 else self.nao

    def numeros(self) -> int:
        """Quantos números o treino precisa achar: os pesos e as alturas."""
        return sum(len(pesos) + 1 for pesos, _ in self.camada + [self.saida])

    def custo(self, exemplos) -> float:
        """A média do −log da chance que a rede deu ao que aconteceu, como na `Logistica`."""
        exemplos = list(exemplos)
        if not exemplos:
            raise ValueError("não dá para medir sem exemplos")
        return self.gradiente([(self.ponto(e), float(e[self.rotulo] == self.sim), 1) for e in exemplos])[2]


def por_tentativa(rede: Rede, dados, quanto: float = 1e-5) -> list:
    """O gradiente do jeito lento: mexe num número de cada vez e vê quanto o custo muda. Um par por neurônio."""
    todos, certo = rede.camada + [rede.saida], []

    def custo_com(n, i, soma):
        pesos, altura = todos[n]
        novo = (pesos, altura + soma) if i is None else (pesos[:i] + [pesos[i] + soma] + pesos[i + 1:], altura)
        *rede.camada, rede.saida = todos[:n] + [novo] + todos[n + 1:]
        return rede.gradiente(dados)[2]

    try:
        for n, (pesos, _) in enumerate(todos):
            subida = lambda i: (custo_com(n, i, quanto) - custo_com(n, i, -quanto)) / (2 * quanto)
            certo.append([[subida(i) for i in range(len(pesos))], subida(None)])
    finally:
        *rede.camada, rede.saida = todos
    return certo


# par ou ímpar: cada um põe zero ou um dedo

def par_ou_impar() -> list:
    """As quatro jogadas. `impar` é 1 quando a soma dos dedos é ímpar."""
    return [{"ana": a, "bruno": b, "impar": (a + b) % 2} for a in (0, 1) for b in (0, 1)]


def do_par_ou_impar(escondidos: int = 2, taxa: float = 5, passos: int = 1_000, semente: int = 2026,
                    ativacao: str = "sigmoide") -> Rede:
    return Rede(["ana", "bruno"], escondidos, rotulo="impar", padronizar=False, passos=passos, taxa=taxa,
                ativacao=ativacao, semente=semente)


def da_carla() -> Rede:
    """A rede que a Carla escreveu no quadro, sem treino: "alguém pôs" e "os dois puseram"."""
    rede = do_par_ou_impar()
    rede.escala, rede.nao = {}, 0
    rede.camada, rede.saida = [([20, 20], -10), ([20, 20], -30)], ([20, -20], -10)
    return rede


def aprenderam(escondidos: int, comecos: int = 100) -> int:
    """Em quantos começos, de semente 1 em diante, a rede acerta as quatro jogadas."""
    jogadas = par_ou_impar()
    return sum(acerto(do_par_ou_impar(escondidos, semente=s).treina(jogadas), jogadas) == 1
               for s in range(1, comecos + 1))


# o 21 parado na metade, da aula 15

def parada(semente: int) -> dict:
    """Uma mão de 21 parada quando o jogador para de pedir, antes da banca jogar. O estouro aparece de dois
    jeitos: 22 na `soma`, como sai na mesa, e 0 nos `pontos`, a coluna que a turma arrumou à mão."""
    rng = random.Random(semente)
    monte, jogador, banca = distribui(rng)
    while pontos(jogador) < 21 and rng.random() < 0.5:
        jogador.append(monte.pop())
    estourou = pontos(jogador) > 21
    linha = {"aberta": banca[0], "soma": min(pontos(jogador), 22), "pontos": 0 if estourou else pontos(jogador)}
    if estourou:
        return {**linha, "vencedor": "banca"}
    while pontos(banca) < 17:
        banca.append(monte.pop())
    if pontos(banca) > 21 or pontos(jogador) > pontos(banca):
        return {**linha, "vencedor": "jogador"}
    return {**linha, "vencedor": "banca" if pontos(banca) > pontos(jogador) else "empate"}


def paradas(primeira: int, ultima: int) -> list:
    return [parada(s) for s in range(primeira, ultima + 1)]


def do_21(escondidos: int = 3, semente: int = 2026, passos: int = 1_000) -> Rede:
    return Rede(["soma", "aberta"], escondidos, sim="jogador", rotulo="vencedor", passos=passos, taxa=5, semente=semente)


def main() -> None:
    jogadas = par_ou_impar()
    um_so = Logistica(["ana", "bruno"], sim=1, rotulo="impar", padronizar=False).treina(jogadas)
    aprendida = do_par_ou_impar().treina(jogadas)
    print(f"par ou ímpar, a chance de dar ímpar\n  {'dedos':<24}" + "".join(f"{e['ana']} e {e['bruno']:<4}" for e in jogadas))
    for nome, modelo in (("um neurônio só", um_so), ("a rede da Carla", da_carla()), ("a rede treinada", aprendida)):
        print(f"  {nome:<24}" + "".join(f"{modelo.chance(e):<8.2f}" for e in jogadas))
    for i in range(2):
        print(f"  {f'  neurônio {i + 1} do meio':<24}" + "".join(f"{aprendida.ida(aprendida.ponto(e))[0][i]:<8.2f}" for e in jogadas))
    print("  aprendem, em cem começos: " + ", ".join(f"{aprenderam(n)} com {n}" for n in (1, 2, 3, 4)) + " no meio")

    treino, teste = paradas(1, 1_500), paradas(1_501, 2_500)
    rede = do_21().treina(treino)
    print(f"\n21 parado na metade: {len(treino)} mãos no treino, {len(teste)} no teste\n  {'modelo':<40}{'treino':>8}{'teste':>8}")
    for nome, modelo in (("um neurônio, soma e aberta", Logistica(["soma", "aberta"], sim="jogador", passos=150).treina(treino)),
                         ("um neurônio, pontos e aberta", Logistica(["pontos", "aberta"], sim="jogador", passos=150).treina(treino)),
                         ("rede com 3 no meio, soma e aberta", rede)):
        print(f"  {nome:<40}{100 * acerto(modelo, treino):>7.1f}%{100 * acerto(modelo, teste):>7.1f}%")
    print("  custo no passo " + ", ".join(f"{p}: {rede.custos[p]:.3f}" for p in (0, 50, 150, 200, 300, 500, 999)))
    print(f"\ncontra um 6 da banca:\n  {'soma':<8}" + "".join(f"{s:>6}" for s in range(16, 23)))
    respostas = [rede.ida(rede.ponto({"soma": s, "aberta": 6})) for s in range(16, 23)]
    for i in range(3):
        print(f"  {f'meio {i + 1}':<8}" + "".join(f"{meio[i]:>6.2f}" for meio, _ in respostas))
    print(f"  {'chance':<8}" + "".join(f"{chance:>6.2f}" for _, chance in respostas))

    treino, valida, teste = partes(liga())
    tudo = treino + valida
    print(f"\nliga dos robôs no lance 20, Elo e peças ({len(teste)} no teste):")
    for nome, modelo in (("um neurônio", Logistica(["elo", "pecas"]).treina(tudo)),
                         ("rede com 3 no meio", Rede(["elo", "pecas"], 3, sim="brancas", rotulo="vencedor", passos=600,
                                                     taxa=3).treina(tudo))):
        print(f"  {nome:<40}{100 * acerto(modelo, tudo):>7.2f}%{100 * acerto(modelo, teste):>7.2f}%")


if __name__ == "__main__":
    main()
