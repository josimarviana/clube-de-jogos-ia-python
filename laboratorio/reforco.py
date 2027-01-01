"""Aula 22: aprender jogando. Ninguém diz qual é a jogada certa; a mão acaba, e só então vem a recompensa.

    python3 -m laboratorio.reforco

O estado é o que se vê na hora de decidir, e a política diz o que fazer em cada um. O robô guarda a
recompensa média de pedir e de parar em cada estado, e quase sempre faz o que tem a maior média.
"""

import random
from functools import lru_cache

from laboratorio.vinte_e_um import distribui, pontos

PEDIR, PARAR = "pedir", "parar"
ACOES = (PEDIR, PARAR)
BARALHO = (4,) * 9 + (16,)               # quantas cartas de cada valor: do ás ao 9, quatro; de valor 10, dezesseis
SOMAS, ABERTAS = range(20, 11, -1), (2, 3, 4, 5, 6, 7, 8, 9, 10, 1)


def estado(mao, aberta: int) -> tuple:
    """O que o jogador vê: os pontos dele, se há um ás valendo 11, e a carta aberta da banca."""
    return pontos(mao), pontos(mao) != sum(mao), aberta


def estados() -> list:
    """Todas as situações em que o jogador ainda decide: 27 mãos diferentes, contra dez cartas da banca."""
    duras = [(soma, False) for soma in range(4, 21)]
    return [(soma, as11, aberta) for soma, as11 in duras + [(soma, True) for soma in range(12, 21)]
            for aberta in ABERTAS]


def saldo(jogador: int, banca: int) -> int:
    """A recompensa da mão: 1 se o jogador vence, 0 no empate, −1 se ele perde. Quem estoura primeiro perde."""
    if jogador > 21:
        return -1
    if banca > 21 or jogador > banca:
        return 1
    return 0 if jogador == banca else -1


def joga(politica, rng: random.Random, recompensa=saldo) -> tuple:
    """Uma mão inteira. Devolve as decisões, na ordem, e a recompensa, que só existe no fim."""
    monte, jogador, banca = distribui(rng)
    decisoes = []
    while pontos(jogador) < 21:
        onde = estado(jogador, banca[0])
        acao = politica(onde)
        decisoes.append((onde, acao))
        if acao == PARAR:
            break
        jogador.append(monte.pop())
    while pontos(jogador) <= 21 and pontos(banca) < 17:
        banca.append(monte.pop())
    return decisoes, recompensa(pontos(jogador), pontos(banca))


class Aprendiz:
    """Joga, guarda a média das recompensas de cada ação em cada estado e prefere a maior."""

    def __init__(self, explorar: float = 0.1, semente: int = 2026, recompensa=saldo):
        if not 0 <= explorar <= 1:
            raise ValueError("a chance de explorar fica entre 0 e 1")
        self.explorar, self.recompensa, self.rng = explorar, recompensa, random.Random(semente)
        self.vezes, self.media, self.maos = {}, {}, 0

    def melhor(self, onde) -> str:
        """A ação de maior média. Ação nunca tentada vale zero; no empate, parar."""
        return PEDIR if self.media.get((onde, PEDIR), 0.0) > self.media.get((onde, PARAR), 0.0) else PARAR

    def escolhe(self, onde) -> str:
        """Quase sempre a melhor; de vez em quando, uma ação sorteada."""
        return self.rng.choice(ACOES) if self.rng.random() < self.explorar else self.melhor(onde)

    def anota(self, decisoes, ganho: float) -> None:
        """Toda decisão da mão recebe a mesma recompensa, e a média anda um pouco na direção dela."""
        for par in decisoes:
            self.vezes[par] = self.vezes.get(par, 0) + 1
            antes = self.media.get(par, 0.0)
            self.media[par] = antes + (ganho - antes) / self.vezes[par]

    def treina(self, maos: int) -> "Aprendiz":
        if maos < 0:
            raise ValueError("a quantidade de mãos não pode ser negativa")
        for _ in range(maos):
            self.anota(*joga(self.escolhe, self.rng, self.recompensa))
        self.maos += maos
        return self

    def politica(self) -> dict:
        """O que ele faz em cada estado quando para de explorar."""
        return {onde: self.melhor(onde) for onde in estados()}


# a conta: com as regras e o baralho na mão, dá para saber o valor exato de cada ação, sem jogar

@lru_cache(maxsize=None)
def final_da_banca(resto: tuple, soma: int, tem_as: bool, repoe: bool = False) -> tuple:
    """A chance de a banca acabar com 17, 18, 19, 20, 21 ou estourar. `soma` conta o ás como 1.

    As cartas saem de `resto`; com `repoe`, cada uma volta ao baralho antes da seguinte.
    """
    total = soma + 10 if tem_as and soma + 10 <= 21 else soma
    if total >= 17:
        return tuple(float(k == min(total, 22) - 17) for k in range(6))
    chances = [0.0] * 6
    for carta, chance in cartas(resto):
        depois = final_da_banca(resto if repoe else sem(resto, carta), soma + carta, tem_as or carta == 1, repoe)
        chances = [c + chance * d for c, d in zip(chances, depois)]
    return tuple(chances)


def cartas(baralho: tuple) -> list:
    """Cada carta que ainda pode sair, com a chance dela."""
    quantas = sum(baralho)
    return [(i + 1, n / quantas) for i, n in enumerate(baralho) if n]


def sem(baralho: tuple, *tiradas) -> tuple:
    """O baralho sem essas cartas."""
    resto = list(baralho)
    for carta in tiradas:
        resto[carta - 1] -= 1
    return tuple(resto)


