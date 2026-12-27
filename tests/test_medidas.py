import random
import statistics

import pandas as pd
import pytest

from laboratorio.medidas import desvio_padrao, media, mediana, rodada, suspeitos, torneios
from laboratorio.partidas import uma_partida

MURAL = [61, 48, 55, 72, 66, 51, 58, 63, 69, 47, 54, 70, 59, 62, 57, 65, 52]


# ---- casos normais
def test_o_mural_em_tres_numeros():
    assert media(MURAL) == pytest.approx(59.35, abs=0.01)
    assert mediana(MURAL) == 59
    assert desvio_padrao(MURAL) == pytest.approx(7.61, abs=0.01)


def test_um_zero_a_mais_leva_a_media_e_nao_leva_a_mediana():
    digitado = [610] + MURAL[1:]
    assert media(digitado) == pytest.approx(91.65, abs=0.01)
    assert mediana(digitado) == 59
    assert suspeitos(digitado) == [610]


def test_a_nossa_conta_e_a_do_pandas_e_a_da_biblioteca_padrao():
    lances = [uma_partida("damas", semente)["lances"] for semente in range(1, 101)]
    serie = pd.Series(lances)
    assert media(lances) == pytest.approx(serie.mean())
    assert media(lances) == pytest.approx(statistics.mean(lances))
    assert mediana(lances) == serie.median() == statistics.median(lances)
    assert desvio_padrao(lances) == pytest.approx(serie.std())
    assert desvio_padrao(lances) == pytest.approx(statistics.stdev(lances))


def test_mesma_media_e_variacao_diferente():
    parecidas, espalhadas = [49, 50, 51], [20, 50, 80]
    assert media(parecidas) == media(espalhadas) == 50
    assert desvio_padrao(parecidas) == 1
    assert desvio_padrao(espalhadas) == 30


def test_a_rodada_espera_a_partida_mais_longa():
    # o mesmo sorteio, refeito à mão, com sementes em que cada mesa é a última a acabar
    for semente in range(50):
        sorteio = random.Random(semente)
        mesas = [sorteio.choice(MURAL) for _ in range(8)]
        assert rodada(MURAL, 8, random.Random(semente)) == max(mesas)


def test_quem_varia_mais_faz_a_rodada_esperar_mais():
    curto, longo = [48, 49, 50, 51, 52], [20, 35, 50, 65, 80]
    assert media(torneios(longo, 500, random.Random(1))) > 1.4 * media(torneios(curto, 500, random.Random(1)))


def test_o_torneio_soma_as_rodadas_em_minutos():
    assert torneios([60], 3, random.Random(1), mesas=8, rodadas=5) == [150, 150, 150]


# ---- limites
def test_quantidade_par_tem_dois_valores_no_meio():
    assert mediana([10, 40, 20, 30]) == 25


def test_um_valor_so():
    assert media([44]) == mediana([44]) == 44


def test_todos_iguais_nao_variam():
    assert desvio_padrao([50] * 6) == 0
    assert suspeitos([50] * 6) == []


def test_a_ordem_nao_muda_nada_e_a_lista_volta_inteira():
    lances = [61, 48, 55]
    assert mediana(lances) == mediana([48, 55, 61])
    assert lances == [61, 48, 55]


def test_com_uma_mesa_a_rodada_e_uma_partida():
    assert rodada([44], 1, random.Random(1)) == 44


def test_o_suspeito_tambem_pode_ser_curto():
    assert suspeitos([1, 50, 51, 52, 53, 54]) == [1]


def test_na_divisa_ainda_nao_e_suspeito():
    # quartis 54 e 66: a folga é 18, e a divisa é 84
    assert suspeitos(MURAL + [84]) == []
    assert suspeitos(MURAL + [85]) == [85]


# ---- casos inválidos
@pytest.mark.parametrize("conta", [media, mediana, desvio_padrao, suspeitos])
def test_sem_valores_nao_ha_resumo(conta):
    with pytest.raises(ValueError):
        conta([])


def test_um_valor_nao_tem_variacao():
    with pytest.raises(ValueError, match="dois"):
        desvio_padrao([44])


def test_com_tres_valores_nao_ha_quartos():
    with pytest.raises(ValueError, match="quatro"):
        suspeitos([1, 50, 51])


def test_rodada_sem_mesa():
    with pytest.raises(ValueError, match="mesa"):
        rodada(MURAL, 0, random.Random(1))
