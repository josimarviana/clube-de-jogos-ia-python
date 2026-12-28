"""Aula 8: quem começa ganha mais, ou foi acaso? O valor-p por sorteio, na conta e pela curva.

    python3 -m laboratorio.hipotese
"""

import random
from itertools import combinations
from math import sqrt

from laboratorio.graficos import ao_acaso, le_limpa
from laboratorio.poquer import normal_ate
from laboratorio.torneio import do_sabado, rodadas, vencedor

LIMITE = 0.05          # escolhido antes de olhar os dados


def _confere(vitorias: int, partidas: int) -> None:
    if partidas < 1 or not 0 <= vitorias <= partidas:
        raise ValueError("as vitórias vão de zero até a quantidade de partidas")


def por_sorteio(vitorias: int, partidas: int, vezes: int, rng: random.Random) -> float:
    """O valor-p sem fórmula: que parte dos sorteios fica tão longe da metade quanto isto, ou mais?"""
    _confere(vitorias, partidas)
    longe, iguais = abs(vitorias - partidas / 2), 0
    for _ in range(vezes):
        caras = sum(rng.random() < 0.5 for _ in range(partidas))
        iguais += abs(caras - partidas / 2) >= longe
    return iguais / vezes


def valor_p(vitorias: int, partidas: int) -> float:
    """O valor-p exato, dos dois lados, quando cada partida é uma moeda."""
    _confere(vitorias, partidas)
    menor = min(vitorias, partidas - vitorias)
    caminhos, ponta = 1, 0
    for k in range(menor + 1):
        ponta += caminhos
        caminhos = caminhos * (partidas - k) // (k + 1)
    return min(2 * ponta / 2 ** partidas, 1.0)      # no meio, as duas pontas se cruzam


def pela_curva(vitorias: int, partidas: int) -> float:
    """O valor-p pela curva normal. Meia vitória de desconto, como na aula 6."""
    _confere(vitorias, partidas)
    longe = max(abs(vitorias - partidas / 2) - 0.5, 0)
    return 2 * normal_ate(-longe, 0, sqrt(partidas) / 2)


def quantas_para_duvidar(partidas: int, limite: float = LIMITE) -> int:
    """A menor quantidade de vitórias, acima da metade, com valor-p até o limite."""
    for vitorias in range((partidas + 1) // 2, partidas + 1):
        if pela_curva(vitorias, partidas) <= limite:
            return vitorias
    raise ValueError("com tão poucas partidas, nenhum resultado basta")


def poder(chance: float, partidas: int, limite: float = LIMITE) -> float:
    """Se a chance verdadeira for esta, com que frequência o teste percebe?"""
    if not 0 < chance < 1:
        raise ValueError("a chance fica entre 0 e 1")
    alto = quantas_para_duvidar(partidas, limite)
    esperado, desvio = partidas * chance, sqrt(partidas * chance * (1 - chance))
    acima = 1 - normal_ate(alto - 0.5, esperado, desvio)
    return acima + normal_ate(partidas - alto + 0.5, esperado, desvio)


def por_mesa(folha=None) -> list:
    """Quantas partidas as brancas venceram em cada mesa do sábado."""
    folha = folha or [[vencedor(n) == "brancas" for n in rodada] for rodada in rodadas()]
    return [sum(mesa) for mesa in zip(*folha)]


def melhor_trio(mesas) -> tuple:
    """As três mesas em que as brancas mais venceram: o que o Bruno fez."""
    trio = max(combinations(range(len(mesas)), 3), key=lambda t: sum(mesas[m] for m in t))
    return tuple(m + 1 for m in trio), sum(mesas[m] for m in trio)


def sorte_do_trio(vitorias: int, vezes: int, rng: random.Random) -> float:
    """Só com moedas, em quantos sábados o melhor trio chega a tantas vitórias?"""
    acertos = 0
    for _ in range(vezes):
        folha = [[rng.random() < 0.5 for _ in range(8)] for _ in range(5)]
        acertos += melhor_trio(por_mesa(folha))[1] >= vitorias
    return acertos / vezes


def main() -> None:
    tabela = le_limpa()
    clube = (tabela[tabela["arquivo"] == "mural"]["vencedor"].tolist()
             + [vencedor(n) for n in do_sabado()])
    acaso = ao_acaso(tabela, "damas").query("semente <= 12026")["vencedor"].tolist()
    print("                brancas  pretas  valor-p")
    for nome, v in (("clube", clube), ("dez mil ao acaso", acaso)):
        b, p = v.count("brancas"), v.count("pretas")
        print(f"{nome:<16}{b:>7}{p:>8}{valor_p(b, b + p):>9.3f}")
    print(f"\nsorteando, no clube: {por_sorteio(32, 60, 10_000, random.Random(2026)):.3f}")
    print(f"para duvidar da moeda em 60 partidas: {quantas_para_duvidar(60)} vitórias")
    print("\nse as brancas valerem 53%, o teste percebe:")
    for n in (60, 500, 2_200):
        print(f"  com {n:>5} partidas, {poder(0.53, n):.0%} das vezes")
    trio, v = melhor_trio(por_mesa())
    print(f"\nmesas {trio}: {v} em 15, valor-p {valor_p(v, 15):.3f}")
    print(f"  escolhendo o melhor trio, o acaso faz isso em {sorte_do_trio(v, 10_000, random.Random(2026)):.0%} dos sábados")


if __name__ == "__main__":
    main()
