"""Aula 7: as quarenta partidas do torneio de sábado, da folha da Ana.

Cada linha é uma rodada, e cada coluna, uma mesa. O número é a quantidade de lances.
"""

FOLHA = """
58 71 63 49 66 55 62 60
74 57 61 68 53 65 59 70
64 56 67 51 63 60 72 79
62 69 47 58 70 65 54 61
73 59 64 52 67 63 72 58
"""


def rodadas() -> list:
    """As cinco rodadas, com oito partidas em cada uma."""
    return [[int(n) for n in linha.split()] for linha in FOLHA.strip().splitlines()]


def do_sabado() -> list:
    """Os lances das quarenta partidas, em uma lista só."""
    return [lances for rodada in rodadas() for lances in rodada]


def vencedor(lances: int) -> str:
    """Quem joga por último vence (aula 3), e as brancas fazem os lances ímpares."""
    return "brancas" if lances % 2 else "pretas"
