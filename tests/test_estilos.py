import random
from math import dist

import pytest

from laboratorio.estilos import (ATRIBUTOS, centro, embaralha, k_medias, mais_perto, media, mesmos_pares, metades, palpites,
                                 pontos, sem_grupos, silhueta, silhuetas, soma, uma_vez)
from laboratorio.mesa import caderno, fichas, robos_novos, tabela

LINHA = [(2.0,), (3.0,), (4.0,), (10.0,), (11.0,), (12.0,)]
CANTOS = [(x + dx, y + dy) for x, y in ((0, 0), (10, 0), (0, 10)) for dx in (0, 1) for dy in (0, 1)]


@pytest.fixture(scope="module")
def maos():
    return caderno(fichas())


@pytest.fixture(scope="module")
def robos(maos):
    return tabela(maos)


@pytest.fixture(scope="module")
def dados(robos):
    return pontos(robos)


@pytest.fixture(scope="module")
def grupos(dados):
    return k_medias(dados, 3)[1]


def test_o_centro_e_a_media():
    assert media([(0, 2), (4, 4)]) == (2, 3)


def test_o_centro_mais_perto():
    assert mais_perto((1, 1), [(9, 9), (0, 0)]) == 1
    assert mais_perto((1,), [(0,), (2,)]) == 0


def test_a_soma_e_dos_quadrados():
    assert soma([(0,), (3,), (10,)], [0, 0, 1], [(1,), (9,)]) == 1 + 4 + 1


def test_dois_grupos_na_linha():
    total, grupos, centros = k_medias(LINHA, 2)
    assert total == pytest.approx(4)
    assert grupos == [0, 0, 0, 1, 1, 1] and centros == [(3,), (11,)]


def test_tres_cantos():
    total, grupos, _ = k_medias(CANTOS, 3)
    assert total == pytest.approx(3 * 4 * 0.5)
    assert [len(set(grupos[i:i + 4])) for i in (0, 4, 8)] == [1, 1, 1] and len(set(grupos)) == 3


def test_os_grupos_saem_do_maior_para_o_menor():
    _, grupos, centros = k_medias([(0.0,), (20.0,), (21.0,), (22.0,)], 2)
    assert grupos == [1, 0, 0, 0] and centros == [(21,), (0,)]


def test_cada_um_esta_com_o_centro_mais_perto_e_cada_centro_e_a_media(dados):
    for k in (2, 3, 5):
        total, grupos, centros = k_medias(dados, k)
        assert all(mais_perto(p, centros) == g for p, g in zip(dados, grupos))
        for c in range(k):
            assert centros[c] == pytest.approx(media([p for p, g in zip(dados, grupos) if g == c]))
        assert total == pytest.approx(soma(dados, grupos, centros))


def test_uma_rodada_pode_parar_num_lugar_ruim(dados):
    rng = random.Random(2026)
    somas = [uma_vez(dados, 3, rng)[0] for _ in range(100)]
    assert max(somas) > 2 * min(somas)


def test_as_tentativas_ficam_com_a_menor(dados):
    uma, vinte = (k_medias(dados, 4, tentativas=t)[0] for t in (1, 20))
    rng = random.Random(2026)
    assert vinte == min(uma_vez(dados, 4, rng)[0] for _ in range(20)) < uma


def test_a_semente_muda_os_comecos(dados):
    somas = {round(k_medias(dados, 4, tentativas=1, semente=s)[0], 6) for s in range(10)}
    assert len(somas) > 1 and k_medias(dados, 4, 1, semente=3) == k_medias(dados, 4, 1, semente=3)


def test_um_grupo_so_tem_o_centro_no_meio(dados):
    total, grupos, centros = k_medias(dados, 1)
    assert total == pytest.approx(60 * 3) and set(grupos) == {0}
    assert centros[0] == pytest.approx((0, 0, 0), abs=1e-9)


def test_um_grupo_por_ponto_zera_a_soma():
    assert k_medias(LINHA, 6)[0] == 0


@pytest.mark.parametrize("k", [0, -1, 7])
def test_numero_de_grupos_impossivel(k):
    with pytest.raises(ValueError, match="número de grupos"):
        k_medias(LINHA, k)


def test_pontos_repetidos_contam_uma_vez_so():
    with pytest.raises(ValueError):
        k_medias([(1.0,)] * 5, 2)


def test_sem_tentativas():
    with pytest.raises(ValueError):
        k_medias(LINHA, 2, tentativas=0)


class Sorteio:
    """Um sorteio combinado: começa sempre com os centros dados."""

    def __init__(self, centros):
        self.centros = centros

    def sample(self, dados, k):
        return list(self.centros)


def test_um_grupo_vazio_nao_quebra():
    total, grupos, centros = uma_vez(LINHA, 3, Sorteio([(3.0,), (3.0,), (11.0,)]))
    assert set(grupos) == {0, 2} and centros[1] == (3.0,) and total == pytest.approx(4)


def test_o_caminho_do_exercicio():
    assert uma_vez(LINHA, 2, Sorteio([(2.0,), (3.0,)]))[1:] == ([0, 0, 0, 1, 1, 1], [(3,), (11,)])


