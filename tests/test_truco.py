import random

import pytest

from laboratorio.truco import (BARALHO, FORCA, MANILHA, ORDEM, ZAP, grito, gritos, joga_uma_vaza, quem_ganha,
                               quem_leva)


def test_o_baralho_tem_quarenta_cartas_e_quatro_manilhas():
    assert len(set(BARALHO)) == 40
    assert sorted((c for c in BARALHO if FORCA[c] >= MANILHA), key=FORCA.get) == ["7♦", "A♠", "7♥", "4♣"]
    assert FORCA["4♣"] == ZAP


def test_nas_comuns_o_naipe_nao_conta():
    assert FORCA["3♥"] == FORCA["3♣"] == 9 and FORCA["4♥"] == 0
    assert FORCA["Q♥"] < FORCA["J♥"] < FORCA["K♥"] < FORCA["A♥"] < FORCA["2♥"] < FORCA["3♥"]
    assert len(ORDEM) == 10


@pytest.mark.parametrize("cartas, levou", [
    ("4♣ 7♠ 3♥ K♦", 0),                     # o zap
    ("3♥ 3♠ K♦ A♥", None),                  # cangou: um 3 de cada dupla
    ("3♥ 2♠ 3♦ A♥", 0),                     # os dois 3 são da mesma dupla: leva quem jogou primeiro
    ("4♥ 5♠ 6♦ 7♦", 3),
])
def test_quem_leva_a_vaza(cartas, levou):
    assert quem_leva(list(enumerate(cartas.split()))) == levou


@pytest.mark.parametrize("vazas, ganhou", [
    ([], "segue"), ([0], "segue"), ([0, 0], 0), ([1, 1], 1), ([0, None], 0), ([1, None], 1),
    ([0, 1], "segue"), ([0, 1, 0], 0), ([0, 1, 1], 1), ([0, 1, None], 0), ([1, 0, None], 1),
    ([None], "segue"), ([None, 1], 1), ([None, 0], 0), ([None, None], "segue"), ([None, None, 1], 1),
    ([None, None, None], None),
])
def test_quem_ganha_a_mao(vazas, ganhou):
    assert quem_ganha(vazas) == ganhou


def test_na_vaza_cada_um_joga_a_mais_forte_a_partir_de_quem_sai():
    maos = [["4♥", "4♣"], ["5♥", "3♥"], ["6♥", "K♥"], ["7♥", "2♥"]]
    assert joga_uma_vaza(maos, 2) == [(2, "K♥"), (3, "7♥"), (0, "4♣"), (1, "3♥")]
    assert maos == [["4♥"], ["5♥"], ["6♥"], ["2♥"]]


def test_a_mesma_semente_da_o_mesmo_grito():
    assert grito(7) == grito(7)
    assert gritos(3, 100) == [grito(101), grito(102), grito(103)]


def test_o_que_se_sabe_combina_com_as_cartas():
    for g in gritos(300):
        assert [g["maior"], g["menor"]] == [FORCA[c] for c in g["cartas"]]
        assert g["maior"] >= g["menor"] and g["primeira"] in (-1, 0, 1)
        assert 0 <= g["sairam"] <= 4 and 0 <= g["tentos"] <= 10
        assert g["venceu"] == (g["fim"] == "ganhou")


def test_sem_blefe_quem_grita_tem_carta():
    # com um 3 ou uma manilha do outro lado, ganha-se menos do que contra qualquer mão
    def ganhas(blefe):
        return sum(grito(s, blefe)["venceu"] for s in range(3_000)) / 3_000
    assert ganhas(0) < ganhas(0.3) < ganhas(1)


def test_contra_qualquer_mao_as_chances_sao_as_da_tabela_do_livro_3():
    # aula 28 do livro 3: com o zap, a dupla ganha 82% das mãos; com outra manilha, 68%
    rng, contas = random.Random(2026), {"zap": [0, 0], "outra": [0, 0]}
    for _ in range(20_000):
        cartas = BARALHO[:]
        rng.shuffle(cartas)
        maos, sai, vazas = [cartas[3 * i:3 * i + 3] for i in range(4)], rng.randrange(4), []
        melhor = max(FORCA[c] for c in maos[0])
        while quem_ganha(vazas) == "segue":
            levou = quem_leva(joga_uma_vaza(maos, sai))
            vazas.append(None if levou is None else levou % 2)
            sai = sai if levou is None else levou
        if melhor >= MANILHA:
            conta = contas["zap" if melhor == ZAP else "outra"]
            conta[0] += 1
            conta[1] += quem_ganha(vazas) == 0
    assert contas["zap"][1] / contas["zap"][0] == pytest.approx(0.82, abs=0.025)
    assert contas["outra"][1] / contas["outra"][0] == pytest.approx(0.68, abs=0.025)


@pytest.mark.parametrize("blefe", [-0.1, 1.1])
def test_a_chance_de_blefar_fica_entre_0_e_1(blefe):
    with pytest.raises(ValueError, match="entre 0 e 1"):
        grito(1, blefe)
