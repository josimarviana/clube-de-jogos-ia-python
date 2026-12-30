"""Aula 13: a busca em árvore Monte Carlo. Sortear partidas, e gastar mais sorteios onde está dando certo.

    python3 -m laboratorio.mcts

Serve para o xadrez e para as damas. O resultado de uma partida vai de 0 a 1: vitória 1, empate 0,5.
"""

import random
from copy import copy
from math import log, sqrt
from time import perf_counter

from laboratorio.xadrez import Xadrez, nome, segue

VALOR = {"P": 1, "C": 3, "B": 3, "T": 5, "D": 9, 1: 1, 2: 3}
VALOR.update({peca.lower() if isinstance(peca, str) else -peca: -valor for peca, valor in VALOR.items()})
FIM = {"brancas": 1.0, "empate": 0.5, "pretas": 0.0}
CORTE = 10              # lances sorteados antes de parar e contar as peças
CURIOSIDADE = 0.5       # o peso de explorar, na conta de escolher
LEGAL = "e2e4 e7e5 g1f3 d7d6 f1c4 c8g4 b1c3 g7g6 f3e5"      # as pretas podem tomar a dama. Devem?


def depois(jogo, lance):
    """A posição depois do lance, numa cópia."""
    copia = copy(jogo)
    copia.casas = jogo.casas[:]
    copia.joga(lance)
    return copia


def vantagem(jogo) -> float:
    """As peças viram uma nota de 0 a 1 para as brancas. Cada peão a mais vale 5 pontos em cem."""
    saldo = sum(VALOR.get(peca, 0) for peca in jogo.casas)
    return min(1.0, max(0.0, 0.5 + saldo / 20))


def sorteia(jogo, rng: random.Random, corte: int | None = CORTE) -> float:
    """Joga ao acaso a partir daqui, mudando o jogo. Devolve o resultado para as brancas."""
    lances = 0
    while (fim := jogo.resultado()) is None:
        if lances == corte:
            return vantagem(jogo)
        jogo.joga(rng.choice(jogo.lances()))
        lances += 1
    return FIM[fim]


def por_igual(jogo, partidas: int, rng: random.Random, corte: int | None = CORTE) -> dict:
    """Sorteia `partidas` depois de cada lance. Devolve {lance: média para quem joga}."""
    medias = {}
    for lance in jogo.lances():
        soma = sum(sorteia(depois(jogo, lance), rng, corte) for _ in range(partidas))
        medias[lance] = (soma if jogo.vez == 1 else partidas - soma) / partidas
    return medias


class No:
    """Uma posição da árvore: por quantas voltas passou, e a soma dos resultados de quem jogou para chegar nela."""

    def __init__(self):
        self.voltas, self.soma, self.filhos = 0, 0.0, {}

    def media(self) -> float:
        return self.soma / self.voltas


def escolha(no: No, curiosidade: float):
    """O lance com a maior média mais o bônus de quem foi pouco visitado."""
    return max(no.filhos, key=lambda lance: no.filhos[lance].media()
               + curiosidade * sqrt(log(no.voltas) / no.filhos[lance].voltas))


def cresce(jogo, voltas: int, rng: random.Random, curiosidade: float = CURIOSIDADE, corte: int | None = CORTE) -> No:
    """A árvore depois de tantas voltas. Cada volta desce, acrescenta uma posição, sorteia e anota na subida."""
    if voltas < 1 or jogo.resultado() is not None:
        raise ValueError("é preciso ao menos uma volta, numa partida que não acabou")
    raiz = No()
    for _ in range(voltas):
        no, posicao, caminho = raiz, jogo, [(raiz, -jogo.vez)]
        while posicao.resultado() is None:
            novos = [lance for lance in posicao.lances() if lance not in no.filhos]
            lance = rng.choice(novos) if novos else escolha(no, curiosidade)
            quem, posicao = posicao.vez, depois(posicao, lance)
            no = no.filhos.setdefault(lance, No())
            caminho.append((no, quem))
            if novos:
                break
        brancas = sorteia(posicao, rng, corte)          # a posição é cópia: a volta já desceu ao menos um lance
        for no, quem in caminho:
            no.voltas += 1
            no.soma += brancas if quem == 1 else 1 - brancas
    return raiz