def test_a_silhueta_na_conta():
    notas = silhuetas(LINHA, [0, 0, 0, 1, 1, 1])
    assert notas[2] == pytest.approx((7 - 1.5) / 7)
    assert notas[0] == pytest.approx((9 - 1.5) / 9)
    assert silhueta(LINHA, [0, 0, 0, 1, 1, 1]) == pytest.approx(sum(notas) / 6)


def test_no_grupo_errado_a_silhueta_e_negativa():
    assert silhuetas(LINHA, [0, 0, 1, 1, 1, 1])[2] < 0


def test_a_silhueta_olha_o_vizinho_mais_proximo():
    notas = silhuetas([(0.0,), (1.0,), (5.0,), (6.0,), (100.0,), (101.0,)], [0, 0, 1, 1, 2, 2])
    assert notas[0] == pytest.approx((5.5 - 1) / 5.5)


def test_sozinho_no_grupo_vale_zero():
    assert silhuetas([(0.0,), (5.0,), (6.0,)], [0, 1, 1])[0] == 0


def test_todos_no_mesmo_lugar():
    assert silhuetas([(1.0,)] * 4, [0, 0, 1, 1]) == [0, 0, 0, 0]


def test_a_silhueta_precisa_de_dois_grupos():
    with pytest.raises(ValueError):
        silhuetas(LINHA, [0] * 6)


def test_embaralhar_guarda_os_numeros_e_desfaz_os_jeitos(dados):
    falsos = embaralha(dados, random.Random(1))
    assert falsos != dados and len(falsos) == len(dados)
    for coluna, falsa in zip(zip(*dados), zip(*falsos)):
        assert coluna != falsa and sorted(coluna) == sorted(falsa)


def test_embaralhados_os_grupos_somem(dados, grupos):
    falsas = sem_grupos(dados, 3, 30)
    assert falsas == sorted(falsas) and len(falsas) == 30
    assert falsas[-1] < 0.45 < 0.6 < silhueta(dados, grupos)


def test_a_mesma_divisao_com_outros_numeros():
    assert mesmos_pares([0, 0, 1, 2], [2, 2, 0, 1]) == 1


def test_metade_dos_pares():
    assert mesmos_pares([0, 0, 1], [0, 1, 1]) == pytest.approx(1 / 3)


@pytest.mark.parametrize("um, outro", [([0, 1], [0]), ([0], [0]), ([], [])])
def test_divisoes_que_nao_se_comparam(um, outro):
    with pytest.raises(ValueError):
        mesmos_pares(um, outro)


def test_a_silhueta_escolhe_tres(dados):
    notas = {k: silhueta(dados, k_medias(dados, k)[1]) for k in range(2, 9)}
    assert max(notas, key=notas.get) == 3 and notas[3] == pytest.approx(0.61, abs=0.005)


def test_a_soma_cai_sempre(dados):
    somas = [k_medias(dados, k)[0] for k in range(1, 9)]
    assert somas == sorted(somas, reverse=True)


def test_os_tres_grupos_da_aula(robos, grupos):
    assert [grupos.count(g) for g in range(3)] == [24, 20, 16]
    c = [centro([r for r, x in zip(robos, grupos) if x == g]) for g in range(3)]
    assert [[round(c[g][a]) for a in ATRIBUTOS] for g in range(3)] == [[80, 38, 80], [40, 10, 43], [41, 12, 92]]
    assert grupos[:3] == [1, 1, 0]                      # a Ana e o Bruno juntos, a Carla no outro


def test_o_r15_fica_na_fronteira(robos, dados, grupos):
    notas = silhuetas(dados, grupos)
    assert robos[notas.index(min(notas))]["nome"] == "r15" and min(notas) == pytest.approx(0.04, abs=0.005)


def test_as_metades_sao_metades(maos):
    um, outro = metades(maos)
    assert um[0] == {"nome": "Ana", **tabela({"Ana": maos["Ana"][:200]})[0]}
    assert outro[0] == tabela({"Ana": maos["Ana"][200:]})[0]


def test_as_duas_metades_quase_concordam(maos):
    um, outro = (k_medias(pontos(t), 3)[1] for t in metades(maos))
    assert mesmos_pares(um, outro) == pytest.approx(0.957, abs=0.001)


def test_com_dois_atributos_a_resposta_muda(robos):
    dois = pontos(robos, ("grita", "blefa"))
    notas = {k: silhueta(dois, k_medias(dois, k)[1]) for k in (2, 3, 4)}
    assert max(notas, key=notas.get) == 2


def test_a_regua_e_a_padronizada(dados):
    for coluna in zip(*dados):
        assert sum(coluna) == pytest.approx(0, abs=1e-9)
        assert sum(v * v for v in coluna) / 60 == pytest.approx(1)


def test_centro_na_regua_de_ler():
    assert centro([{"grita": 10, "x": 1}, {"grita": 30, "x": 2}], ("grita",)) == {"grita": 20}
    with pytest.raises(ValueError):
        centro([])


def test_o_grupo_ajuda_so_no_comeco(robos, grupos):
    novos = caderno(robos_novos(), semente=500_000)
    poucas, muitas = (palpites(robos, grupos, novos, n) for n in (10, 200))
    assert poucas["grupo"] < poucas["dele"] < poucas["todos"]
    assert muitas["dele"] < muitas["grupo"] < muitas["todos"] == poucas["todos"]
    assert dist((poucas["grupo"], muitas["dele"]), (17.3, 6.3)) < 0.3
