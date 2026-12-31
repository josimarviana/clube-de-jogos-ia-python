import random
from functools import lru_cache

import pytest

from laboratorio.arena import PONTOS, temporada
from laboratorio.avaliar import (TABULEIRO, Media, Regressao, atributos, avaliacao, da_carla, em_peoes,
                                 erro_tipico, fotos, por_material, robo)
from laboratorio.busca import VITORIA, Busca, folha, material, pensa
from laboratorio.classificar import partes
from laboratorio.damas import Damas
from laboratorio.mcts import duelo
from tests.test_busca import do_meio
from tests.test_damas import posicao

# um número que é mesmo uma soma com pesos: 5 + 2x - 3y
CONTA = [{"x": x, "y": y, "pontos": 5 + 2 * x - 3 * y} for x in range(-3, 4) for y in range(0, 50, 10)]
PECA_E_PECA = {"peoes": 1, "damas": 1}


@lru_cache
def pequena():
    return fotos(partidas=60)


@lru_cache
def inteira():
    treino, valida, teste = partes(fotos())
    return treino + valida, teste


@lru_cache
def treinada():
    return Regressao(("elo",) + TABULEIRO).treina(inteira()[0])


def virada(jogo):
    """O mesmo tabuleiro visto do outro lado, com as cores trocadas."""
    nova = Damas()
    nova.casas = [0] + [-jogo.casas[33 - casa] for casa in range(1, 33)]
    nova.vez, nova.so_damas = -jogo.vez, jogo.so_damas
    return nova


# ---- os atributos

def test_no_comeco_tudo_empata():
    assert atributos(Damas().casas) == dict.fromkeys(TABULEIRO, 0)


def test_a_dama_nao_conta_como_peao():
    assert atributos(posicao(c10=1, c17=1, c22=1, c29=-2).casas) == {"peoes": 3, "damas": -1, "guarda": 0, "avanco": 10}


def test_a_guarda_e_a_primeira_fila_de_cada_lado():
    assert atributos(posicao(c29=1, c32=1, c25=1).casas)["guarda"] == 2
    assert atributos(posicao(c1=-1, c4=-1, c5=-1).casas)["guarda"] == -2
    assert atributos(posicao(c29=2, c1=-2).casas)["guarda"] == 0          # dama não fica de guarda


def test_o_avanco_conta_as_filas_andadas():
    assert atributos(posicao(c32=1).casas)["avanco"] == 0
    assert atributos(posicao(c5=1).casas)["avanco"] == 6
    assert atributos(posicao(c28=-1).casas)["avanco"] == -6


@pytest.mark.parametrize("semente", range(6))
def test_virar_o_tabuleiro_troca_o_sinal(semente):
    jogo = do_meio(semente)
    assert atributos(virada(jogo).casas) == {a: -v for a, v in atributos(jogo.casas).items()}


# ---- as fotos da liga

def test_as_fotos_sao_da_liga_da_aula_9():
    linhas = {l["partida"]: l for l in temporada(60, 2026)}
    assert len({f["partida"] for f in pequena()}) > 50
    for f in pequena():
        l = linhas[f["partida"]]
        assert f["pontos"] == PONTOS[l["vencedor"]] and f["elo"] == l["elo_brancas"] - l["elo_pretas"]
        assert f["lance"] < l["lances"]


def test_uma_foto_a_cada_cinco_lances():
    assert min(f["lance"] for f in pequena()) == 20
    assert {f["lance"] % 5 for f in pequena()} == {0}
    assert {f["lance"] % 3 for f in fotos(partidas=10, desde=7, cada=3)} == {1}


def test_so_posicoes_quietas():
    # sem o filtro, haveria uma foto por partida em cada lance
    lances = {l["partida"]: l["lances"] for l in temporada(60, 2026)}
    todas = sum(len(range(20, n, 5)) for n in lances.values())
    assert 0.5 * todas < len(pequena()) < 0.95 * todas


def test_fotos_antes_do_primeiro_lance():
    with pytest.raises(ValueError):
        fotos(partidas=2, desde=0)
    with pytest.raises(ValueError):
        fotos(partidas=2, cada=0)