def mais_visitado(raiz: No):
    return max(raiz.filhos, key=lambda lance: raiz.filhos[lance].voltas)


def pensa(jogo, voltas: int, rng: random.Random, curiosidade: float = CURIOSIDADE, corte: int | None = CORTE):
    """O lance do robô que sorteia: o mais visitado, e não o de maior média."""
    return mais_visitado(cresce(jogo, voltas, rng, curiosidade, corte))


def minimax(jogo, fundo: int, alfa: float = 0.0, beta: float = 1.0) -> float:
    """A busca da aula 11, com a poda, na nota de 0 a 1 de quem tem a vez."""
    fim = jogo.resultado()
    if fim or fundo == 0:
        brancas = FIM[fim] if fim else 0.01 + 0.98 * vantagem(jogo)     # só o mate vale 1
        return brancas if jogo.vez == 1 else 1 - brancas
    for lance in jogo.lances():
        alfa = max(alfa, 1 - minimax(depois(jogo, lance), fundo - 1, 1 - beta, 1 - alfa))
        if alfa >= beta:
            break
    return alfa


def olha(jogo, fundo: int, rng: random.Random):
    """O lance do robô que olha tudo, `fundo` lances à frente. No empate, sorteia."""
    lances = jogo.lances()[:]
    rng.shuffle(lances)
    melhor, alfa = lances[0], -1.0
    for lance in lances:
        # o primeiro que passa de todos os anteriores tem a nota exata
        valor = 1 - minimax(depois(jogo, lance), fundo - 1, 0.0, 1 - max(alfa, 0.0))
        if valor > alfa:
            melhor, alfa = lance, valor
    return melhor


def duelo(um, outro, jogo_novo, partidas: int, semente: int, abertura: int = 4, limite: int = 200) -> tuple:
    """Dois robôs, cada um uma função (jogo, rng) que dá o lance. Devolve (vitórias de um, empates, do outro).

    Cada abertura sorteada é jogada com as duas cores. Quem passa do limite de lances empata.
    """
    if partidas < 2 or partidas % 2:
        raise ValueError("o duelo pede um número par de partidas")
    placar = [0, 0, 0]
    for n in range(partidas):
        rng, jogo = random.Random(semente + n // 2), jogo_novo()
        for _ in range(abertura):
            jogo.joga(rng.choice(jogo.lances()))
        brancas, pretas = (um, outro) if n % 2 == 0 else (outro, um)
        lances = 0
        while jogo.resultado() is None and lances < limite:
            jogo.joga((brancas if jogo.vez == 1 else pretas)(jogo, rng))
            lances += 1
        fim = jogo.resultado()
        venceu = {"brancas": brancas, "pretas": pretas}.get(fim)
        placar[1 if venceu is None else 0 if venceu is um else 2] += 1
    return tuple(placar)


def caminhos(jogo, fundo: int) -> int:
    """Quantas sequências de lances existem daqui até essa profundidade."""
    if fundo == 1:
        return len(jogo.lances())
    return sum(caminhos(depois(jogo, lance), fundo - 1) for lance in jogo.lances())


def main() -> None:
    print("sequências de lances, da posição inicial do xadrez:", *(caminhos(Xadrez(), n) for n in range(1, 5)))
    jogo, toma = segue(LEGAL), "g4d1"
    print("\na dama de graça")
    print("minimax    lance   nota de tomar a dama   segundos")
    for fundo in (3, 4):
        inicio = perf_counter()
        lance = olha(jogo, fundo, random.Random(2026))
        segundos = perf_counter() - inicio
        nota = next(1 - minimax(depois(jogo, um), fundo - 1) for um in jogo.lances() if nome(um) == toma)
        print(f"{fundo:>7}{nome(lance):>9}{nota:>23.2f}{segundos:>11.1f}")
    print("sorteio    lance   média de tomar   voltas nele   segundos")
    for voltas in (1000, 4000, 8000):
        inicio = perf_counter()
        raiz = cresce(jogo, voltas, random.Random(2026))
        dama = next(no for lance, no in raiz.filhos.items() if nome(lance) == toma)
        print(f"{voltas:>7}{nome(mais_visitado(raiz)):>9}{dama.media():>17.2f}{dama.voltas:>14}"
              f"{perf_counter() - inicio:>11.1f}")


if __name__ == "__main__":
    main()
