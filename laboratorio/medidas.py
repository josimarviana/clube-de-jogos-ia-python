"""Aula 5: quanto dura uma partida? O valor do meio, a variação e a rodada do torneio.

    python3 -m laboratorio.medidas
"""

import random

from laboratorio.graficos import ao_acaso, le_limpa

MESAS, RODADAS = 8, 5
MINUTOS_POR_LANCE = 0.5          # a regra do torneio: 30 segundos por lance


def media(valores) -> float:
    """A soma dividida igualmente entre todos."""
    valores = list(valores)
    if not valores:
        raise ValueError("sem valores não há média")
    return sum(valores) / len(valores)


def mediana(valores) -> float:
    """O valor do meio da fila. Com quantidade par, a média dos dois do meio."""
    fila = sorted(valores)
    if not fila:
        raise ValueError("sem valores não há mediana")
    meio = len(fila) // 2
    return fila[meio] if len(fila) % 2 else (fila[meio - 1] + fila[meio]) / 2


def desvio_padrao(valores) -> float:
    """A distância típica até a média. Divide por n - 1, como o pandas."""
    valores = list(valores)
    if len(valores) < 2:
        raise ValueError("com menos de dois valores não há variação")
    m = media(valores)
    return (sum((v - m) ** 2 for v in valores) / (len(valores) - 1)) ** 0.5


def suspeitos(valores) -> list:
    """Os valores longe demais da metade central. São para conferir, e não para apagar."""
    fila = sorted(valores)
    if len(fila) < 4:
        raise ValueError("com menos de quatro valores não há quartos")
    metade = len(fila) // 2
    q1, q3 = mediana(fila[:metade]), mediana(fila[-metade:])
    folga = 1.5 * (q3 - q1)
    return [v for v in fila if v < q1 - folga or v > q3 + folga]


def rodada(valores, mesas: int, rng: random.Random) -> int:
    """Uma partida sorteada por mesa. A rodada só acaba quando acaba a mais longa."""
    if mesas < 1:
        raise ValueError("uma rodada precisa de pelo menos uma mesa")
    return max(rng.choice(valores) for _ in range(mesas))


def torneios(valores, quantos: int, rng: random.Random, mesas: int = MESAS, rodadas: int = RODADAS) -> list:
    """Quantos minutos de jogo dura cada torneio simulado, do mais curto ao mais longo."""
    return sorted(
        MINUTOS_POR_LANCE * sum(rodada(valores, mesas, rng) for _ in range(rodadas))
        for _ in range(quantos)
    )


def main() -> None:
    tabela = le_limpa()
    grupos = {
        "acaso": ao_acaso(tabela, "damas")["lances"].astype(int).tolist(),
        "mural": tabela[tabela["arquivo"] == "mural"]["lances"].dropna().astype(int).tolist(),
    }
    print("lances   partidas   média  mediana  desvio  suspeitos")
    for nome, v in grupos.items():
        print(f"{nome:<8}{len(v):>9}{media(v):>8.1f}{mediana(v):>9.1f}{desvio_padrao(v):>8.1f}{len(suspeitos(v)):>11}")
    minutos = torneios(grupos["mural"], 10_000, random.Random(2026))
    print(f"\ntorneio com {MESAS} mesas e {RODADAS} rodadas, em minutos de jogo")
    print(f"  pela média da partida: {RODADAS * MINUTOS_POR_LANCE * media(grupos['mural']):.0f}")
    print(f"  esperando a última mesa: {media(minutos):.0f}")
    print(f"  nove em cada dez torneios acabam em até {minutos[8_999]:.0f}")


if __name__ == "__main__":
    main()
