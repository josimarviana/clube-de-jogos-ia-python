import json
import random

import pytest

from laboratorio.avaliar import atributos, da_carla, fotos, robo
from laboratorio.busca import material
from laboratorio.damas import Damas
from laboratorio.mcts import duelo
from laboratorio.tabuleiro import (ENTRADAS, PESOS, TIPOS, RedeDeDamas, acesas, de_volta, entrada, erro_tipico,
                                   fotos_da_liga, por_fila, quanto_vale)


def andado(lances, semente=1):
    rng, jogo = random.Random(semente), Damas()
    for _ in range(lances):
        jogo.joga(rng.choice(jogo.lances()))
    return jogo


def do_outro_lado(jogo):
    """A mesma posição com as cores trocadas e o tabuleiro de cabeça para baixo."""
    outro = Damas()
    outro.casas, outro.vez = [0] + [-peca for peca in reversed(jogo.casas[1:])], -jogo.vez
    return outro


def pequena():
    """Dois neurônios feitos à mão: um conta as minhas peças, o outro, as dele."""
    minhas = [[1.0, 0.0] if i < 64 else [0.0, 1.0] for i in range(ENTRADAS)]
    return RedeDeDamas(minhas, [0.0, 0.0], [1.0, -1.0], 0.0)


@pytest.fixture(scope="module")
def pronta():
    return RedeDeDamas.le()


@pytest.fixture(scope="module")
def liga():
    return fotos_da_liga(2037, 300)


# as entradas

def test_cada_peca_em_cada_casa_tem_a_sua_entrada():
    assert sorted(entrada(t, c) for t in TIPOS for c in range(1, 33)) == list(range(128)) == list(range(ENTRADAS))


def test_o_comeco_acende_uma_entrada_por_peca():
    assert acesas(Damas()) == [entrada(-1, c) for c in range(1, 13)] + [entrada(1, c) for c in range(21, 33)]


def test_a_posicao_da_carla():
    assert sorted(acesas(da_carla())) == sorted([entrada(1, 10), entrada(1, 17), entrada(1, 22), entrada(-2, 29)])


def test_as_pretas_se_veem_de_baixo():
    jogo = Damas()
    jogo.casas, jogo.vez = [0] * 33, -1
    jogo.casas[1], jogo.casas[30] = -1, 2
    assert sorted(acesas(jogo)) == sorted([entrada(1, 32), entrada(-2, 3)])


@pytest.mark.parametrize("lances", [0, 7, 20, 41])
def test_girar_o_tabuleiro_e_trocar_as_cores_nao_muda_nada(lances):
    jogo = andado(lances)
    assert sorted(acesas(jogo)) == sorted(acesas(do_outro_lado(jogo)))


@pytest.mark.parametrize("lances", [0, 6, 20, 40])
def test_das_entradas_se_volta_ao_tabuleiro(lances):
    jogo = andado(lances)
    assert jogo.vez == 1 and de_volta(acesas(jogo)) == jogo.casas


# as fotos

def test_as_fotos_sao_as_da_aula_16(liga):
    da_16 = fotos(300, 2037)
    assert len(liga) == len(da_16)
    vezes = [1 if f["lance"] % 2 == 0 else -1 for f in da_16]
    for (ligadas, pontos), antiga, vez in zip(liga, da_16, vezes):
        assert pontos == (antiga["pontos"] if vez == 1 else 1 - antiga["pontos"])
        assert all(v == vez * antiga[a] for a, v in atributos(de_volta(ligadas)).items())


def test_a_foto_da_aula_16_continua_igual():
    assert set(fotos(20, 1)[0]) == {"partida", "elo", "pontos", "lance", "peoes", "damas", "guarda", "avanco"}


# a ida

def test_a_ida_soma_so_as_acesas():
    rede = pequena()
    assert rede.meio(acesas(da_carla())) == [3, 1]
    assert rede.nota(acesas(da_carla())) == 2
    assert rede.nota([]) == 0 and rede.chance([]) == 0.5


def test_o_neuronio_negativo_se_cala():
    rede = RedeDeDamas([[-1.0]] * ENTRADAS, [0.5], [3.0], 0.25)
    assert rede.meio([0, 1]) == [0] and rede.nota([0, 1]) == 0.25
    assert rede.nota([]) == 1.75


