"""Aula 9: duas colunas andam juntas? A correlação, a reta e o que sobra dela.

    python3 -m laboratorio.arena
    python3 -m laboratorio.relacao
"""

from math import sqrt

import pandas as pd

from laboratorio.arena import PONTOS, esperado
from laboratorio.hipotese import pela_curva
from laboratorio.medidas import media

AQUECIMENTO = 400          # no começo todos têm 1200, e o Elo ainda não sabe nada


def _desvios(x, y) -> tuple:
    """A distância de cada valor até a média da sua coluna."""
    x, y = list(x), list(y)
    if len(x) != len(y):
        raise ValueError("cada x precisa do seu y")
    if len(set(x)) < 2:
        raise ValueError("se x não muda, não há relação para medir")
    mx, my = media(x), media(y)
    return [v - mx for v in x], [v - my for v in y], mx, my


def correlacao(x, y) -> float:
    """De -1 a 1: o quanto os pontos seguem uma reta. Zero: reta nenhuma."""
    dx, dy, _, _ = _desvios(x, y)
    if not any(dy):
        raise ValueError("se y não muda, não há relação para medir")
    return sum(a * b for a, b in zip(dx, dy)) / sqrt(sum(a * a for a in dx) * sum(b * b for b in dy))


def reta(x, y) -> tuple:
    """A inclinação e a altura no zero da reta com a menor soma de erros ao quadrado."""
    dx, dy, mx, my = _desvios(x, y)
    inclinacao = sum(a * b for a, b in zip(dx, dy)) / sum(a * a for a in dx)
    return inclinacao, my - inclinacao * mx


def sobras(x, y, inclinacao: float, altura: float) -> list:
    """O que aconteceu menos o que a reta previa."""
    return [b - (altura + inclinacao * a) for a, b in zip(x, y)]


def margem_da_altura(x, y) -> float:
    """Dois erros padrão da altura no zero."""
    dx, _, mx, _ = _desvios(x, y)
    n = len(dx)
    if n < 3:
        raise ValueError("com menos de três pontos, a reta não tem margem")
    variancia = sum(s * s for s in sobras(x, y, *reta(x, y))) / (n - 2)
    return 2 * sqrt(variancia * (1 / n + mx * mx / sum(a * a for a in dx)))


def le_temporada(arquivo="dados/arena.csv", aquecimento: int = AQUECIMENTO) -> pd.DataFrame:
    """A tabela da Arena, sem o aquecimento, com a diferença de Elo e os pontos das brancas."""
    t = pd.read_csv(arquivo)
    t = t[t["partida"] > aquecimento].copy()
    t["diferenca"] = t["elo_brancas"] - t["elo_pretas"]
    t["pontos"] = t["vencedor"].map(PONTOS)
    return t


def por_faixa(t: pd.DataFrame, largura: int = 100) -> pd.DataFrame:
    """Em cada faixa de diferença: quantas partidas, os pontos das brancas e o palpite do Elo."""
    faixa = (t["diferenca"] // largura * largura).rename("faixa")
    com = t.assign(palpite=t["diferenca"].map(esperado))
    return com.groupby(faixa).agg(partidas=("pontos", "size"), pontos=("pontos", "mean"), palpite=("palpite", "mean"))


def acertos(t: pd.DataFrame) -> tuple:
    """Apostando sempre em quem tem mais Elo: quantos acertos, em quantas partidas decididas?"""
    d = t[(t["diferenca"] != 0) & (t["vencedor"] != "empate")]
    return int(((d["diferenca"] > 0) == (d["vencedor"] == "brancas")).sum()), len(d)


def main() -> None:
    for nome, arquivo in (("quem ganhou fica com as brancas", "dados/arena.csv"), ("cor na moeda", "dados/arena-moeda.csv")):
        t = le_temporada(arquivo)
        x, y = t["diferenca"].tolist(), t["pontos"].tolist()
        venceu = t["vencedor"].value_counts()
        decididas = int(venceu["brancas"] + venceu["pretas"])
        inclinacao, altura = reta(x, y)
        certos, total = acertos(t)
        print(f"{nome}: {len(t)} partidas")
        print(f"  brancas venceram {venceu['brancas']} de {decididas}, {venceu['brancas'] / decididas:.1%}"
              f" (valor-p {pela_curva(int(venceu['brancas']), decididas):.1e})")
        print(f"  Elo das brancas menos o das pretas, em média: {media(x):+.0f}")
        print(f"  correlação {correlacao(x, y):.2f}; reta: {altura:.1%} + {inclinacao * 100:.1%} a cada 100 pontos")
        print(f"  com Elos iguais, brancas fazem {altura:.1%}, com margem de {margem_da_altura(x, y):.1%}")
        print(f"  quem tem mais Elo venceu {certos} de {total}, {certos / total:.0%}\n")
    print(por_faixa(le_temporada()).round(2))


if __name__ == "__main__":
    main()
