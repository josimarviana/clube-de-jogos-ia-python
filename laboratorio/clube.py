"""As partidas do clube contra o robô de damas, com a hora de cada uma. Vem pronto.

Os sócios e as partidas são inventados: um programa sorteia tudo, com semente, e ninguém jogou damas aqui.
Metade dos sócios é iniciante, e a turma deles é à noite. Quem escreveu este arquivo sabe uma coisa que
a planilha não conta: a chance de vencer sai da força do sócio e de começar com as brancas. A hora não entra.
"""

import random

from laboratorio.classificar import sigmoide

NOITE = 19                                              # das 19h em diante é noite
CONHECIDOS = {1: "Ana", 3: "Bruno", 5: "Carla"}


def socios(semente: int = 2026, quantos: int = 40, primeiro: int = 1) -> list:
    """Metade antigos (números ímpares), metade iniciantes. A força ninguém vê: ela não vai para a planilha."""
    if quantos < 1:
        raise ValueError("o clube precisa de ao menos um sócio")
    rng, lista = random.Random(semente), []
    for numero in range(primeiro, primeiro + quantos):
        iniciante = numero % 2 == 0
        lista.append({"nome": CONHECIDOS.get(numero, f"sócio {numero:02d}"), "iniciante": int(iniciante),
                      "forca": (-2.0 if iniciante else 0.1) + rng.gauss(0, 0.6)})
    return lista


def planilha(lista, partidas: int = 1_200, semente: int = 2026, turma: str = "noite") -> list:
    """Uma linha por partida. `turma` diz quando os iniciantes têm aula: "noite" ou "tarde"."""
    if turma not in ("noite", "tarde"):
        raise ValueError("a turma dos iniciantes é à tarde ou à noite")
    rng, linhas = random.Random(semente), []
    for partida in range(1, partidas + 1):
        socio = rng.choice(lista)
        na_hora_da_turma = rng.random() < (0.85 if socio["iniciante"] else 0.2)
        de_noite = na_hora_da_turma == (turma == "noite")
        sorteio = rng.random()                          # um sorteio só, para a hora não mexer no resto
        hora = NOITE + int(4 * sorteio) if de_noite else 14 + int(5 * sorteio)
        brancas = rng.randint(0, 1)
        venceu = int(rng.random() < sigmoide(socio["forca"] + 0.5 * brancas))
        linhas.append({"partida": partida, "nome": socio["nome"], "iniciante": socio["iniciante"],
                       "hora": hora, "noite": int(de_noite), "brancas": brancas, "venceu": venceu})
    return linhas