# ---- a regressão

def test_reencontra_a_conta():
    modelo = Regressao(["x", "y"]).treina(CONTA)
    assert modelo.valores() == {"x": pytest.approx(2), "y": pytest.approx(-3)}
    assert modelo.preve({"x": 10, "y": 1}) == pytest.approx(22)
    assert erro_tipico(modelo, CONTA) == pytest.approx(0, abs=1e-6)


def test_com_um_atributo_e_a_reta_da_aula_9():
    from laboratorio.relacao import reta
    exemplos = [{"x": x, "pontos": x * x} for x in range(6)]
    inclinacao, altura = reta([e["x"] for e in exemplos], [e["pontos"] for e in exemplos])
    modelo = Regressao(["x"]).treina(exemplos)
    assert modelo.valores()["x"] == pytest.approx(inclinacao) and modelo.preve({"x": 0}) == pytest.approx(altura)


def test_a_altura_e_a_media_do_treino():
    modelo = Regressao(["x"]).treina(CONTA)
    assert modelo.altura == pytest.approx(Media().treina(CONTA).media)


def test_a_previsao_passa_de_um():
    # a reta não sabe que ninguém faz mais de um ponto
    exemplos = [{"x": x, "pontos": 1.0 if x > 0 else 0.0} for x in (-2, -1, 1, 2)]
    assert Regressao(["x"]).treina(exemplos).preve({"x": 5}) > 1


def test_a_linha_de_base_erra_o_desvio_padrao():
    exemplos = [{"pontos": p} for p in (0, 0, 1, 1)]
    assert erro_tipico(Media().treina(exemplos), exemplos) == 0.5


def test_o_erro_tipico_pesa_o_erro_grande():
    base = Media().treina([{"pontos": 0}])
    assert erro_tipico(base, [{"pontos": 3}, {"pontos": -4}]) == pytest.approx(12.5 ** 0.5)


def test_por_material_olha_dos_dois_lados():
    contas = por_material([{"damas": 1, "peoes": -2, "pontos": 1.0}, {"damas": -1, "peoes": 2, "pontos": 0.5}])
    assert contas == {(1, -2): (0.75, 2), (-1, 2): (0.25, 2)}


# ---- dos valores à nota

def test_em_peoes_o_peao_vale_um_e_o_elo_sai():
    valores = em_peoes({"elo": 0.1, "peoes": 0.05, "damas": 0.1, "guarda": 0.02})
    assert valores == {"peoes": 1, "damas": pytest.approx(2), "guarda": pytest.approx(0.4)}


def test_sem_peao_nao_ha_regua():
    with pytest.raises(ValueError, match="régua"):
        em_peoes({"damas": 0.1})
    with pytest.raises(ValueError, match="régua"):
        em_peoes({"peoes": -0.1, "damas": 0.1})


@pytest.mark.parametrize("semente", range(6))
def test_a_nota_e_a_soma_dos_atributos(semente):
    jogo, valores = do_meio(semente), {"peoes": 1, "damas": 2.5, "guarda": 0.25, "avanco": 0.125}
    soma = sum(valores[a] * v for a, v in atributos(jogo.casas).items())
    assert avaliacao(valores)(jogo) == pytest.approx(jogo.vez * soma, abs=0.001)


@pytest.mark.parametrize("semente", range(6))
def test_com_a_dama_valendo_tres_e_a_nota_da_aula_11(semente):
    jogo = do_meio(semente, 30)
    assert avaliacao({"peoes": 1, "damas": 3})(jogo) == material(jogo)


def test_a_nota_e_a_mesma_dos_dois_lados():
    nota = avaliacao({"peoes": 1, "damas": 2, "guarda": 0.4, "avanco": 0.1})
    for semente in range(6):
        jogo = do_meio(semente)
        assert nota(jogo) == nota(virada(jogo))


def test_o_elo_nao_se_le_no_tabuleiro():
    with pytest.raises(ValueError, match="elo"):
        avaliacao({"peoes": 1, "elo": 0.01})


# ---- a nota dentro da busca

