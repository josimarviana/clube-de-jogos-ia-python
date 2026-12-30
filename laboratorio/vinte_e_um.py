"""Uma mão de 21 entre um jogador e a banca, com as regras do livro 3. Vem pronto."""

import random


def pontos(mao: list) -> int:
    """Soma da mão. O ás (1) vale 11 quando cabe."""
    total = sum(mao)
    return total + 10 if 1 in mao and total + 10 <= 21 else total


def distribui(rng: random.Random) -> tuple:
    """Embaralha e dá duas cartas para cada um. Devolve (monte, jogador, banca); a banca mostra a primeira."""
    monte = [min(valor, 10) for valor in range(1, 14)] * 4
    rng.shuffle(monte)
    jogador, banca = [monte.pop(), monte.pop()], [monte.pop(), monte.pop()]
    return monte, jogador, banca


def mao_de_21(rng: random.Random) -> tuple:
    """Joga uma mão e devolve (vencedor, cartas pedidas). O jogador decide na moeda; a banca pede até 17."""
    monte, jogador, banca = distribui(rng)
    pedidas = 0
    while pontos(jogador) < 21 and rng.random() < 0.5:
        jogador.append(monte.pop())
        pedidas += 1
    if pontos(jogador) > 21:
        return "banca", pedidas
    while pontos(banca) < 17:
        banca.append(monte.pop())
        pedidas += 1
    if pontos(banca) > 21 or pontos(jogador) > pontos(banca):
        return "jogador", pedidas
    return ("banca" if pontos(banca) > pontos(jogador) else "empate"), pedidas
