import random
from math import log, sqrt
from unittest.mock import patch

import pytest

from laboratorio.damas import Damas
from laboratorio.mcts import (LEGAL, No, cresce, depois, duelo, escolha, mais_visitado, minimax, olha, pensa, por_igual,
                              sorteia, vantagem)
from laboratorio.xadrez import Xadrez, nome, segue

MATE_EM_1 = "e2e4 e7e5 d1h5 b8c6 f1c4 g8f6"
SEM_DAMA = Xadrez("tcb.rbct/pppppppp/......../......../......../......../PPPPPPPP/TCBDRBCT")


def ao_acaso(jogo, rng):
    return rng.choice(jogo.lances())


def por_nome(raiz):
    return {nome(lance): no for lance, no in raiz.filhos.items()}


# ---- a nota da posição e o sorteio
def test_vantagem():
    assert vantagem(Xadrez()) == 0.5 == vantagem(Damas())
    assert vantagem(SEM_DAMA) == pytest.approx(0.95)
    damas = Damas()
    damas.casas = [0] * 33
    damas.casas[1], damas.casas[32] = 2, -1
    assert vantagem(damas) == pytest.approx(0.6)


def test_vantagem_nao_passa_de_um():
    so_brancas = Xadrez("....r.../......../......../......../......../......../PPPPPPPP/TCBDRBCT", 1, "")
    so_pretas = Xadrez("tcbdrbct/pppppppp/......../......../......../......../......../....R...", 1, "")
    assert vantagem(so_brancas) == 1 and vantagem(so_pretas) == 0


def test_depois_nao_muda_o_original():
    for jogo in (Xadrez(), Damas()):
        antes = jogo.casas[:]
        depois(jogo, jogo.lances()[0])
        assert jogo.casas == antes and jogo.vez == 1


def test_sorteio_que_ja_acabou_e_que_nem_comeca():
    assert sorteia(segue("f2f3 e7e5 g2g4 d8h4"), random.Random(1)) == 0
    assert sorteia(segue(MATE_EM_1 + " h5f7"), random.Random(1)) == 1
    assert sorteia(depois(SEM_DAMA, SEM_DAMA.lances()[0]), random.Random(1), corte=0) == pytest.approx(0.95)


def test_sorteio_ate_o_fim():
    fins = {sorteia(Damas(), random.Random(n), None) for n in range(30)}
    assert fins <= {0.0, 0.5, 1.0} and {0.0, 1.0} <= fins


def test_por_igual_ve_o_mate_em_um():
    medias = por_igual(segue(MATE_EM_1), 5, random.Random(1))
    assert nome(max(medias, key=medias.get)) == "h5f7" and max(medias.values()) == 1


def test_por_igual_olha_do_lado_de_quem_joga():
    """As pretas dão o mate do louco: para elas, a média é 1."""
    medias = {nome(x): m for x, m in por_igual(segue("f2f3 e7e5 g2g4"), 5, random.Random(1)).items()}
    assert medias["d8h4"] == 1 and max(medias.values()) == 1


# ---- escolher entre explorar e aproveitar
def familia(*contas):
    pai = No()
    for n, (voltas, soma) in enumerate(contas):
        pai.filhos[n] = filho = No()
        filho.voltas, filho.soma = voltas, soma
    pai.voltas = sum(voltas for voltas, _ in contas)
    return pai


def test_sem_curiosidade_vale_a_media():
    assert escolha(familia((10, 6), (10, 5), (10, 4)), 0) == 0


def test_com_curiosidade_volta_ao_esquecido():
    pai = familia((90, 54), (10, 5))
    assert escolha(pai, 0.1) == 0 and escolha(pai, 0.5) == 1
    # 0,60 + c·√(ln 100 / 90) contra 0,50 + c·√(ln 100 / 10): a virada é em c = 0,1 ÷ a diferença das raízes
    virada = 0.1 / (sqrt(log(100) / 10) - sqrt(log(100) / 90))
    assert escolha(pai, virada - 0.001) == 0 and escolha(pai, virada + 0.001) == 1


# ---- a árvore
def soma_dos_filhos(no):
    return sum(filho.voltas for filho in no.filhos.values())


def test_as_contas_da_arvore_fecham():
    raiz = cresce(Xadrez(), 500, random.Random(7))
    assert raiz.voltas == 500 == soma_dos_filhos(raiz) and len(raiz.filhos) == 20
    fila, posicoes = [raiz], 0
    while fila:
        no = fila.pop()
        posicoes += 1
        assert 0 <= no.soma <= no.voltas
        if no.filhos and no is not raiz:
            assert soma_dos_filhos(no) == no.voltas - 1      # a primeira volta parou nele
            continua = sum(filho.voltas - filho.soma for filho in no.filhos.values())
            assert continua <= no.soma + 1e-9 <= continua + 1 + 1e-9    # o que é bom para um é ruim para o outro
        fila.extend(no.filhos.values())
    assert posicoes == 501                                   # uma posição nova por volta


def test_todos_os_lances_antes_de_repetir():
    raiz = cresce(Xadrez(), 20, random.Random(3))
    assert {no.voltas for no in raiz.filhos.values()} == {1}


def test_a_ordem_dos_novos_e_sorteada():
    primeiros = {next(iter(cresce(Xadrez(), 1, random.Random(n)).filhos)) for n in range(12)}
    assert len(primeiros) > 3


def test_acha_o_mate_e_gasta_as_voltas_nele():
    raiz = cresce(segue(MATE_EM_1), 1000, random.Random(1))
    mate = por_nome(raiz)["h5f7"]
    assert mate.media() == 1 and mate.voltas > 700


def test_acha_o_mate_com_as_pretas():
    assert nome(pensa(segue("f2f3 e7e5 g2g4"), 600, random.Random(1))) == "d8h4"