def test_a_nota_e_de_quem_tem_a_vez(pronta):
    jogo = andado(20)
    assert pronta.avalia(jogo) == pronta.avalia(do_outro_lado(jogo))


def test_a_nota_vem_arredondada_para_o_empate_aparecer(pronta):
    nota = pronta.avalia(andado(20))
    assert nota == round(nota, 3) != 0


def test_a_conta_dos_numeros(pronta):
    assert pequena().numeros() == 128 * 2 + 2 + 2 + 1
    assert pronta.numeros() == 2081


def test_pesos_do_tamanho_errado():
    with pytest.raises(ValueError):
        RedeDeDamas([[1.0]] * 32, [0.0], [1.0], 0.0)
    with pytest.raises(ValueError):
        RedeDeDamas([[1.0]] * ENTRADAS, [0.0, 0.0], [1.0, 1.0], 0.0)
    with pytest.raises(ValueError):
        RedeDeDamas([[1.0]] * ENTRADAS, [0.0], [1.0, 1.0], 0.0)


def test_grava_e_le(tmp_path, pronta):
    arquivo = tmp_path / "rede.json"
    rede = pequena()
    rede.altura = 0.123456
    rede.grava(arquivo)
    lida = RedeDeDamas.le(arquivo)
    assert lida.altura == 0.1235 and lida.tabela == rede.tabela and lida.fios == rede.fios
    assert set(json.loads(PESOS.read_text(encoding="utf-8"))) == {"tabela", "alturas", "fios", "altura"}


# quanto vale cada peça

def test_quanto_vale_tira_a_peca_e_olha():
    ligadas = acesas(da_carla())
    vale = quanto_vale(pequena(), [(ligadas, 1), (ligadas[:1], 0)])
    assert vale[1, 10] == (1, 2) and vale[1, 22] == (1, 1) and vale[-2, 29] == (-1, 1)
    assert len(vale) == 4


def test_o_valor_depende_das_outras_pecas():
    """Um neurônio que só acende com duas peças: tirar qualquer uma delas perde tudo."""
    dupla = RedeDeDamas([[1.0]] * ENTRADAS, [-1.0], [1.0], 0.0)
    assert quanto_vale(dupla, [([3, 40], 1)]) == {(1, 4): (1, 1), (2, 9): (1, 1)}


def test_a_media_por_fila_pesa_as_vezes():
    vale = {(1, 5): (1.0, 3), (1, 6): (5.0, 1), (1, 9): (4.0, 2), (2, 5): (9.0, 9)}
    assert por_fila(vale, 1) == [None, 2.0, 4.0, None, None, None, None, None]


# a rede que vem pronta

def test_a_rede_pronta_erra_menos_que_dizer_meio_a_meio(pronta, liga):
    assert erro_tipico(pronta.chance, liga) < erro_tipico(lambda _: 0.5, liga) - 0.08


def test_peca_minha_ajuda_e_peca_dele_atrapalha(pronta, liga):
    vale = quanto_vale(pronta, liga)
    for tipo in TIPOS:
        muitas = [v for (t, _), (v, vezes) in vale.items() if t == tipo and vezes >= 50]
        assert muitas and all(v * tipo > 0 for v in muitas)


def test_o_peao_na_porta_vale_mais_que_o_do_meio(pronta, liga):
    filas = por_fila(quanto_vale(pronta, liga), 1)
    assert filas[0] is None and filas[1] > filas[4] + 0.15


def test_o_erro_tipico():
    assert erro_tipico(lambda _: 0.5, [([], 1), ([], 0)]) == 0.5
    assert erro_tipico(lambda _: 1.0, [([], 1), ([], 0.5), ([], 1), ([], 1)]) == 0.25
    with pytest.raises(ValueError):
        erro_tipico(lambda _: 0.5, [])


def test_a_rede_joga_e_nao_perde_para_a_conta_feita_a_mao(pronta):
    rede, _, mao = duelo(robo(pronta.avalia, 2), robo(material, 2), Damas, 60, 2026)
    assert rede > mao
