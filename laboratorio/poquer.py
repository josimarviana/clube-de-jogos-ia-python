"""Aula 6: sai trinca demais? A chance de cada mão de pôquer e quanto a sorte pode variar.

    python3 -m laboratorio.poquer
"""

import random
from collections import Counter
from math import comb, erf, sqrt

VALORES = "23456789TJQKA"                    # T é o 10
NAIPES = "♣♥♠♦"
TODAS = comb(52, 5)                          # 2.598.960 mãos de cinco cartas

# quantas mãos diferentes existem de cada tipo, da mais comum para a mais rara
QUANTAS = {
    "nada": (comb(13, 5) - 10) * (4 ** 5 - 4),
    "par": 13 * comb(4, 2) * comb(12, 3) * 4 ** 3,
    "dois pares": comb(13, 2) * comb(4, 2) ** 2 * 11 * 4,
    "trinca": 13 * comb(4, 3) * comb(12, 2) * 4 ** 2,
    "sequência": 10 * (4 ** 5 - 4),
    "flush": (comb(13, 5) - 10) * 4,
    "full house": 13 * comb(4, 3) * 12 * comb(4, 2),
    "quadra": 13 * 48,
    "straight flush": 10 * 4,
}

FORMAS = {
    (5,): "cinco iguais",                    # num baralho certo, não existe
    (4, 1): "quadra",
    (3, 2): "full house",
    (3, 1, 1): "trinca",
    (2, 2, 1): "dois pares",
    (2, 1, 1, 1): "par",
}


def baralho() -> list:
    """As 52 cartas, cada uma como "8♠": o valor e o naipe."""
    return [valor + naipe for valor in VALORES for naipe in NAIPES]


def do_salao() -> list:
    """O baralho que estava no canto do salão no dia do torneio. Também tem 52 cartas."""
    return [c for c in baralho() if c[0] != "2"] + [c for c in baralho() if c[0] == "8"]


def e_sequencia(mao) -> bool:
    casas = sorted(VALORES.index(carta[0]) for carta in mao)
    return casas == [0, 1, 2, 3, 12] or all(b - a == 1 for a, b in zip(casas, casas[1:]))


def nome_da_mao(mao) -> str:
    """O nome da mão de cinco cartas, como na aula 29 do livro 3."""
    if len(mao) != 5:
        raise ValueError("uma mão tem cinco cartas")
    forma = tuple(sorted(Counter(carta[0] for carta in mao).values(), reverse=True))
    if forma in FORMAS:
        return FORMAS[forma]
    flush, sequencia = len({carta[1] for carta in mao}) == 1, e_sequencia(mao)
    if flush and sequencia:
        return "straight flush"
    return "flush" if flush else "sequência" if sequencia else "nada"


def trinca_de(mao):
    """O valor da trinca, ou None. Em full house e em quadra, não há trinca."""
    if nome_da_mao(mao) != "trinca":
        return None
    return Counter(carta[0] for carta in mao).most_common(1)[0][0]


def simula(quantas: int, rng: random.Random, cartas=None) -> Counter:
    """Quantas vezes sai cada tipo de mão. O baralho é embaralhado antes de cada uma."""
    cartas = cartas or baralho()
    return Counter(nome_da_mao(rng.sample(cartas, 5)) for _ in range(quantas))


def chance_exata(vezes: int, tentativas: int, p: float) -> float:
    """A chance de acontecer exatamente tantas vezes (distribuição binomial)."""
    if not 0 <= p <= 1:
        raise ValueError("a chance fica entre 0 e 1")
    return comb(tentativas, vezes) * p ** vezes * (1 - p) ** (tentativas - vezes)


def chance_de_pelo_menos(vezes: int, tentativas: int, p: float) -> float:
    return 1 - sum(chance_exata(k, tentativas, p) for k in range(vezes))


def normal_ate(x: float, media: float, desvio: float) -> float:
    """A parte da curva normal que fica até x."""
    if desvio <= 0:
        raise ValueError("a curva precisa de um desvio maior que zero")
    return (1 + erf((x - media) / (desvio * sqrt(2)))) / 2


def confere(cartas) -> tuple:
    """As cartas que faltam e as que sobram para o baralho ficar certo."""
    certo, este = Counter(baralho()), Counter(cartas)
    return sorted((certo - este).elements()), sorted((este - certo).elements())


def main() -> None:
    mil = 100_000
    saiu = simula(mil, random.Random(2026))
    print(f"{'mão':<16}{'teoria':>10}{'em 100 mil':>12}{'esperado':>10}")
    for nome, n in QUANTAS.items():
        print(f"{nome:<16}{n / TODAS:>10.3%}{saiu[nome]:>12}{mil * n / TODAS:>10.0f}")
    p = QUANTAS["trinca"] / TODAS
    print(f"\numa trinca a cada {1 / p:.0f} mãos; em 40 mãos:")
    for k in range(4):
        print(f"  {k} trincas: {chance_exata(k, 40, p):.1%}")
    print(f"  4 ou mais: {chance_de_pelo_menos(4, 40, p):.1%}")


if __name__ == "__main__":
    main()
