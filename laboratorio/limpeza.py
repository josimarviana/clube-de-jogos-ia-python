"""Aula 2: juntar os arquivos da turma, arrumar os nomes, tirar as repetidas e resumir.

    python3 -m laboratorio.limpeza
"""

from pathlib import Path

import pandas as pd

from laboratorio.partidas import COLUNAS

VENCEDORES = {"damas": {"brancas", "pretas", "empate"}, "21": {"jogador", "banca", "empate"}}


def carrega(pasta) -> pd.DataFrame:
    """Empilha os CSVs da pasta, com uma coluna que diz de qual arquivo veio cada linha."""
    partes = []
    for arquivo in sorted(Path(pasta).glob("*.csv")):
        parte = pd.read_csv(arquivo, dtype={"jogo": str})      # sem isto, "21" vira o número 21
        if list(parte.columns) != COLUNAS:
            raise ValueError(f"colunas inesperadas em {arquivo.name}: {list(parte.columns)}")
        partes.append(parte.assign(arquivo=arquivo.stem))
    if not partes:
        raise ValueError(f"nenhum CSV em {pasta}")
    return pd.concat(partes, ignore_index=True)


def padroniza(tabela: pd.DataFrame) -> pd.DataFrame:
    """Um nome só para cada coisa, e inteiros que aceitam vazio."""
    return tabela.assign(
        jogo=tabela["jogo"].str.strip().str.lower(),
        vencedor=tabela["vencedor"].str.strip().str.lower(),
        semente=tabela["semente"].astype("Int64"),
        lances=tabela["lances"].astype("Int64"),
    )


def sem_repetidas(tabela: pd.DataFrame) -> pd.DataFrame:
    """Mesmo jogo e mesma semente é a mesma partida. Sem semente, não há como saber: fica."""
    repetida = tabela["semente"].notna() & tabela.duplicated(["jogo", "semente"])
    return tabela[~repetida].reset_index(drop=True)


def confere(tabela: pd.DataFrame) -> pd.DataFrame:
    """Devolve a mesma tabela, ou diz o que há de estranho nela."""
    for jogo, grupo in tabela.groupby("jogo", dropna=False):
        if jogo not in VENCEDORES:
            raise ValueError(f"jogo desconhecido: {jogo}")
        estranhos = set(grupo["vencedor"]) - VENCEDORES[jogo]
        if estranhos:
            raise ValueError(f"vencedor desconhecido em {jogo}: {estranhos}")
    if (tabela["lances"] < 0).any():
        raise ValueError("há partida com lances negativos")
    return tabela


def resumo(tabela: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por jogo e arquivo: quantas partidas, quantas com lances e a média deles."""
    return tabela.groupby(["jogo", "arquivo"]).agg(
        partidas=("partida", "size"),
        com_lances=("lances", "count"),
        media=("lances", "mean"),
    )


def main() -> None:
    crua = carrega("dados/turma")
    print(f"{len(crua):>6} linhas nos arquivos")
    limpa = confere(sem_repetidas(padroniza(crua)))
    print(f"{len(limpa):>6} partidas diferentes")
    limpa.to_csv("dados/partidas.csv", index=False)
    print(resumo(limpa).round(1))


if __name__ == "__main__":
    main()