def test_a_busca_usa_a_nota_que_recebe():
    jogo = posicao(c22=1, c5=-2)
    assert folha(jogo, 0) == -2 and folha(jogo, 0, avaliacao(PECA_E_PECA)) == 0
    assert Busca(avalia=lambda j: 7).nota(jogo, 0) == 7
    assert folha(posicao(vez=-1, c22=1), 3, lambda j: 7) == -(VITORIA + 3)      # o fim da partida continua mandando


@pytest.mark.parametrize("semente", range(4))
def test_a_poda_nao_muda_a_nota_aprendida(semente):
    nota = avaliacao({"peoes": 1, "damas": 2.24, "guarda": 0.41, "avanco": 0.12})
    jogo = do_meio(semente)
    inteiro, podado = Busca(poda=False, avalia=nota), Busca(avalia=nota)
    assert inteiro.nota(jogo, 4) == podado.nota(jogo, 4)
    assert podado.visitas < inteiro.visitas


def test_a_nota_muda_o_lance():
    # 22x15 e 22x13 tomam uma peça cada; só quem dá valor à dama sabe qual escolher
    jogo = posicao(c22=1, c18=-2, c17=-1, c1=-1)
    assert {x[0] for x in Busca(avalia=avaliacao(PECA_E_PECA)).melhores(jogo, 1)[0]} == {(22, 15), (22, 13)}
    assert [x[0] for x in Busca().melhores(jogo, 1)[0]] == [(22, 15)]
    assert pensa(jogo, 1, random.Random(1), avaliacao({"peoes": 1, "damas": -5}))[0] == (22, 13)


def test_a_posicao_da_carla():
    jogo = da_carla()
    assert (material(jogo), len(jogo.lances())) == (0, 5)
    assert avaliacao(PECA_E_PECA)(jogo) == 2                        # parado, parece bom para as brancas
    for nota in (material, avaliacao(PECA_E_PECA)):
        assert Busca(avalia=nota).nota(jogo, 5) > -VITORIA >= Busca(avalia=nota).nota(jogo, 6)


def test_quem_sabe_o_valor_da_dama_ganha_de_quem_nao_sabe():
    # a dama valendo menos que nada: ele foge de coroar
    sabe, foge = robo(avaliacao({"peoes": 1, "damas": 3}), 2), robo(avaliacao({"peoes": 1, "damas": -3}), 2)
    ganhou, _, perdeu = duelo(sabe, foge, Damas, 20, 2026)
    assert ganhou > perdeu + 8


# ---- erros de uso

def test_nao_mede_nem_treina_sem_exemplos():
    with pytest.raises(ValueError, match="treinar sem exemplos"):
        Media().treina([])
    with pytest.raises(ValueError, match="treinar sem exemplos"):
        Regressao(["x"]).treina([])
    with pytest.raises(ValueError, match="medir sem exemplos"):
        erro_tipico(Media().treina(CONTA), [])


def test_nao_da_valores_sem_treinar():
    with pytest.raises(ValueError, match="treinado"):
        Regressao(["x"]).valores()


# ---- os números da aula

def test_os_numeros_da_liga():
    tudo, teste = inteira()
    assert (len(tudo), len(teste)) == (6012, 1912)
    assert erro_tipico(Media().treina(tudo), teste) == pytest.approx(0.480, abs=0.0005)
    assert erro_tipico(treinada(), teste) == pytest.approx(0.341, abs=0.0005)
    valores = em_peoes(treinada().valores())
    assert {a: round(v, 2) for a, v in valores.items()} == {"peoes": 1, "damas": 2.24, "guarda": 0.41, "avanco": 0.12}
    assert round(por_material(tudo)[1, -2][0], 2) == 0.45


def test_o_modelo_parado_ainda_erra_a_da_carla():
    assert treinada().preve({"elo": 0, **atributos(da_carla().casas)}) == pytest.approx(0.60, abs=0.005)
    nota = avaliacao(em_peoes(treinada().valores()))
    assert Busca(avalia=nota).nota(da_carla(), 1) > 0 > Busca(avalia=nota).nota(da_carla(), 2)
