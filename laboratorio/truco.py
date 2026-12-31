"""O truco mineiro do livro 3, só o que o laboratório precisa: a força das cartas, a vaza, quem
ganha a mão e o registro dos gritos. Vem pronto.

As cadeiras são 0, 1, 2 e 3, e as duplas, 0 e 2 contra 1 e 3. Todos jogam sempre a carta mais forte.
"""

import random

ORDEM = "4567QJKA23"                                    # as comuns, da mais fraca à mais forte: 0 a 9
MANILHAS = {"7♦": 10, "A♠": 11, "7♥": 12, "4♣": 13}     # a mais forte é o zap
ZAP, MANILHA, BOA = 13, 10, 7                           # boa: A, 2 ou 3
BARALHO = [valor + naipe for valor in ORDEM for naipe in "♦♠♥♣"]
FORCA = {carta: MANILHAS.get(carta, ORDEM.index(carta[0])) for carta in BARALHO}


def quem_leva(vaza):
    """A cadeira que leva a vaza, ou None se cangou. A vaza é uma lista de (cadeira, carta)."""
    maior = max(FORCA[carta] for _, carta in vaza)
    no_topo = [cadeira for cadeira, carta in vaza if FORCA[carta] == maior]
    return no_topo[0] if len({cadeira % 2 for cadeira in no_topo}) == 1 else None


def quem_ganha(vazas):
    """A dupla que ganhou a mão, None se ninguém ganhou, ou "segue". `vazas` tem a dupla que levou
    cada uma, ou None quando cangou."""
    com_dona = [dupla for dupla in vazas if dupla is not None]
    if vazas and vazas[0] is None:                      # cangou a primeira: decide a próxima que tiver dona
        return com_dona[0] if com_dona else None if len(vazas) == 3 else "segue"
    for dupla in (0, 1):
        if vazas.count(dupla) == 2:
            return dupla
    if len(com_dona) < len(vazas):                      # cangou depois: vale a primeira
        return vazas[0]
    return "segue"


def joga_uma_vaza(maos, sai):
    """Cada um, a partir de quem sai, joga a carta mais forte, que deixa a mão. Devolve a vaza."""
    vaza = []
    for passo in range(4):
        cadeira = (sai + passo) % 4
        carta = max(maos[cadeira], key=FORCA.get)
        maos[cadeira].remove(carta)
        vaza.append((cadeira, carta))
    return vaza


def grito(semente: int, blefe: float = 0.3) -> dict:
    """Uma mão em que alguém gritou truco para nós, logo depois da primeira vaza.

    Nós somos a cadeira 0. Quem grita é a 3, com um 3 ou uma manilha na mão; sem nada disso, blefa
    com a chance `blefe`. As mãos sem grito são puladas. A mão vai até o fim, como se nós
    aceitássemos sempre, para saber quem ganharia.
    """
    if not 0 <= blefe <= 1:
        raise ValueError("a chance de blefar fica entre 0 e 1")
    rng = random.Random(semente)
    while True:
        cartas = BARALHO[:]
        rng.shuffle(cartas)
        maos = [cartas[3 * i:3 * i + 3] for i in range(4)]
        sai = rng.randrange(4)
        vaza = joga_uma_vaza(maos, sai)
        if max(FORCA[carta] for carta in maos[3]) >= 9 or rng.random() < blefe:
            break
    levou = quem_leva(vaza)
    menor, maior = sorted(FORCA[carta] for carta in maos[0])
    foto = {"semente": semente, "cartas": sorted(maos[0], key=FORCA.get, reverse=True),
            "primeira": 0 if levou is None else 1 if levou % 2 == 0 else -1,
            "maior": maior, "menor": menor,
            "sairam": sum(FORCA[carta] >= MANILHA for _, carta in vaza),
            "tentos": rng.randrange(11)}                # o nosso placar: os robôs não olham para ele
    vazas = [None if levou is None else levou % 2]
    while quem_ganha(vazas) == "segue":
        sai = sai if levou is None else levou           # cangou: quem saiu sai de novo
        levou = quem_leva(joga_uma_vaza(maos, sai))
        vazas.append(None if levou is None else levou % 2)
    ganhou = quem_ganha(vazas)
    foto["fim"] = {0: "ganhou", 1: "perdeu", None: "ninguém"}[ganhou]
    foto["venceu"] = 1 if ganhou == 0 else 0
    return foto


def gritos(quantos: int, semente: int = 2026) -> list:
    """O grito n usa a semente inicial mais n."""
    return [grito(semente + n) for n in range(1, quantos + 1)]
