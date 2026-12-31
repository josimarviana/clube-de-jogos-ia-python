"""Aula 11: a árvore de jogo. O minimax, a poda alfa-beta e um robô que olha vários lances à frente.

    python3 -m laboratorio.busca

A nota é sempre de quem tem a vez: positiva, ele está melhor. O fundo é quantos lances se olha à frente.
"""

import random
from time import perf_counter

from laboratorio.damas import Damas

VALOR = {0: 0, 1: 1, 2: 3, -1: -1, -2: -3}      # a dama vale três peões
VITORIA = 1000                                  # mais que qualquer conta de peças
INFINITO = 10 * VITORIA


def depois(jogo: Damas, lance) -> Damas:
    """A posição depois do lance, numa cópia. O jogo de verdade não muda."""
    copia = Damas()
    copia.casas, copia.vez, copia.so_damas = jogo.casas[:], jogo.vez, jogo.so_damas
    copia.joga(lance)
    return copia


def material(jogo: Damas) -> int:
    """O que valem as peças de quem tem a vez, menos as do outro."""
    return jogo.vez * sum(VALOR[peca] for peca in jogo.casas)


def folha(jogo: Damas, fundo: int, avalia=material):
    """A nota da posição em que a busca para, ou None se ainda há o que olhar.
    `avalia` dá a nota da posição parada, para quem tem a vez; a aula 16 troca a conta das peças por outra."""
    fim = jogo.resultado()
    if fim == "empate":
        return 0
    if fim:                                     # quem tem a vez ficou sem lance: perdeu
        return -(VITORIA + fundo)               # e perder mais cedo é pior
    return avalia(jogo) if fundo == 0 else None


class Busca:
    """Dá notas olhando à frente e conta as posições que visita. Com poda=False, é o minimax inteiro."""

    def __init__(self, poda: bool = True, avalia=material):
        self.poda, self.avalia, self.visitas = poda, avalia, 0

    def nota(self, jogo: Damas, fundo: int, alfa: int = -INFINITO, beta: int = INFINITO) -> int:
        """O que quem tem a vez garante. Com poda, só é exata se ficar entre alfa e beta."""
        self.visitas += 1
        valor = folha(jogo, fundo, self.avalia)
        if valor is not None:
            return valor
        melhor = -INFINITO
        for lance in jogo.lances():
            melhor = max(melhor, -self.nota(depois(jogo, lance), fundo - 1, -beta, -alfa))
            alfa = max(alfa, melhor)
            if self.poda and alfa >= beta:      # o outro já tem coisa melhor, e não me deixa chegar aqui
                break
        return melhor

    def melhores(self, jogo: Damas, fundo: int) -> tuple:
        """(os lances que empatam no primeiro lugar, a nota deles)."""
        if fundo < 1:
            raise ValueError("para escolher é preciso olhar ao menos um lance")
        if jogo.resultado() is not None:
            raise ValueError("a partida já acabou")
        escolhidos, melhor = [], -INFINITO
        for lance in jogo.lances():
            # melhor - 1: assim um empate no primeiro lugar volta com a nota exata
            valor = -self.nota(depois(jogo, lance), fundo - 1, -INFINITO, -(melhor - 1))
            if valor > melhor:
                escolhidos, melhor = [lance], valor
            elif valor == melhor:
                escolhidos.append(lance)
        return escolhidos, melhor


def pensa(jogo: Damas, fundo: int, rng: random.Random, avalia=material):
    """O lance do robô que olha `fundo` lances à frente. No empate, sorteia."""
    return rng.choice(Busca(avalia=avalia).melhores(jogo, fundo)[0])


def caminhos(jogo: Damas, fundo: int) -> int:
    """Quantas sequências de lances existem daqui até essa profundidade."""
    if fundo == 0:
        return 1
    return sum(caminhos(depois(jogo, lance), fundo - 1) for lance in jogo.lances())


def duelo(um: int, outro: int, partidas: int, semente: int, abertura: int = 4) -> dict:
    """Quem olha `um` lance à frente contra quem olha `outro`. Cada abertura é jogada com as duas cores."""
    placar = {um: 0, "empate": 0, outro: 0}
    if um == outro or partidas < 2 or partidas % 2:
        raise ValueError("o duelo pede fundos diferentes e um número par de partidas")
    for n in range(partidas):
        rng, jogo = random.Random(semente + n // 2), Damas()
        for _ in range(abertura):
            jogo.joga(rng.choice(jogo.lances()))
        brancas, pretas = (um, outro) if n % 2 == 0 else (outro, um)
        while jogo.resultado() is None:
            jogo.joga(pensa(jogo, brancas if jogo.vez == 1 else pretas, rng))
        placar[{"brancas": brancas, "pretas": pretas}.get(jogo.resultado(), "empate")] += 1
    return placar


def main() -> None:
    print("fundo   minimax   com poda     nota")
    for fundo in range(1, 8):
        inteira, podada = Busca(poda=False), Busca()
        nota = inteira.nota(Damas(), fundo)
        assert nota == podada.nota(Damas(), fundo)
        print(f"{fundo:>5}{inteira.visitas:>10}{podada.visitas:>11}{nota:>9}")
    busca, inicio = Busca(), perf_counter()
    lances, nota = busca.melhores(Damas(), 10)
    print(f"dez lances à frente: {busca.visitas} posições em {perf_counter() - inicio:.1f} s, nota {nota}, "
          f"{len(lances)} lances empatados")


if __name__ == "__main__":
    main()
