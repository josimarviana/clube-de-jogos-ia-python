import matplotlib.pyplot as plt
import pandas as pd
import pytest

from laboratorio.graficos import ao_acaso, barras, faixas, histograma, pecas_no_fim, pontos, quantas_vezes
from laboratorio.partidas import uma_partida


@pytest.fixture
def ax():
    fig, ax = plt.subplots()
    yield ax
    plt.close(fig)


VITORIAS = pd.Series({"pretas": 5077, "brancas": 4921, "empate": 3})


# ---- casos normais
def test_a_barra_do_bruno_parecia_oito_vezes_maior():
    assert quantas_vezes(5077, 4921, base=4900) == pytest.approx(8.43, abs=0.01)
    assert quantas_vezes(5077, 4921) == pytest.approx(1.03, abs=0.01)


def test_as_barras_comecam_no_zero_e_tem_a_altura_dos_numeros(ax):
    barras(ax, VITORIAS)
    assert ax.get_ylim()[0] == 0
    assert [barra.get_height() for barra in ax.patches] == [5077, 4921, 3]
    assert [barra.get_y() for barra in ax.patches] == [0, 0, 0]


def test_o_histograma_nao_perde_ninguem(ax):
    assert sum(histograma(ax, [22, 40, 41, 41, 60, 103], 5)) == 6


def test_quem_faz_o_ultimo_lance_vence():
    # as brancas começam: lance ímpar é delas, lance par é das pretas
    partidas = [uma_partida("damas", semente) for semente in range(1, 201)]
    for p in partidas:
        if p["vencedor"] != "empate":
            assert p["vencedor"] == ("brancas" if p["lances"] % 2 else "pretas")


def test_a_semente_refaz_a_partida():
    assert pecas_no_fim(2027) == pecas_no_fim(2027)
    assert all(1 <= pecas_no_fim(semente) <= 24 for semente in range(20))


def test_o_mural_fica_fora_do_acaso():
    t = pd.DataFrame({"jogo": ["damas", "damas", "21"], "arquivo": ["ana", "mural", "bruno"]})
    assert ao_acaso(t, "damas")["arquivo"].tolist() == ["ana"]


# ---- limites
@pytest.mark.parametrize("largura", [1, 2, 5, 20])
def test_toda_faixa_tem_os_mesmos_inteiros_e_cobre_as_pontas(largura):
    limites = faixas([22, 103], largura)
    assert {b - a for a, b in zip(limites, limites[1:])} == {largura}
    assert limites[0] < 22 and limites[-1] > 103


def test_histograma_de_um_valor_so(ax):
    assert sum(histograma(ax, [7, 7, 7], 5)) == 3


def test_o_tremor_nao_tira_o_ponto_do_lugar(ax):
    pontos(ax, [40, 40, 41], [5, 5, 6], tremor=0.3)
    desenhados = ax.collections[0].get_offsets()
    assert [(round(x), round(y)) for x, y in desenhados] == [(40, 5), (40, 5), (41, 6)]


# ---- inválidos
@pytest.mark.parametrize("base", [4921, 5000])
def test_base_que_engole_uma_barra(base):
    with pytest.raises(ValueError, match="abaixo"):
        quantas_vezes(5077, 4921, base)


@pytest.mark.parametrize("largura", [0, -2, 1.5])
def test_largura_que_nao_serve(largura):
    with pytest.raises(ValueError, match="largura"):
        faixas([22, 103], largura)


def test_tremor_grande_demais(ax):
    with pytest.raises(ValueError, match="tremor"):
        pontos(ax, [1], [1], tremor=0.5)
