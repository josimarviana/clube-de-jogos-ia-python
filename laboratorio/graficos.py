"""Aula 3: os gráficos da tabela limpa, sem enganar quem olha.

    python3 -m laboratorio.graficos
"""

import random
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from laboratorio.damas import Damas

TINTA, DESTAQUE = "#2b2330", "#b0216f"
CORES = {"pretas": TINTA, "brancas": "white"}          # as brancas ganham contorno


def le_limpa(arquivo="dados/partidas.csv") -> pd.DataFrame:
    """A tabela que a limpeza da aula 2 gravou."""
    return pd.read_csv(arquivo, dtype={"jogo": str, "semente": "Int64", "lances": "Int64"})


def ao_acaso(tabela: pd.DataFrame, jogo: str) -> pd.DataFrame:
    """Só as partidas sorteadas daquele jogo. As do mural são de gente, e ficam fora."""
    return tabela[(tabela["jogo"] == jogo) & (tabela["arquivo"] != "mural")]


def quantas_vezes(maior: float, menor: float, base: float = 0) -> float:
    """Quantas vezes a barra maior parece a menor, se o eixo começa em base."""
    if base >= menor:
        raise ValueError("a base precisa ficar abaixo das duas barras")
    return (maior - base) / (menor - base)


def barras(ax, contagem: pd.Series) -> None:
    """Uma barra por nome, com o número em cima. A base é o zero."""
    cores = [CORES.get(nome, DESTAQUE) for nome in contagem.index]
    desenho = ax.bar(contagem.index, contagem.values, width=0.6, color=cores, edgecolor=TINTA)
    ax.bar_label(desenho, padding=3)
    ax.set_ylim(0, contagem.max() * 1.12)


def faixas(valores, largura: int) -> list:
    """Os limites das faixas: todas com os mesmos inteiros dentro, e nenhum valor na divisa."""
    if largura < 1 or largura != int(largura):
        raise ValueError("a largura precisa ser um inteiro positivo")
    primeira = int(min(valores)) // largura * largura
    return [limite - 0.5 for limite in range(primeira, int(max(valores)) + largura + 1, largura)]


def histograma(ax, valores, largura: int, cor: str = DESTAQUE):
    """Quantos valores caem em cada faixa."""
    contagens, _, _ = ax.hist(valores, bins=faixas(valores, largura), color=cor, edgecolor="white")
    return contagens


def pecas_no_fim(semente: int) -> int:
    """Joga a partida de novo e conta as peças que sobraram no tabuleiro."""
    rng, jogo = random.Random(semente), Damas()
    while jogo.resultado() is None:
        jogo.joga(rng.choice(jogo.lances()))
    return sum(casa != 0 for casa in jogo.casas)


def pontos(ax, x, y, tremor: float = 0.3, semente: int = 2026) -> None:
    """Um ponto por linha, transparente e com um tremor pequeno, para os iguais não se esconderem."""
    if not 0 <= tremor < 0.5:
        raise ValueError("com meio lance de tremor, um ponto invade o vizinho")
    rng = random.Random(semente)
    treme = lambda valores: [v + rng.uniform(-tremor, tremor) for v in valores]
    ax.scatter(treme(x), treme(y), s=6, alpha=0.15, color=DESTAQUE, linewidths=0)


def limpa_eixos(ax, titulo: str, x: str, y: str) -> None:
    """Título que diz o que se vê, eixos com nome e nenhuma linha sobrando."""
    ax.set_title(titulo, loc="left", fontsize=11)
    ax.set_xlabel(x)
    ax.set_ylabel(y)
    ax.spines[["top", "right"]].set_visible(False)


def main() -> None:
    tabela, pasta = le_limpa(), Path("dados/graficos")
    pasta.mkdir(parents=True, exist_ok=True)
    damas, vinte_e_um = ao_acaso(tabela, "damas"), ao_acaso(tabela, "21")

    fig, ax = plt.subplots(figsize=(5, 3.6))
    barras(ax, damas["vencedor"].value_counts())
    limpa_eixos(ax, "Nas damas ao acaso, os dois lados quase empatam", "quem venceu", "partidas")
    fig.savefig(pasta / "damas.png", dpi=200, bbox_inches="tight")

    fig, ax = plt.subplots(figsize=(5, 3.6))
    barras(ax, vinte_e_um["vencedor"].value_counts())
    limpa_eixos(ax, "No 21, a banca vence o dobro", "quem venceu", "mãos")
    fig.savefig(pasta / "21.png", dpi=200, bbox_inches="tight")

    fig, ax = plt.subplots(figsize=(7, 3.6))
    histograma(ax, damas["lances"], 2)
    limpa_eixos(ax, "A maioria das partidas dura de 40 a 55 lances", "lances na partida", "partidas")
    fig.savefig(pasta / "lances.png", dpi=200, bbox_inches="tight")

    fig, ax = plt.subplots(figsize=(7, 3.6))
    pontos(ax, damas["lances"], [pecas_no_fim(int(s)) for s in damas["semente"]])
    limpa_eixos(ax, "Quanto mais longa a partida, menos peças sobram", "lances na partida", "peças no fim")
    fig.savefig(pasta / "pecas.png", dpi=200, bbox_inches="tight")
    print(f"4 gráficos em {pasta}")


if __name__ == "__main__":
    main()