def valor_de_parar(resto: tuple, meus: int, aberta: int, recompensa=saldo, repoe: bool = False) -> float:
    """A recompensa média de parar com `meus` pontos. A fechada da banca ainda está em `resto`."""
    finais = final_da_banca(resto, aberta, aberta == 1, repoe)
    return sum(chance * recompensa(meus, 17 + k) for k, chance in enumerate(finais))


def valor_da_mao(politica: dict, mao: tuple, aberta: int, recompensa=saldo, primeira: str | None = None) -> float:
    """O valor exato de uma mão para quem segue a política. `primeira` troca só a primeira decisão."""
    meus = pontos(mao)
    if meus > 21:
        return recompensa(meus, 0)
    resto = sem(BARALHO, aberta, *mao)
    if meus == 21 or (primeira or politica[estado(mao, aberta)]) == PARAR:
        return valor_de_parar(resto, meus, aberta, recompensa)
    return sum(chance * valor_da_mao(politica, mao + (carta,), aberta, recompensa) for carta, chance in cartas(resto))


def valor_exato(politica: dict, recompensa=saldo) -> float:
    """A recompensa média por mão de uma política: todas as mãos possíveis, cada uma com a sua chance."""
    return sum(p * q * r * valor_da_mao(politica, (a, b), aberta, recompensa)
               for aberta, p in cartas(BARALHO)
               for a, q in cartas(sem(BARALHO, aberta))
               for b, r in cartas(sem(BARALHO, aberta, a)))


def basica(recompensa=saldo) -> dict:
    """A estratégia básica do nosso 21: a melhor ação em cada estado, pela conta.

    Supõe que cada carta volta ao baralho. É o que fazem as tabelas prontas: elas olham quanto a mão
    soma, e não de que cartas ela é feita.
    """
    @lru_cache(maxsize=None)
    def valores(soma, tem_as, aberta):
        total = soma + 10 if tem_as and soma + 10 <= 21 else soma
        if total > 21:
            return recompensa(total, 0), recompensa(total, 0)
        parar = valor_de_parar(BARALHO, total, aberta, recompensa, repoe=True)
        if total == 21:
            return parar, parar
        pedir = sum(chance * max(valores(soma + carta, tem_as or carta == 1, aberta))
                    for carta, chance in cartas(BARALHO))
        return pedir, parar

    tabela = {}
    for soma, as11, aberta in estados():
        pedir, parar = valores(soma - 10 if as11 else soma, as11, aberta)
        tabela[soma, as11, aberta] = PEDIR if pedir > parar else PARAR
    return tabela


def regra(f) -> dict:
    """Uma política escrita à mão: `f(soma, as11, aberta)` diz se pede."""
    return {onde: PEDIR if f(*onde) else PARAR for onde in estados()}


def desenha(politica: dict, as11: bool = False) -> str:
    """A política numa tabela: uma linha por soma, uma coluna por carta aberta. P pede, um ponto para."""
    linhas = ["banca " + "".join(f"{'A' if a == 1 else a:>3}" for a in ABERTAS)]
    for soma in SOMAS:
        linhas.append(f"{soma:<6}" + "".join("  P" if politica[soma, as11, a] == PEDIR else "  ." for a in ABERTAS))
    return "\n".join(linhas)


# as políticas que já existiam antes de o robô aprender

def do_bruno(soma: int, as11: bool, aberta: int) -> bool:
    """A regra que o Bruno escreveu à mão na aula 16: até 16, e para mais cedo contra carta fraca."""
    fraca = 2 <= aberta <= 6
    return soma < 12 or soma < 17 and not (fraca and not as11)


PRONTAS = {"parar sempre": lambda soma, as11, aberta: False,
           "só pedir sem risco de estourar": lambda soma, as11, aberta: soma < 12 or as11 and soma < 17,
           "pedir até 17, como a banca": lambda soma, as11, aberta: soma < 17,
           "a regra do Bruno": do_bruno}


def so_nao_estourar(jogador: int, banca: int) -> int:
    """A recompensa que o Bruno pediu: −1 se estourar, e mais nada."""
    return -1 if jogador > 21 else 0


def main(maos: int = 1_000_000) -> None:
    bruno = Aprendiz(recompensa=so_nao_estourar).treina(maos // 10).politica()
    print(f"com a recompensa do Bruno, pede em {list(bruno.values()).count(PEDIR)} das {len(bruno)} situações")
    robo = Aprendiz()
    print("\nmãos jogadas     saldo a cada cem mãos, sem explorar")
    for ate in (maos // 10_000, maos // 1_000, maos // 100, maos // 10, maos):
        robo.treina(ate - robo.maos)
        print(f"{ate:>12}{100 * valor_exato(robo.politica()):>10.2f}")
    print("\npolítica                            saldo a cada cem mãos")
    todas = {nome: regra(f) for nome, f in PRONTAS.items()} | {"a que o robô aprendeu": robo.politica(),
                                                              "a estratégia básica": basica()}
    for nome, politica in todas.items():
        print(f"{nome:<36}{100 * valor_exato(politica):>8.2f}")
    print("\nsem ás valendo 11:\n" + desenha(robo.politica()))
    print("\ncom ás valendo 11:\n" + desenha(robo.politica(), as11=True))
    print("\num rei e um seis, e a banca mostra 10:")
    for acao in ACOES:
        print(f"  {acao:<6}{valor_da_mao(basica(), (10, 6), 10, primeira=acao):>7.3f}"
              f"   e a média do robô para todo 16: {robo.media[(16, False, 10), acao]:.3f}")


if __name__ == "__main__":
    main()
