import pytest

from laboratorio.mcts import caminhos, depois
from laboratorio.xadrez import INICIO, Xadrez, nome, segue


def lances(jogo):
    return {nome(lance) for lance in jogo.lances()}


# ---- as contagens que os motores de xadrez usam para se conferir (Chess Programming Wiki, "Perft Results")
@pytest.mark.parametrize("tabuleiro,vez,roques,contagens", [
    (INICIO, 1, "RDrd", (20, 400, 8902)),
    ("t...r..t/p.ppdpb./bc..pcp./...PC.../.p..P.../..C..D.p/PPPBBPPP/T...R..T", 1, "RDrd", (48, 2039)),
    ("......../..p...../...p..../RP.....t/.T...p.r/......../....P.P./........", 1, "", (14, 191, 2812)),
    ("t...r..t/Pppp.ppp/.b...cbC/cP....../BBP.P.../d....C../Pp.P..PP/T..D.TR.", 1, "rd", (6, 264, 9467)),
    ("tcbd.r.t/pp.Pbppp/..p...../......../..B...../......../PPP.CcPP/TCBDR..T", 1, "RD", (44, 1486)),
    ("t....tr./.pp.dppp/p.cp.c../..b.p.B./..B.P.b./P.CP.C../.PP.DPPP/T....TR.", 1, "", (46, 2079)),
])
def test_as_contagens_conhecidas(tabuleiro, vez, roques, contagens):
    jogo = Xadrez(tabuleiro, vez, roques)
    assert tuple(caminhos(jogo, n) for n in range(1, len(contagens) + 1)) == contagens


# ---- os fins de partida
def test_mate_do_louco():
    jogo = segue("f2f3 e7e5 g2g4 d8h4")
    assert jogo.xeque() and jogo.lances() == [] and jogo.resultado() == "pretas"


def test_mate_das_brancas():
    assert segue("e2e4 e7e5 d1h5 b8c6 f1c4 g8f6 h5f7").resultado() == "brancas"


def test_afogado_empata():
    jogo = Xadrez("r......./..D...../.R....../......../......../......../......../........", -1, "")
    assert not jogo.xeque() and jogo.resultado() == "empate"


def test_so_os_reis():
    assert Xadrez("r......./......../.R....../......../......../......../......../........", 1, "").resultado() == "empate"
    assert Xadrez("r......./......../.R....../......../......../......../......../.......P", 1, "").resultado() is None


def test_cinquenta_lances_de_cada_lado():
    jogo = segue("g1f3 g8f6")
    assert jogo.parado == 2 and depois(jogo, jogo.lances()[0]).parado in (0, 3)
    jogo.parado = 99
    assert jogo.resultado() is None
    cavalo = next(lance for lance in jogo.lances() if nome(lance) == "f3g1")
    assert depois(jogo, cavalo).resultado() == "empate"
    peao = next(lance for lance in jogo.lances() if nome(lance) == "e2e4")
    assert depois(jogo, peao).parado == 0


def test_captura_zera_a_conta():
    assert segue("g1f3 e7e5 f3e5").parado == 0


# ---- roque, en passant e promoção
def test_roque_pequeno_leva_a_torre():
    jogo = segue("e2e4 e7e5 g1f3 b8c6 f1c4 f8c5 e1g1")
    assert "".join(jogo.casas[60:]) == ".TR." and jogo.roques == "rd"


def test_roque_nao_passa_por_casa_atacada():
    aberto = "r......./......../......../......../......../......../......../T...R..T"
    assert {"e1g1", "e1c1"} <= lances(Xadrez(aberto, 1, "RD"))
    atacado = "r....t../......../......../......../......../......../......../T...R..T"
    assert "e1g1" not in lances(Xadrez(atacado, 1, "RD")) and "e1c1" in lances(Xadrez(atacado, 1, "RD"))


def test_torre_tomada_acaba_com_o_roque():
    jogo = Xadrez("t...r..t/......../......../......../......../......../......../T...R..T", 1, "RDrd")
    assert depois(jogo, next(x for x in jogo.lances() if nome(x) == "a1a8")).roques == "Rr"


def test_en_passant_so_no_lance_seguinte():
    jogo = segue("e2e4 a7a6 e4e5 d7d5")
    assert "e5d6" in lances(jogo)
    tomou = depois(jogo, next(x for x in jogo.lances() if nome(x) == "e5d6"))
    assert tomou.casas.count("p") == 7 and tomou.parado == 0
    assert "e5d6" not in lances(segue("e2e4 a7a6 e4e5 d7d5 a2a3 a6a5"))


def test_promocao_em_quatro_pecas():
    jogo = Xadrez("......../P......r/......../......../......../......../......../R.......", 1, "")
    promove = [lance for lance in jogo.lances() if lance[2]]
    assert {nome(lance) for lance in promove} == {"a7a8d", "a7a8t", "a7a8b", "a7a8c"}
    assert depois(jogo, promove[0]).casas[0] == promove[0][2]


# ---- entradas inválidas
def test_lance_que_nao_existe():
    with pytest.raises(ValueError, match="não permitido"):
        segue("e2e5")


@pytest.mark.parametrize("tabuleiro", ["r......R", INICIO.replace("R", "D"), INICIO.replace("r", ".")])
def test_tabuleiro_errado(tabuleiro):
    with pytest.raises(ValueError, match="um rei"):
        Xadrez(tabuleiro)
