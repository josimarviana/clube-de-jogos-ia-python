import random
from collections import Counter

import pytest

from laboratorio.escondidas import (
    FORCA, LIMITE, chance, chance_contando, decide, firme, ganho, mundos, noite, nota, qualquer, solta,
)

DAMAS = "Q♣ Q♥ K♣ 9♠ 5♦".split()
DEZ = "T♣ T♥ K♣ 9♠ 5♦".split()


def n(mao: str) -> tuple:
    return nota(mao.split())


# ---- a força da mão
def test_da_mais_fraca_para_a_mais_forte():
    maos = [
        "Q♣ J♥ 9♠ 5♦ 2♣", "A♣ J♥ 9♠ 5♦ 2♣",                      # nada
        "2♣ 2♥ A♠ K♦ Q♣", "3♣ 3♥ 4♠ 5♦ 6♣", "3♣ 3♥ 7♠ 5♦ 4♣",    # par: o valor dele, e depois as soltas
        "4♣ 4♥ 5♠ 5♦ 2♣", "4♣ 4♥ 5♠ 5♦ 3♣",                      # dois pares
        "2♣ 2♥ 2♠ A♦ K♣",                                        # trinca
        "A♣ 2♥ 3♠ 4♦ 5♣", "2♣ 3♥ 4♠ 5♦ 6♣", "T♣ J♥ Q♠ K♦ A♣",    # sequência: o ás nas duas pontas
        "2♣ 3♣ 4♣ 5♣ 7♣",                                        # flush
        "2♣ 2♥ 2♠ 3♦ 3♣",                                        # full house
        "2♣ 2♥ 2♠ 2♦ 3♣",                                        # quadra
        "A♣ 2♣ 3♣ 4♣ 5♣", "2♣ 3♣ 4♣ 5♣ 6♣",                      # straight flush
    ]
    notas = [n(mao) for mao in maos]
    assert notas == sorted(notas) and len(set(notas)) == len(notas)


def test_o_naipe_nao_desempata_e_a_ordem_nao_importa():
    assert n("Q♣ Q♥ K♣ 9♠ 5♦") == n("5♠ K♦ Q♠ 9♥ Q♦")


# ---- com que mão ela aposta
@pytest.mark.parametrize("mao, na_firme, na_solta", [
    ("J♣ J♥ 4♠ 3♦ 2♣", True, True),            # o menor par que serve
    ("T♣ T♥ A♠ K♦ Q♣", False, False),          # o maior que não serve
    ("2♣ 2♥ 3♠ 3♦ 4♣", True, True),
    ("Q♣ J♥ 9♠ 5♦ 2♣", False, True),           # nada, com dama: blefe
    ("K♣ J♥ 9♠ 5♦ 2♣", False, False),          # nada, com rei: mostra
])
def test_a_regra_de_cada_carla(mao, na_firme, na_solta):
    assert (firme(n(mao)), solta(n(mao))) == (na_firme, na_solta) and qualquer(n(mao))


# ---- os mundos
@pytest.mark.parametrize("supoe", [firme, solta])
def test_todo_mundo_combina_com_o_que_ela_fez(supoe):
    dela = mundos(DAMAS, supoe, random.Random(1))
    assert all(supoe(next(dela)) for _ in range(300))


def test_as_minhas_cartas_nao_aparecem_com_ela():
    """Com três ases na minha mão, ela não tem par de ases."""
    dela = mundos("A♣ A♥ A♠ 9♠ 5♦".split(), qualquer, random.Random(1))
    assert not any(outra[:2] == (FORCA["par"], 12) for outra, _ in zip(dela, range(4000)))


def test_os_mundos_vem_na_proporcao_certa():
    """Depois da aposta da firme, um par (de valete a ás) está em 58,1% dos mundos."""
    dela = mundos(DAMAS, firme, random.Random(2026))
    saiu = Counter(next(dela)[0] for _ in range(4000))
    assert saiu[FORCA["nada"]] == 0
    assert saiu[FORCA["par"]] / 4000 == pytest.approx(0.581, abs=0.025)


# ---- a chance (os gabaritos vêm da contagem das 1.533.939 mãos)
@pytest.mark.parametrize("mao, supoe, certo", [
    (DAMAS, qualquer, 0.8599), (DAMAS, firme, 0.2399), (DAMAS, solta, 0.6169),
    (DEZ, qualquer, 0.7819), (DEZ, solta, 0.4577),
])
def test_o_sorteio_chega_perto_da_conta(mao, supoe, certo):
    assert chance(mao, supoe, random.Random(2026), 4000) == pytest.approx(certo, abs=0.025)


def test_com_par_de_dez_nenhum_mundo_serve():
    assert chance(DEZ, firme, random.Random(1)) == 0