def test_nao_deixa_o_mate_do_outro():
    """Depois de 3.Bc4, o cavalo em f6 perde na hora. A árvore quase não volta nele."""
    lances = por_nome(cresce(segue("e2e4 e7e5 d1h5 b8c6 f1c4"), 3000, random.Random(1)))
    assert lances["g8f6"].voltas < 3000 / len(lances) * 2 and lances["g7g6"].voltas > 3 * lances["g8f6"].voltas


def test_joga_o_mais_visitado():
    raiz = familia((50, 30), (3, 3))
    assert mais_visitado(raiz) == 0


def test_curiosidade_espalha_as_voltas():
    juntas, espalhadas = (max(no.voltas for no in cresce(segue(LEGAL), 600, random.Random(1), c).filhos.values())
                          for c in (0.2, 3.0))
    assert juntas > 3 * espalhadas


def test_nao_muda_o_jogo_e_se_repete():
    jogo = segue(LEGAL)
    antes = jogo.casas[:]
    contas = [{nome(x): no.voltas for x, no in cresce(jogo, 200, random.Random(5)).filhos.items()} for _ in range(2)]
    assert contas[0] == contas[1] and jogo.casas == antes and jogo.vez == -1


# ---- a armadilha
def test_a_dama_de_graca():
    jogo = segue(LEGAL)
    assert nome(pensa(jogo, 500, random.Random(2026))) == "g4d1"                # o sorteio toma
    assert nome(olha(jogo, 2, random.Random(1))) == "g4d1"
    depois_da_dama = segue(LEGAL + " g4d1")
    assert minimax(depois_da_dama, 3) == 1                                      # e as brancas dão mate
    assert segue(LEGAL + " g4d1 c4f7 e8e7 c3d5").resultado() == "brancas"


# ---- olhar tudo, na nota de 0 a 1
def sem_poda(jogo, fundo):
    if jogo.resultado() or fundo == 0:
        return minimax(jogo, 0)
    return max(1 - sem_poda(depois(jogo, lance), fundo - 1) for lance in jogo.lances())


def test_a_poda_nao_muda_a_nota():
    rng = random.Random(3)
    for _ in range(12):
        jogo = Xadrez()
        for _ in range(rng.randint(2, 40)):
            jogo.joga(ao_acaso(jogo, rng))
        if jogo.resultado() is None:
            notas = {lance: 1 - sem_poda(depois(jogo, lance), 1) for lance in jogo.lances()}
            assert minimax(jogo, 2) == pytest.approx(max(notas.values()))
            assert notas[olha(jogo, 2, rng)] == pytest.approx(max(notas.values()))


def test_a_poda_corta_quase_tudo():
    """São 8.902 posições com três lances à frente. A poda olha menos de um quarto delas."""
    with patch("laboratorio.mcts.vantagem", side_effect=vantagem) as contas:
        minimax(Xadrez(), 3)
    assert 0 < contas.call_count < 8902 / 4


def test_so_o_mate_vale_um():
    muita_peca = Xadrez("....r.../......../......../......../......../......../PPPPPPPP/TCBDRBCT", 1, "")
    assert minimax(muita_peca, 0) == pytest.approx(0.99)
    assert minimax(segue("f2f3 e7e5 g2g4 d8h4"), 3) == 0


def test_olha_sorteia_no_empate():
    assert len({olha(Xadrez(), 1, random.Random(n)) for n in range(15)}) > 4


# ---- o duelo
def test_duelo_soma_as_partidas_e_se_repete():
    placar = duelo(lambda jogo, rng: olha(jogo, 2, rng), ao_acaso, Damas, 6, 1)
    assert sum(placar) == 6 and placar[0] >= 5
    assert placar == duelo(lambda jogo, rng: olha(jogo, 2, rng), ao_acaso, Damas, 6, 1)
    assert duelo(ao_acaso, lambda jogo, rng: olha(jogo, 2, rng), Damas, 6, 1)[2] >= 5


def test_duelo_troca_as_cores():
    """Cada um registra a cor com que joga."""
    cores = {"um": set(), "outro": set()}

    def robo(quem):
        def joga(jogo, rng):
            cores[quem].add(jogo.vez)
            return ao_acaso(jogo, rng)
        return joga
    duelo(robo("um"), robo("outro"), Damas, 2, 1, limite=4)
    assert cores == {"um": {1, -1}, "outro": {1, -1}}


def test_cada_semente_e_cada_abertura():
    """A mesma abertura para as duas cores, e outra no par seguinte. Outra semente, outras aberturas."""
    def aberturas(semente):
        vistas = []

        def anota(jogo, rng):
            vistas.append(tuple(jogo.casas))
            return ao_acaso(jogo, rng)
        duelo(anota, anota, Xadrez, 4, semente, limite=1)
        return vistas
    primeira, segunda, terceira, quarta = aberturas(1)
    assert primeira == segunda != terceira == quarta
    assert not set(aberturas(1)) & set(aberturas(50))


def test_duelo_para_no_limite():
    assert duelo(ao_acaso, ao_acaso, Xadrez, 4, 1, limite=3) == (0, 4, 0)


# ---- entradas inválidas
@pytest.mark.parametrize("partidas", [0, 1, 3])
def test_duelo_pede_numero_par(partidas):
    with pytest.raises(ValueError, match="par"):
        duelo(ao_acaso, ao_acaso, Damas, partidas, 1)


def test_sem_volta_ou_com_a_partida_acabada():
    with pytest.raises(ValueError, match="ao menos uma volta"):
        cresce(Xadrez(), 0, random.Random(1))
    with pytest.raises(ValueError, match="ao menos uma volta"):
        cresce(segue("f2f3 e7e5 g2g4 d8h4"), 10, random.Random(1))
