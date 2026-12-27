import random
from math import sqrt

import pytest

from laboratorio.poquer import (
    QUANTAS, TODAS, baralho, chance_de_pelo_menos, chance_exata, confere, do_salao, nome_da_mao, normal_ate, simula,
    trinca_de,
)

P = QUANTAS["trinca"] / TODAS


# ---- a conta das mãos
def test_os_tipos_somam_todas_as_maos():
    assert TODAS == 2_598_960
    assert sum(QUANTAS.values()) == TODAS
    assert QUANTAS["trinca"] == 54_912 and QUANTAS["straight flush"] == 40


@pytest.mark.parametrize("mao, nome", [
    ("8♣ 8♥ 8♠ K♦ 3♣", "trinca"),
    ("8♣ 8♥ 8♠ K♦ K♣", "full house"),
    ("8♣ 8♥ 8♠ 8♦ K♣", "quadra"),
    ("8♣ 8♥ K♠ K♦ 3♣", "dois pares"),
    ("8♣ 8♥ 5♠ K♦ 3♣", "par"),
    ("6♠ T♥ 8♠ 7♠ 9♠", "sequência"),
    ("6♠ T♠ 8♠ 7♠ 9♠", "straight flush"),
    ("6♠ T♠ 8♠ 7♠ K♠", "flush"),
    ("6♠ T♥ 8♠ 7♠ K♠", "nada"),
])
def test_o_nome_de_cada_mao(mao, nome):
    assert nome_da_mao(mao.split()) == nome


def test_o_as_vale_nas_duas_pontas_e_nao_no_meio():
    assert nome_da_mao("A♠ 2♥ 3♠ 4♦ 5♠".split()) == "sequência"
    assert nome_da_mao("T♠ J♥ Q♠ K♦ A♠".split()) == "sequência"
    assert nome_da_mao("Q♠ K♥ A♠ 2♦ 3♠".split()) == "nada"


def test_a_trinca_diz_de_que_e():
    assert trinca_de("8♣ K♥ 8♠ 8♦ 3♣".split()) == "8"
    assert trinca_de("8♣ K♥ 8♠ 8♦ K♣".split()) is None      # full house
    assert trinca_de("8♣ 8♥ 8♠ 8♦ K♣".split()) is None      # quadra


# ---- o sorteio
def test_cem_mil_maos_ficam_perto_da_conta():
    mil = 100_000
    saiu = simula(mil, random.Random(2026))
    assert sum(saiu.values()) == mil
    for nome, n in QUANTAS.items():
        p = n / TODAS
        assert abs(saiu[nome] - mil * p) <= 4 * sqrt(mil * p * (1 - p)), nome


def test_a_mesma_semente_da_as_mesmas_maos():
    assert simula(500, random.Random(7)) == simula(500, random.Random(7))


# ---- quantas vezes em quarenta mãos
def test_quarenta_maos():
    assert chance_exata(0, 40, P) == pytest.approx(0.426, abs=0.001)
    assert chance_de_pelo_menos(4, 40, P) == pytest.approx(0.0099, abs=0.0001)
    assert sum(chance_exata(k, 40, P) for k in range(41)) == pytest.approx(1)


def test_os_dois_extremos():
    assert chance_exata(0, 40, 0) == 1 and chance_exata(40, 40, 1) == 1
    assert chance_de_pelo_menos(0, 40, P) == 1
    assert chance_exata(41, 40, P) == 0                     # mais trincas do que mãos


# ---- a curva normal
def test_um_dois_e_tres_desvios():
    for desvios, parte in ((1, 0.683), (2, 0.954), (3, 0.997)):
        assert normal_ate(desvios, 0, 1) - normal_ate(-desvios, 0, 1) == pytest.approx(parte, abs=0.001)
    assert normal_ate(48.8, 48.8, 11.2) == 0.5


@pytest.mark.parametrize("maos, limite, vezes", [(40, 4, 5.66), (4_000, 100, 1.05)])
def test_a_normal_so_serve_com_muitas_maos(maos, limite, vezes):
    media, desvio = maos * P, sqrt(maos * P * (1 - P))
    curva = 1 - normal_ate(limite - 0.5, media, desvio)
    assert chance_de_pelo_menos(limite, maos, P) / curva == pytest.approx(vezes, rel=0.05)


def test_com_dez_mil_maos_a_conta_exata_nao_cabe_e_a_curva_responde():
    with pytest.raises(OverflowError):
        chance_exata(211, 10_000, P)
    assert 1 - normal_ate(239.5, 10_000 * P, sqrt(10_000 * P * (1 - P))) == pytest.approx(0.025, abs=0.001)


# ---- o baralho do salão
def test_cinquenta_e_duas_cartas_nao_bastam():
    assert len(do_salao()) == len(baralho()) == 52
    assert confere(baralho()) == ([], [])
    faltam, sobram = confere(do_salao())
    assert faltam == ["2♠", "2♣", "2♥", "2♦"] and sobram == ["8♠", "8♣", "8♥", "8♦"]


def test_no_salao_existe_mao_impossivel():
    assert nome_da_mao("8♣ 8♥ 8♠ 8♦ 8♣".split()) == "cinco iguais"
    assert "cinco iguais" not in QUANTAS


def test_no_salao_sai_mais_trinca():
    maos = 20_000
    certo, salao = (simula(maos, random.Random(2026), c)["trinca"] for c in (baralho(), do_salao()))
    assert salao > 1.5 * certo


# ---- entradas inválidas
@pytest.mark.parametrize("mao", ["", "8♣ 8♥ 8♠ K♦", "8♣ 8♥ 8♠ K♦ 3♣ 4♣"])
def test_mao_de_outro_tamanho(mao):
    with pytest.raises(ValueError, match="cinco cartas"):
        nome_da_mao(mao.split())


def test_chance_e_desvio_impossiveis():
    with pytest.raises(ValueError):
        chance_exata(1, 40, 1.5)
    with pytest.raises(ValueError):
        normal_ate(1, 0, 0)
