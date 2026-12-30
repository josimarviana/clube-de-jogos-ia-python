"""Aula 9: a temporada dos robôs. Dezesseis jogadores de damas, e o Elo que a Arena dá a cada um.

    python3 -m laboratorio.arena

O r01 sorteia todos os lances. O r16 pensa em todos. Entre um e outro, cada robô pensa em
parte dos lances. A tabela não conta isso: só mostra o Elo, como na Arena.
"""

import csv
import random
from math import floor
from pathlib import Path

from laboratorio.damas import Damas

ROBOS = 16
INICIAL, K = 1200, 32                      # os números da Arena, no livro 4
PONTOS = {"brancas": 1.0, "empate": 0.5, "pretas": 0.0}      # quanto as brancas fizeram
COLUNAS = ["partida", "brancas", "pretas", "elo_brancas", "elo_pretas", "vencedor", "lances"]


def cuidado(robo: int) -> float:
    """Em que parte dos lances este robô pensa: de 0 (r01) a 1 (r16)."""
    return (robo - 1) / (ROBOS - 1)


def pensa(jogo: Damas, rng: random.Random):
    """Olha a resposta do adversário: quer tomar mais do que vai perder, e virar dama."""
    melhores, nota = [], None
    for lance in jogo.lances():
        caminho, tomadas = lance
        depois = Damas()
        depois.casas, depois.vez = jogo.casas[:], jogo.vez
        depois.joga(lance)
        respostas = depois.lances()
        perde = max(len(r[1]) for r in respostas) if respostas else -20      # sem resposta, venceu
        coroou = abs(jogo.casas[caminho[0]]) == 1 and abs(depois.casas[caminho[-1]]) == 2
        vale = len(tomadas) - perde + 2 * coroou
        if nota is None or vale > nota:
            melhores, nota = [lance], vale
        elif vale == nota:
            melhores.append(lance)
    return rng.choice(melhores)


def joga(brancas: int, pretas: int, rng: random.Random) -> tuple:
    """Uma partida entre dois robôs. Devolve (vencedor, lances)."""
    jogo, lances = Damas(), 0
    while jogo.resultado() is None:
        robo = brancas if jogo.vez == 1 else pretas
        pensou = rng.random() < cuidado(robo)
        jogo.joga(pensa(jogo, rng) if pensou else rng.choice(jogo.lances()))
        lances += 1
    return jogo.resultado(), lances


def esperado(diferenca: float) -> float:
    """O palpite do Elo: que parte do ponto faz quem tem esta diferença a favor."""
    return 1 / (1 + 10 ** (-diferenca / 400))


def quem_ganhou(a: int, b: int, venceu: dict, rng: random.Random) -> tuple:
    """O costume do clube: quem ganhou a última fica com as brancas. Se deu na mesma, sorteia."""
    if venceu.get(a, False) == venceu.get(b, False):
        return na_moeda(a, b, venceu, rng)
    return (a, b) if venceu.get(a, False) else (b, a)


def na_moeda(a: int, b: int, venceu: dict, rng: random.Random) -> tuple:
    """A cor sorteada, sem olhar para ninguém."""
    return (a, b) if rng.random() < 0.5 else (b, a)


def temporada(partidas: int, semente: int, cor=quem_ganhou, partida=joga) -> list:
    """Sorteia os pares, joga e atualiza o Elo. Cada linha traz o Elo de ANTES da partida.
    `partida` joga uma partida; a aula 15 troca por uma que joga igual e fotografa o tabuleiro."""
    if partidas < 1:
        raise ValueError("a temporada precisa de ao menos uma partida")
    rng, elo, venceu, linhas = random.Random(semente), dict.fromkeys(range(1, ROBOS + 1), INICIAL), {}, []
    for n in range(1, partidas + 1):
        b, p = cor(*rng.sample(range(1, ROBOS + 1), 2), venceu, rng)
        vencedor, lances = partida(b, p, rng)
        linhas.append({"partida": n, "brancas": f"r{b:02}", "pretas": f"r{p:02}",
                       "elo_brancas": elo[b], "elo_pretas": elo[p], "vencedor": vencedor, "lances": lances})
        muda = floor(K * (PONTOS[vencedor] - esperado(elo[b] - elo[p])) + 0.5)
        elo[b] += muda
        elo[p] -= muda
        venceu[b], venceu[p] = vencedor == "brancas", vencedor == "pretas"
    return linhas


def grava(linhas, arquivo) -> None:
    arquivo = Path(arquivo)
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    with open(arquivo, "w", newline="", encoding="utf-8") as f:
        escritor = csv.DictWriter(f, fieldnames=COLUNAS)
        escritor.writeheader()
        escritor.writerows(linhas)


if __name__ == "__main__":
    for nome, cor in (("arena", quem_ganhou), ("arena-moeda", na_moeda)):
        linhas = temporada(2_000, 2026, cor)
        grava(linhas, f"dados/{nome}.csv")
        print(f"dados/{nome}.csv: {len(linhas)} partidas")
