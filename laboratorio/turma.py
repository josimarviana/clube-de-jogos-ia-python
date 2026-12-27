"""Aula 2: os quatro arquivos que a turma juntou, do jeito que chegaram.

    python3 -m laboratorio.turma

Três saem das sementes de cada um. O quarto é o papel do mural: vinte partidas
entre pessoas, digitadas à mão, sem semente e com três contagens esquecidas.
"""

import csv
from pathlib import Path

from laboratorio.partidas import grava, simula

MURAL = """partida,semente,jogo,vencedor,lances
1,,DAMAS ,Brancas,61
2,,DAMAS ,Pretas,48
3,,DAMAS ,Brancas,55
4,,DAMAS ,Brancas,
5,,DAMAS ,Pretas,72
6,,DAMAS ,Brancas,66
7,,DAMAS ,Pretas,51
8,,DAMAS ,Pretas,58
9,,DAMAS ,Brancas,
10,,DAMAS ,Brancas,63
11,,DAMAS ,Pretas,69
12,,DAMAS ,Brancas,47
13,,DAMAS ,Pretas,54
14,,DAMAS ,Brancas,70
15,,DAMAS ,Pretas,
16,,DAMAS ,Brancas,59
17,,DAMAS ,Pretas,62
18,,DAMAS ,Brancas,57
19,,DAMAS ,Pretas,65
20,,DAMAS ,Brancas,52
"""


def monta(pasta="dados/turma", quantas: int = 10_000) -> dict:
    """Escreve os quatro arquivos e devolve quantas partidas há em cada um."""
    pasta = Path(pasta)
    damas = lambda semente: simula("damas", quantas, semente)
    total = {
        "ana": grava(damas(2026), pasta / "ana.csv"),
        "bruno": grava(simula("21", quantas, 2026), pasta / "bruno.csv"),
        # a Carla abriu o arquivo na planilha e arrumou o nome do jogo
        "carla": grava(({**r, "jogo": "Damas"} for r in damas(2027)), pasta / "carla.csv"),
    }
    (pasta / "mural.csv").write_text(MURAL, encoding="utf-8")
    total["mural"] = len(list(csv.reader(MURAL.splitlines()))) - 1
    return total


if __name__ == "__main__":
    for nome, partidas in monta().items():
        print(f"{nome + '.csv':<11}{partidas:>6} partidas")
