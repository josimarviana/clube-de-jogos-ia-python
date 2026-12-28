import random
import statistics

import pytest

from laboratorio.amostra import (
    cobertura, erro_padrao, intervalo, quantas_partidas, reamostra, teto_do_nunca_visto,
)
from laboratorio.medidas import media, mediana
from laboratorio.partidas import uma_partida
from laboratorio.torneio import do_sabado, rodadas, vencedor

MURAL = [61, 48, 55, 72, 66, 51, 58, 63, 69, 47, 54, 70, 59, 62, 57, 65, 52]


# ---- os dados do sábado
def test_cinco_rodadas_de_oito_mesas():
    assert [len(r) for r in rodadas()] == [8] * 5
    assert len(do_sabado()) == 40


def test_a_mais_longa_e_a_da_mesa_oito_na_terceira_rodada():
    assert max(do_sabado()) == 79 == rodadas()[2][7]
    assert do_sabado().count(79) == 1


def test_o_sabado_passou_dos_180_minutos_da_simulacao():
    assert sum(max(r) for r in rodadas()) * 0.5 == 183.5


def test_as_brancas_venceram_vinte_e_uma():
    assert [vencedor(n) for n in do_sabado()].count("brancas") == 21


# ---- casos normais
def test_o_intervalo_do_mural():
    assert erro_padrao(MURAL) == pytest.approx(1.845, abs=0.001)
    baixo, alto = intervalo(MURAL)
    assert baixo == pytest.approx(55.66, abs=0.01)
    assert alto == pytest.approx(63.04, abs=0.01)


def test_o_erro_padrao_e_o_desvio_das_medias():
    """A fórmula usa uma amostra só. Aqui tiramos duas mil e medimos."""
    rng = random.Random(2026)
    populacao = [uma_partida("damas", semente)["lances"] for semente in range(1, 501)]
    medias = [media(rng.choices(populacao, k=25)) for _ in range(2_000)]
    assert statistics.stdev(medias) == pytest.approx(statistics.stdev(populacao) / 5, rel=0.08)


def test_quatro_vezes_mais_partidas_metade_da_margem():
    assert quantas_partidas(7.6, 1) == 232
    assert quantas_partidas(8, 1) == 4 * quantas_partidas(8, 2) == 256


def test_sorteando_da_perto_da_conta():
    conta = intervalo(MURAL)
    sorteio = reamostra(MURAL, 4_000, random.Random(2026))
    assert sorteio[0] == pytest.approx(conta[0], abs=0.6)
    assert sorteio[1] == pytest.approx(conta[1], abs=0.6)


def test_quase_todos_os_intervalos_acertam_e_nem_todos():
    rng = random.Random(2026)
    populacao = [rng.gauss(50, 10) for _ in range(5_000)]
    assert 0.92 < cobertura(populacao, 40, 1_500, rng) < 0.97


# ---- o que o sorteio não vê
def test_o_sorteio_nunca_passa_da_maior_partida_da_amostra():
    baixo, alto = reamostra(MURAL, 1_000, random.Random(2026), medida=max)
    assert alto == 72 < max(do_sabado())


def test_o_intervalo_e_da_media_e_nao_das_partidas():
    baixo, alto = intervalo(MURAL)
    dentro = [n for n in MURAL if baixo <= n <= alto]
    assert len(dentro) == 6


def test_nunca_visto_nao_e_impossivel():
    assert teto_do_nunca_visto(17) == pytest.approx(0.1616, abs=0.0001)
    assert (1 - teto_do_nunca_visto(17)) ** 17 == pytest.approx(0.05)


# ---- limites
def test_amostra_sem_variacao_tem_intervalo_sem_largura():
    assert intervalo([50, 50, 50]) == (50, 50)


def test_mais_confianca_intervalo_mais_largo():
    estreito, largo = intervalo(MURAL, 1), intervalo(MURAL, 3)
    assert largo[0] < estreito[0] < estreito[1] < largo[1]


def test_outra_medida_no_mesmo_sorteio():
    baixo, alto = reamostra(MURAL, 1_000, random.Random(2026), medida=mediana)
    assert baixo <= mediana(MURAL) <= alto


def test_a_mesma_semente_da_o_mesmo_intervalo():
    assert reamostra(MURAL, 200, random.Random(7)) == reamostra(MURAL, 200, random.Random(7))


# ---- entradas inválidas
def test_uma_partida_so_nao_tem_erro_padrao():
    with pytest.raises(ValueError):
        erro_padrao([79])


def test_entradas_que_nao_fazem_sentido():
    with pytest.raises(ValueError):
        quantas_partidas(7.6, 0)
    with pytest.raises(ValueError):
        teto_do_nunca_visto(0)
    with pytest.raises(ValueError):
        reamostra(MURAL, 10, random.Random(1))
