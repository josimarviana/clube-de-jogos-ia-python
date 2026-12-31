"""Os robôs de truco da turma: sessenta fichas e as mãos que cada um jogou. Vem pronto.

Cada pessoa da turma preencheu uma ficha com o jeito do seu robô. As fichas são inventadas por este
programa, com semente, e ficam no envelope: a aula 18 só olha para elas no fim.
"""

import random
from dataclasses import dataclass

from laboratorio.truco import BARALHO, FORCA

FORTE = 9                                               # um 3 ou uma manilha
ROBOS, MAOS, SEMENTE = 60, 400, 2026


@dataclass(frozen=True)
class Ficha:
    """O jeito de um robô: a carta com que grita e com que aceita, e a chance de fazer isso sem ela."""
    grita_com: int
    blefe: float
    aceita_com: int
    paga: float

    def __post_init__(self):
        if not (0 <= self.blefe <= 1 and 0 <= self.paga <= 1):
            raise ValueError("as chances ficam entre 0 e 1")


# o que a turma costuma escrever: (parte da turma, grita com, blefe, aceita com, paga)
COSTUMES = ((0.32, (9, 10, 10), (0.00, 0.12), (9, 10), (0.00, 0.15)),       # só com carta
            (0.30, (8, 9, 9), (0.35, 0.75), (7, 8, 9), (0.20, 0.60)),       # blefa
            (0.22, (9, 10, 10), (0.00, 0.15), (6, 7), (0.40, 0.80)),        # paga para ver
            (0.16, (8, 9, 10), (0.00, 0.70), (6, 7, 8, 9, 10), (0.00, 0.80)))   # nenhum dos três


def fichas(quantas: int = ROBOS, semente: int = SEMENTE) -> dict:
    """As fichas do envelope: {nome: ficha}. A Ana, o Bruno e a Carla são os três primeiros."""
    if quantas < 3:
        raise ValueError("a Ana, o Bruno e a Carla sempre jogam")
    rng = random.Random(semente)
    todas = {"Ana": Ficha(9, 0.12, 9, 0.10), "Bruno": Ficha(10, 0.02, 9, 0.05), "Carla": Ficha(9, 0.60, 8, 0.40)}
    for n in range(4, quantas + 1):
        _, grita, blefe, aceita, paga = rng.choices(COSTUMES, weights=[c[0] for c in COSTUMES])[0]
        todas[f"r{n:02}"] = Ficha(rng.choice(grita), round(rng.uniform(*blefe), 2),
                                  rng.choice(aceita), round(rng.uniform(*paga), 2))
    return todas


def robos_novos(quantos: int = 200, semente: int = 7) -> dict:
    """Fichas de robôs que a turma ainda não viu, sorteadas do mesmo jeito."""
    return {nome: ficha for nome, ficha in fichas(quantos + 3, semente).items() if nome.startswith("r")}


def joga(ficha: Ficha, semente: int, vez: str = "fala") -> dict:
    """Uma decisão, com as três cartas na mão e a mesa vazia. Na vez de falar, o robô grita truco ou fica
    quieto. Quando ouve o grito, aceita ou corre."""
    if vez not in ("fala", "ouve"):
        raise ValueError("a vez é de falar ou de ouvir")
    rng = random.Random(semente)
    maior = max(FORCA[carta] for carta in rng.sample(BARALHO, 3))
    carta, sem_carta = (ficha.grita_com, ficha.blefe) if vez == "fala" else (ficha.aceita_com, ficha.paga)
    return {"vez": vez, "maior": maior, "sim": maior >= carta or rng.random() < sem_carta}


def caderno(robos: dict, maos: int = MAOS, semente: int = SEMENTE) -> dict:
    """As mãos de cada robô: {nome: [mão, ...]}. Fala numa, ouve na outra. As mãos são só dele."""
    if maos < 2:
        raise ValueError("cada robô fala e ouve ao menos uma vez")
    return {nome: [joga(ficha, semente + maos * i + n, "fala" if n % 2 else "ouve") for n in range(1, maos + 1)]
            for i, (nome, ficha) in enumerate(robos.items())}


def gritos(maos: list) -> list:
    """As mãos em que o robô gritou."""
    return [m for m in maos if m["vez"] == "fala" and m["sim"]]


def taxas(maos: list) -> dict:
    """Em quantas das vezes de falar o robô grita, e quantos dos gritos que ouviu ele aceita, em porcentagem."""
    conta = {}
    for nome, vez in (("grita", "fala"), ("aceita", "ouve")):
        sins = [m["sim"] for m in maos if m["vez"] == vez]
        if not sins:
            raise ValueError("faltam mãos: o robô precisa ter falado e ouvido")
        conta[nome] = 100 * sum(sins) / len(sins)
    return conta


def resumo(maos: list) -> dict:
    """Os três números de um robô: as duas taxas e, no meio, quantos dos gritos dele são blefe (sem um 3
    nem manilha)."""
    conta, gritou = taxas(maos), gritos(maos)
    if not gritou:
        raise ValueError("faltam mãos: sem gritos, não há blefe para contar")
    return {"grita": conta["grita"], "blefa": 100 * sum(m["maior"] < FORTE for m in gritou) / len(gritou),
            "aceita": conta["aceita"]}


def tabela(maos: dict) -> list:
    """Um exemplo por robô: o nome e os três números."""
    return [{"nome": nome, **resumo(jogadas)} for nome, jogadas in maos.items()]
