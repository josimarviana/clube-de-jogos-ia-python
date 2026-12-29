"""Aula 12: decidir sem ver as cartas do outro. Monte Carlo com o que se sabe dele.

    python3 -m laboratorio.escondidas

Cinco cartas para cada um, sem troca. Cada um põe 1 ficha. A Carla aposta 2 ou mostra as cartas.
Se ela aposta, o robô paga 2 ou corre.
"""

import random
from collections import Counter
from itertools import combinations

from laboratorio.poquer import FORMAS, QUANTAS, VALORES, baralho, e_sequencia

FORCA = {nome: n for n, nome in enumerate(QUANTAS)}     # da mais comum, que perde, para a mais rara
VALETES = (FORCA["par"], VALORES.index("J"))
DAMA = VALORES.index("Q")
ENTRADA, APOSTA = 1, 2
LIMITE = APOSTA / (2 * ENTRADA + 2 * APOSTA)            # paga 2 para disputar 6: um terço


def nota(mao) -> tuple:
    """A força da mão. Entre duas notas, a maior ganha; iguais, empatam."""
    if len(mao) != 5:
        raise ValueError("uma mão tem cinco cartas")
    quantas = Counter(VALORES.index(carta[0]) for carta in mao)
    grupos = sorted(((n, valor) for valor, n in quantas.items()), reverse=True)
    valores = tuple(valor for _, valor in grupos)       # o par antes das cartas soltas
    if len(grupos) < 5:
        return FORCA[FORMAS[tuple(n for n, _ in grupos)]], *valores
    flush, sequencia = len({carta[1] for carta in mao}) == 1, e_sequencia(mao)
    if sequencia and valores[:2] == (12, 3):            # A 2 3 4 5: aqui o ás é a menor
        valores = (3, 2, 1, 0, -1)
    nome = "straight flush" if flush and sequencia else "flush" if flush else "sequência" if sequencia else "nada"
    return FORCA[nome], *valores


# ---- o que se supõe da Carla: com que nota ela aposta?
def qualquer(dela: tuple) -> bool:
    return True


def firme(dela: tuple) -> bool:
    """Só aposta com par de valetes ou melhor."""
    return dela >= VALETES


def solta(dela: tuple) -> bool:
    """Aposta com o que a firme aposta e também com nada, se a carta mais alta não passa da dama."""
    return firme(dela) or (dela[0] == FORCA["nada"] and dela[1] <= DAMA)


# ---- a chance
def ganho(minha: tuple, dela: tuple) -> float:
    return 1 if minha > dela else 0.5 if minha == dela else 0


def mundos(mao, apostaria, rng: random.Random):
    """Sorteia mãos para a Carla, sem fim, e entrega a nota das que combinam com o que ela fez."""
    resto = [carta for carta in baralho() if carta not in mao]
    recusadas = 0
    while True:
        dela = nota(rng.sample(resto, 5))
        if apostaria(dela):
            recusadas = 0
            yield dela
        else:
            recusadas += 1
            if recusadas == 100_000:
                raise ValueError("em cem mil sorteios, nenhuma mão combina com o que ela fez")


def chance(mao, apostaria, rng: random.Random, quantos: int = 1000) -> float:
    """A parte dos mundos em que a minha mão ganha. Empate vale meio."""
    if quantos < 1:
        raise ValueError("é preciso sortear ao menos um mundo")
    minha, dela = nota(mao), mundos(mao, apostaria, rng)
    return sum(ganho(minha, next(dela)) for _ in range(quantos)) / quantos


def chance_contando(mao, apostaria=qualquer) -> float:
    """A resposta exata: passa pelas 1.533.939 mãos que ela pode ter. Leva alguns segundos."""
    minha, total, casos = nota(mao), 0, 0
    resto = [carta for carta in baralho() if carta not in mao]
    for cartas in combinations(resto, 5):
        dela = nota(cartas)
        if apostaria(dela):
            total, casos = total + ganho(minha, dela), casos + 1
    return total / casos


def decide(mao, apostaria, rng: random.Random, teto: int = 1000, lote: int = 50) -> tuple:
    """(paga?, quantos mundos usou). Para assim que o limite fica fora da folga."""
    if teto < 1 or lote < 1:
        raise ValueError("o teto e o lote precisam ser ao menos 1")
    minha, dela, total, usados = nota(mao), mundos(mao, apostaria, rng), 0, 0
    while usados < teto:
        for _ in range(min(lote, teto - usados)):
            total, usados = total + ganho(minha, next(dela)), usados + 1
        # 1/raiz é a margem de uma olhada só; aqui se olha várias vezes, e a folga é maior
        if abs(total / usados - LIMITE) > 1.5 / usados ** 0.5:
            break
    return total / usados > LIMITE, usados


# ---- muitas mãos
def noite(carla, supoe, maos: int, semente: int) -> dict:
    """O robô joga muitas mãos. `carla` é como ela aposta, e `supoe`, como ele acha que ela aposta.

    Com supoe=None, ele corre de toda aposta.
    """
    conta = Counter(saldo=0, apostas=0, pagou=0, ganhou=0, mundos=0)
    for n in range(maos):
        rng = random.Random(semente + n)
        cartas = rng.sample(baralho(), 10)
        dela, minha = nota(cartas[:5]), nota(cartas[5:])
        resultado = (minha > dela) - (minha < dela)
        if not carla(dela):
            conta["saldo"] += ENTRADA * resultado
            continue
        conta["apostas"] += 1
        paga, usados = decide(cartas[5:], supoe, rng) if supoe else (False, 0)
        conta["mundos"] += usados
        if paga:
            conta["pagou"] += 1
            conta["ganhou"] += resultado > 0
            conta["saldo"] += (ENTRADA + APOSTA) * resultado
        else:
            conta["saldo"] -= ENTRADA
    return dict(conta)


def main() -> None:
    mao = "Q♣ Q♥ K♣ 9♠ 5♦".split()
    print("par de damas, mil mundos; para pagar, a chance precisa passar de 33%")
    for supoe in (qualquer, firme, solta):
        paga, usados = decide(mao, supoe, random.Random(2026))
        print(f"  {supoe.__name__:<9}{chance(mao, supoe, random.Random(2026)):>6.1%}   "
              f"{'paga' if paga else 'corre'}, e bastavam {usados} mundos")
    print("\nduas mil mãos: fichas do robô a cada cem")
    print(f"{'o robô supõe':<14}{'Carla firme':>12}{'Carla solta':>12}")
    for supoe in (None, qualquer, firme, solta):
        saldos = [noite(carla, supoe, 2000, 2026)["saldo"] / 20 for carla in (firme, solta)]
        print(f"{supoe.__name__ if supoe else 'corre sempre':<14}{saldos[0]:>12.1f}{saldos[1]:>12.1f}")


if __name__ == "__main__":
    main()
