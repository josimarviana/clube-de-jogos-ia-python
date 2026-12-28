"""Aula 7: quanto vale a média de poucas partidas? Erro padrão, intervalo e tamanho da amostra.

    python3 -m laboratorio.amostra
"""

import random
from math import ceil, sqrt

from laboratorio.graficos import ao_acaso, le_limpa
from laboratorio.medidas import desvio_padrao, media
from laboratorio.torneio import do_sabado


def erro_padrao(valores) -> float:
    """O quanto a média costuma mudar de uma amostra para outra do mesmo tamanho."""
    valores = list(valores)
    return desvio_padrao(valores) / sqrt(len(valores))


def intervalo(valores, erros: float = 2) -> tuple:
    """A média, dois erros padrão para baixo e dois para cima: perto de 95% de confiança."""
    valores = list(valores)
    m, folga = media(valores), erros * erro_padrao(valores)
    return m - folga, m + folga


def reamostra(valores, vezes: int, rng: random.Random, medida=media) -> tuple:
    """O intervalo de 95% sem fórmula: sorteia a amostra de dentro dela mesma, com reposição."""
    valores = list(valores)
    if vezes < 40:
        raise ValueError("com menos de 40 sorteios não há pontas para cortar")
    medidas = sorted(medida(rng.choices(valores, k=len(valores))) for _ in range(vezes))
    corte = vezes // 40                       # 2,5% em cada ponta
    return medidas[corte], medidas[-corte - 1]


def cobertura(populacao, tamanho: int, vezes: int, rng: random.Random, erros: float = 2) -> float:
    """De cada amostra sai um intervalo. Que parte deles contém a média verdadeira?"""
    verdadeira, acertos = media(populacao), 0
    for _ in range(vezes):
        baixo, alto = intervalo(rng.sample(populacao, tamanho), erros)
        acertos += baixo <= verdadeira <= alto
    return acertos / vezes


def quantas_partidas(desvio: float, margem: float) -> int:
    """Quantas partidas são precisas para a média ficar a até esta margem."""
    if margem <= 0:
        raise ValueError("a margem precisa ser maior que zero")
    return ceil((2 * desvio / margem) ** 2)


def teto_do_nunca_visto(partidas: int, confianca: float = 0.95) -> float:
    """A maior chance que ainda combina com nunca ter visto algo em tantas partidas."""
    if partidas < 1:
        raise ValueError("sem partidas não dá para dizer nada")
    return 1 - (1 - confianca) ** (1 / partidas)


def main() -> None:
    tabela = le_limpa()
    acaso = ao_acaso(tabela, "damas")["lances"].astype(int).tolist()
    mural = tabela[tabela["arquivo"] == "mural"]["lances"].dropna().astype(int).tolist()
    print("amostra   partidas   média   erro    a conta      sorteando")
    for nome, v in (("mural", mural), ("sábado", do_sabado()), ("juntas", mural + do_sabado())):
        a, b = intervalo(v)
        c, d = reamostra(v, 10_000, random.Random(2026))
        print(f"{nome:<8}{len(v):>10}{media(v):>8.1f}{erro_padrao(v):>7.2f}{a:>8.1f} a {b:.1f}{c:>8.1f} a {d:.1f}")
    print(f"\nnas partidas ao acaso, a média verdadeira é {media(acaso):.1f}")
    for n in (17, 100):
        print(f"  com {n:>3} partidas, o intervalo acerta {cobertura(acaso, n, 10_000, random.Random(2026)):.1%} das vezes")
    print(f"\nnunca visto em 17 partidas: a chance ainda pode ser de {teto_do_nunca_visto(17):.0%}")
    print(f"para errar a média por até 1 lance: {quantas_partidas(desvio_padrao(mural), 1)} partidas")


if __name__ == "__main__":
    main()
