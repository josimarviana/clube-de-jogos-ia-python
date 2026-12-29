import random
from unittest.mock import patch

import pytest

from laboratorio.busca import INFINITO, VITORIA, Busca, caminhos, depois, duelo, folha, material, pensa
from laboratorio.damas import Damas
from tests.test_damas import posicao

GOLPE = dict(c13=1, c14=1, c17=1, c18=1, c23=1, c28=1, c5=-1, c6=-1, c9=-1, c11=-1)


def notas(jogo, fundo, poda=True):
    """A nota de cada lance, com a janela inteira. A chave é (saída, chegada)."""
    return {(x[0][0], x[0][-1]): -Busca(poda).nota(depois(jogo, x), fundo - 1) for x in jogo.lances()}


def do_meio(semente, lances=16):
    rng, jogo = random.Random(semente), Damas()
    for _ in range(lances):
        if jogo.resultado() is None:
            jogo.joga(rng.choice(jogo.lances()))
    return jogo


# ---- a árvore

def test_quantos_caminhos():
    assert [caminhos(Damas(), n) for n in range(6)] == [1, 7, 49, 302, 1469, 7473]


def test_o_jogo_de_verdade_nao_muda():
    jogo = posicao(c22=1, c18=-1)
    nova = depois(jogo, jogo.lances()[0])
    assert (jogo.casas[22], jogo.casas[18], jogo.vez) == (1, -1, 1)
    assert (nova.casas[15], nova.casas[18], nova.vez) == (1, 0, -1)


def test_a_copia_lembra_dos_lances_de_dama():
    jogo = posicao(c29=2, c4=2, c1=-2)
    jogo.so_damas = 7
    assert depois(jogo, ((29, 25), ())).so_damas == 8


def test_o_minimax_visita_a_arvore_inteira():
    busca = Busca(poda=False)
    busca.nota(Damas(), 4)
    assert busca.visitas == 1 + 7 + 49 + 302 + 1469


# ---- a nota

def test_material_e_de_quem_tem_a_vez():
    assert material(posicao(c22=1, c23=2, c5=-1)) == 3
    assert material(posicao(vez=-1, c22=1, c23=2, c5=-1)) == -3
    assert material(posicao(c22=1, c5=-2)) == -2


def test_folha():
    jogo = posicao(c22=1, c5=-1)
    assert folha(jogo, 1) is None and folha(jogo, 0) == 0
    assert folha(posicao(vez=-1, c22=1), 3) == -(VITORIA + 3)
    empatada = posicao(c29=2, c4=2, c1=-2)
    empatada.so_damas = 30
    assert folha(empatada, 0) == folha(empatada, 5) == 0


def test_vencer_logo_vale_mais():
    # tomar a única peça acaba a partida agora
    lances, nota = Busca().melhores(posicao(c22=1, c18=-1), 6)
    assert lances == [((22, 15), (18,))] and nota == VITORIA + 5


# ---- a poda

@pytest.mark.parametrize("semente", range(12))
def test_a_poda_nao_muda_a_resposta(semente):
    jogo = do_meio(semente)
    inteira, podada = Busca(poda=False), Busca()
    assert inteira.nota(jogo, 5) == podada.nota(jogo, 5)
    assert podada.visitas <= inteira.visitas


@pytest.mark.parametrize("semente", range(12))
def test_os_melhores_sao_os_mesmos(semente):
    jogo = do_meio(semente)
    todas = notas(jogo, 4, poda=False)
    lances, nota = Busca().melhores(jogo, 4)
    assert nota == max(todas.values())
    assert {(x[0][0], x[0][-1]) for x in lances} == {k for k, v in todas.items() if v == nota}


def test_fora_da_janela_a_nota_e_so_um_limite():
    jogo = posicao(**GOLPE)
    certa = Busca().nota(jogo, 4)
    assert certa == 3
    assert Busca().nota(jogo, 4, -INFINITO, 1) >= 1         # ao menos
    assert certa <= Busca().nota(jogo, 4, 5, INFINITO) <= 5     # no máximo


def test_quanto_a_poda_economiza():
    visitas = []
    for poda in (False, True):
        busca = Busca(poda)
        busca.nota(Damas(), 6)
        visitas.append(busca.visitas)
    assert visitas == [46_929, 1_409]


# ---- a posição da história

def test_dois_lances_nao_veem_o_golpe():
    lances, nota = Busca().melhores(posicao(**GOLPE), 2)
    assert [x[0] for x in lances] == [(23, 19), (28, 24)] and nota == 2


def test_quatro_lances_veem():
    jogo = posicao(**GOLPE)
    assert notas(jogo, 4) == {(14, 10): 1, (18, 15): -1, (23, 19): 3, (28, 24): 0}
    assert Busca().melhores(jogo, 4)[0] == [((23, 19), ())]


def test_o_empate_falso():
    """A três lances, 28-24 vale 2. Quem corta com a janela justa lê 3 e acha que empatou."""
    jogo = posicao(**GOLPE)
    outro = depois(jogo, ((28, 24), ()))
    assert -Busca().nota(outro, 2, -INFINITO, -3) == 3
    assert -Busca().nota(outro, 2) == 2
    assert Busca().melhores(jogo, 3)[0] == [((23, 19), ())]


# ---- o robô

def test_pensa_sorteia_entre_os_empatados():
    jogo, rng = posicao(**GOLPE), random.Random(2026)
    assert {pensa(jogo, 2, rng)[0] for _ in range(30)} == {(23, 19), (28, 24)}


def test_quem_olha_mais_longe_vence():
    placar = duelo(1, 2, 10, 2026)
    assert placar == {1: 0, "empate": 0, 2: 10}


def comecos(semente):
    """De cada partida do duelo: a posição depois da abertura e quem joga primeiro."""
    vistos, ultima = [], [None]

    def espia(jogo, fundo, rng):
        if jogo is not ultima[0]:
            vistos.append((tuple(jogo.casas), fundo))
            ultima[0] = jogo
        return pensa(jogo, 1, rng)

    with patch("laboratorio.busca.pensa", espia):
        duelo(1, 2, 4, semente)
    return vistos


def test_cada_abertura_e_jogada_com_as_duas_cores():
    a, b, c, d = comecos(5)
    assert a[0] == b[0] and c[0] == d[0] and a[0] != c[0]
    assert [x[1] for x in (a, b, c, d)] == [1, 2, 1, 2]


def test_a_semente_escolhe_as_aberturas():
    assert comecos(5) == comecos(5) != comecos(50)
    assert sum(duelo(1, 2, 4, 9).values()) == 4


# ---- inválidos

def test_melhores_precisa_olhar_um_lance():
    with pytest.raises(ValueError, match="ao menos um lance"):
        Busca().melhores(Damas(), 0)


def test_partida_acabada_nao_tem_lance():
    with pytest.raises(ValueError, match="já acabou"):
        Busca().melhores(posicao(vez=-1, c22=1), 2)


@pytest.mark.parametrize("um,outro,partidas", [(2, 2, 4), (1, 2, 3), (1, 2, 0)])
def test_duelo_invalido(um, outro, partidas):
    with pytest.raises(ValueError, match="fundos diferentes"):
        duelo(um, outro, partidas, 1)
