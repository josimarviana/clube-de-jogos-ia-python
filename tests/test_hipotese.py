import random

import pytest

from laboratorio.hipotese import (
    melhor_trio, pela_curva, poder, por_mesa, por_sorteio, quantas_para_duvidar, sorte_do_trio, valor_p,
)
from laboratorio.partidas import uma_partida


# ---- casos normais
def test_o_valor_p_do_clube():
    assert valor_p(32, 60) == pytest.approx(0.6989, abs=0.0001)


def test_contando_na_mao():
    """Quatro moedas: 16 caminhos. Com três caras ou mais, ou uma ou menos, são 10."""
    assert valor_p(3, 4) == 10 / 16
    assert valor_p(4, 4) == 2 / 16


def test_o_sorteio_chega_perto_da_conta():
    for vitorias in (32, 36, 39):
        assert por_sorteio(vitorias, 60, 10_000, random.Random(2026)) == pytest.approx(valor_p(vitorias, 60), abs=0.015)


def test_a_curva_chega_perto_da_conta():
    for vitorias, partidas in ((32, 60), (38, 60), (4_921, 9_997)):
        assert pela_curva(vitorias, partidas) == pytest.approx(valor_p(vitorias, partidas), abs=0.001)


def test_as_dez_mil_ao_acaso_ainda_combinam_com_a_moeda():
    assert valor_p(4_921, 4_921 + 5_076) == pytest.approx(0.1235, abs=0.0001)


def test_com_cem_mil_ja_nao_combinam():
    assert pela_curva(48_954, 48_954 + 51_021) < 1e-9


def test_a_moeda_justa_e_acusada_em_ate_cinco_por_cento():
    rng = random.Random(2026)
    corte = quantas_para_duvidar(60)
    acusadas = sum(abs(sum(rng.random() < 0.5 for _ in range(60)) - 30) >= corte - 30 for _ in range(10_000))
    assert 0.02 < acusadas / 10_000 < 0.05


def test_o_poder_e_a_frequencia_com_que_o_teste_percebe():
    """A conta de um lado, e do outro duas mil temporadas com moeda viciada."""
    rng, corte = random.Random(2026), quantas_para_duvidar(200)
    viu = sum(not 200 - corte < sum(rng.random() < 0.6 for _ in range(200)) < corte for _ in range(2_000))
    assert viu / 2_000 == pytest.approx(poder(0.6, 200), abs=0.03)


def test_as_tres_mesas_do_bruno():
    assert por_mesa() == [1, 4, 4, 2, 3, 4, 1, 2]
    assert melhor_trio(por_mesa()) == ((2, 3, 6), 12)
    assert valor_p(12, 15) == pytest.approx(0.035, abs=0.001)


def test_escolher_depois_facilita_a_sorte():
    """Três mesas escolhidas antes dariam 12 ou mais em menos de 2% dos sábados."""
    assert sorte_do_trio(12, 2_000, random.Random(2026)) > 0.2


# ---- limites
def test_a_metade_nao_surpreende_ninguem():
    assert valor_p(30, 60) == pela_curva(30, 60) == 1
    assert por_sorteio(30, 60, 50, random.Random(1)) == 1


def test_os_dois_lados_valem_o_mesmo():
    assert valor_p(32, 60) == valor_p(28, 60)
    assert pela_curva(4_921, 9_997) == pela_curva(5_076, 9_997)


def test_quantidade_impar_nao_passa_de_um():
    assert valor_p(1, 3) == valor_p(2, 3) == 1


def test_trinta_e_oito_ainda_nao_e_trinta_e_nove_ja_e():
    assert quantas_para_duvidar(60) == 39
    assert valor_p(38, 60) > 0.05 > valor_p(39, 60)


def test_sem_vantagem_o_poder_e_so_alarme_falso():
    """As duas pontas contam: com a moeda justa, é a chance de 39 ou mais e de 21 ou menos."""
    assert poder(0.5, 60) == pytest.approx(valor_p(39, 60), abs=0.001)


def test_mais_partidas_mais_poder():
    assert poder(0.53, 60) < 0.05 < poder(0.53, 500) < poder(0.53, 2_200)
    assert poder(0.53, 2_200) == pytest.approx(0.8, abs=0.01)


def test_as_partidas_novas_sao_as_da_aula_1():
    """A semente refaz: as três primeiras das cem mil são as da tabela da Ana."""
    assert [uma_partida("damas", 2026 + n)["vencedor"] for n in range(1, 4)] == ["brancas", "pretas", "brancas"]


# ---- casos inválidos
def test_vitorias_demais_ou_de_menos():
    for conta in (valor_p, pela_curva):
        for vitorias, partidas in ((61, 60), (-1, 60), (0, 0)):
            with pytest.raises(ValueError):
                conta(vitorias, partidas)


def test_poucas_partidas_nunca_bastam():
    with pytest.raises(ValueError):
        quantas_para_duvidar(5)


def test_chance_fora_do_lugar():
    with pytest.raises(ValueError):
        poder(1, 60)