def test_a_conta_inteira():
    assert chance_contando(DAMAS, firme) == pytest.approx(0.2399, abs=0.0001)


def test_empate_vale_meio():
    assert ganho(n("A♣ A♥ K♠ 9♦ 5♣"), n("A♠ A♦ K♣ 9♥ 5♠")) == 0.5
    assert ganho(n("A♣ A♥ K♠ 9♦ 5♣"), n("A♠ A♦ K♣ 9♥ 4♠")) == 1


def test_a_maior_mao_ganha_em_todos_os_mundos():
    assert chance("T♣ J♣ Q♣ K♣ A♣".split(), qualquer, random.Random(1), 60) == 1


def test_a_mesma_semente_da_a_mesma_chance():
    assert chance(DAMAS, solta, random.Random(7), 200) == chance(DAMAS, solta, random.Random(7), 200)


# ---- decidir e parar
def test_a_mesma_mao_e_tres_suposicoes():
    pagas = [decide(DAMAS, supoe, random.Random(2026))[0] for supoe in (qualquer, firme, solta)]
    assert pagas == [True, False, True] and LIMITE == pytest.approx(1 / 3)


def test_decisao_facil_para_logo_e_dificil_vai_ate_o_teto():
    reis = "K♣ K♥ Q♣ 9♠ 5♦".split()                                     # 35,4%: dois pontos do limite
    assert decide(DEZ, firme, random.Random(1)) == (False, 50)
    assert decide(reis, firme, random.Random(1), teto=300)[1] == 300


def test_o_teto_nao_precisa_ser_multiplo_do_lote():
    assert decide("K♣ K♥ Q♣ 9♠ 5♦".split(), firme, random.Random(1), teto=70)[1] == 70


def test_parar_cedo_quase_nunca_muda_a_decisao():
    sorteio, iguais, usados = random.Random(3), 0, 0
    for k in range(60):
        cartas = [v + naipe for v in "23456789TJQKA" for naipe in "♣♥♠♦"]
        mao = sorteio.sample(cartas, 5)
        paga, usou = decide(mao, solta, random.Random(k))
        iguais += paga == (chance(mao, solta, random.Random(1000 + k), 1000) > LIMITE)
        usados += usou
    assert iguais >= 57 and usados < 60 * 400


# ---- a noite inteira
def test_supor_a_carla_certa_vale_mais():
    for carla, outra in ((firme, solta), (solta, firme)):
        certo, errado = (noite(carla, supoe, 600, 2026)["saldo"] for supoe in (carla, outra))
        assert certo > errado + 60


def test_quem_so_corre_perde_a_entrada_em_toda_aposta():
    conta = noite(solta, None, 500, 1)
    assert conta["pagou"] == conta["mundos"] == 0
    sempre = noite(qualquer, None, 500, 1)                              # ela aposta em todas
    assert sempre["apostas"] == 500 and sempre["saldo"] == -500


def test_sem_aposta_ganha_a_melhor_mao():
    """Ninguém escolhe nada: em média, zero."""
    conta = noite(lambda dela: False, None, 4000, 1)
    assert conta["apostas"] == 0 and abs(conta["saldo"]) < 4 * 4000 ** 0.5
    assert {noite(lambda dela: False, None, 1, k)["saldo"] for k in range(30)} <= {-1, 0, 1}


def test_a_noite_paga_o_que_deve():
    """Quem paga tudo ganha ou perde 3 por mão; os empates não mexem no saldo."""
    conta = noite(qualquer, qualquer, 300, 1)
    assert conta["apostas"] == 300 and 0 < conta["ganhou"] < conta["pagou"] < 300
    assert conta["saldo"] == 3 * conta["ganhou"] - 3 * (conta["pagou"] - conta["ganhou"]) - (300 - conta["pagou"])


def test_a_noite_se_repete():
    assert noite(firme, firme, 100, 5) == noite(firme, firme, 100, 5)
    assert noite(firme, firme, 100, 5) != noite(firme, firme, 100, 1005)


# ---- entradas inválidas
def test_mao_de_outro_tamanho():
    with pytest.raises(ValueError, match="cinco cartas"):
        nota("Q♣ Q♥ K♣ 9♠".split())


def test_suposicao_que_nenhuma_mao_atende():
    with pytest.raises(ValueError, match="nenhuma mão combina"):
        next(mundos(DAMAS, lambda dela: False, random.Random(1)))


@pytest.mark.parametrize("chamada", [
    lambda: chance(DAMAS, firme, random.Random(1), 0),
    lambda: decide(DAMAS, firme, random.Random(1), teto=0),
    lambda: decide(DAMAS, firme, random.Random(1), lote=0),
])
def test_sem_mundos_nao_ha_resposta(chamada):
    with pytest.raises(ValueError, match="ao menos"):
        chamada()
