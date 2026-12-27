import random

import pytest

from laboratorio.damas import Damas


def posicao(vez=1, **casas):
    """posicao(c22=1, c18=-1): peças nas casas dadas e o resto vazio."""
    jogo = Damas()
    jogo.casas = [0] * 33
    for nome, peca in casas.items():
        jogo.casas[int(nome[1:])] = peca
    jogo.vez = vez
    return jogo


def conta(jogo, fundo):
    """Quantas sequências de lances existem até essa profundidade."""
    if fundo == 0:
        return 1
    total = 0
    for lance in jogo.lances():
        copia = Damas()
        copia.casas, copia.vez = jogo.casas[:], jogo.vez
        copia.joga(lance)
        total += conta(copia, fundo - 1)
    return total


def test_quantas_partidas_comecam_assim():
    assert [conta(Damas(), n) for n in range(1, 6)] == [7, 49, 302, 1469, 7473]


def test_capturar_e_obrigatorio():
    assert posicao(c22=1, c32=1, c18=-1).lances() == [((22, 15), (18,))]


def test_vale_a_maior_captura():
    # exemplo da página "Como jogar damas": 32x23x14x7
    assert posicao(c32=1, c27=-1, c18=-1, c10=-1).lances() == [((32, 23, 14, 7), (27, 18, 10))]


def test_o_peao_vira_dama_no_fim_do_lance():
    jogo = posicao(c5=1, c32=-1)
    jogo.joga(((5, 1), ()))
    assert jogo.casas[1] == 2


def test_quem_nao_tem_lance_perde():
    assert posicao(vez=-1, c22=1).resultado() == "brancas"


def test_trinta_lances_de_dama_empatam():
    jogo = posicao(c29=2, c4=2, c1=-2)
    jogo.so_damas = 30
    assert jogo.lances() and jogo.resultado() == "empate"


def test_lance_que_nao_existe_e_recusado():
    with pytest.raises(ValueError, match="não permitido"):
        Damas().joga(((22, 14), ()))


def test_toda_partida_ao_acaso_termina():
    for semente in range(200):
        rng, jogo, lances = random.Random(semente), Damas(), 0
        while jogo.resultado() is None:
            jogo.joga(rng.choice(jogo.lances()))
            lances += 1
        assert 10 < lances < 500
