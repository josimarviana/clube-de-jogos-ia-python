"""Aula 1: jogar muitas partidas e guardar uma linha por partida.

    python3 -m laboratorio.partidas damas 10000 --semente 2026 --arquivo dados/damas.csv
"""

import argparse
import csv
import random
from collections import Counter
from pathlib import Path

from laboratorio.damas import Damas
from laboratorio.vinte_e_um import mao_de_21

COLUNAS = ["partida", "semente", "jogo", "vencedor", "lances"]


def joga_damas(rng: random.Random) -> tuple:
    """Uma partida de damas em que os dois lados sorteiam o lance. Devolve (vencedor, lances)."""
    jogo, lances = Damas(), 0
    while jogo.resultado() is None:
        jogo.joga(rng.choice(jogo.lances()))
        lances += 1
    return jogo.resultado(), lances


JOGOS = {"damas": joga_damas, "21": mao_de_21}


def uma_partida(jogo: str, semente: int, numero: int = 1) -> dict:
    """Joga uma partida, com um sorteio só dela, e devolve o registro."""
    if jogo not in JOGOS:
        raise ValueError(f"jogo desconhecido: {jogo}")
    vencedor, lances = JOGOS[jogo](random.Random(semente))
    return {"partida": numero, "semente": semente, "jogo": jogo, "vencedor": vencedor, "lances": lances}


def simula(jogo: str, quantas: int, semente: int):
    """Gera os registros, um de cada vez. A partida n usa a semente inicial mais n."""
    if quantas <= 0:
        raise ValueError("a quantidade precisa ser positiva")
    for n in range(1, quantas + 1):
        yield uma_partida(jogo, semente + n, n)


def grava(registros, arquivo) -> int:
    """Escreve os registros em CSV e devolve quantos foram."""
    arquivo = Path(arquivo)
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    total = 0
    with open(arquivo, "w", newline="", encoding="utf-8") as f:
        escritor = csv.DictWriter(f, fieldnames=COLUNAS)
        escritor.writeheader()
        for registro in registros:
            escritor.writerow(registro)
            total += 1
    return total


def le(arquivo) -> list:
    """Lê o CSV e devolve os registros, com os números de volta como números."""
    with open(arquivo, newline="", encoding="utf-8") as f:
        leitor = csv.DictReader(f)
        if leitor.fieldnames != COLUNAS:
            raise ValueError(f"colunas inesperadas: {leitor.fieldnames}")
        registros = list(leitor)
    for registro in registros:
        for coluna in ("partida", "semente", "lances"):
            registro[coluna] = int(registro[coluna])
    return registros


def main() -> None:
    p = argparse.ArgumentParser(description="Joga muitas partidas e guarda uma linha por partida.")
    p.add_argument("jogo", choices=sorted(JOGOS))
    p.add_argument("quantas", type=int)
    p.add_argument("--semente", type=int, default=2026)
    p.add_argument("--arquivo", default=None)
    a = p.parse_args()
    arquivo = a.arquivo or f"dados/{a.jogo}.csv"
    total = grava(simula(a.jogo, a.quantas, a.semente), arquivo)
    print(f"{total} partidas em {arquivo}")
    for vencedor, vezes in Counter(r["vencedor"] for r in le(arquivo)).most_common():
        print(f"{vencedor}: {vezes}")


if __name__ == "__main__":
    main()
