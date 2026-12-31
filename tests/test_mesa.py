import pytest

from laboratorio.mesa import COSTUMES, FORTE, Ficha, caderno, fichas, gritos, joga, resumo, robos_novos, tabela, taxas

SO_COM_MANILHA = Ficha(10, 0.0, 10, 0.0)
SEMPRE = Ficha(0, 0.0, 0, 0.0)
NUNCA = Ficha(14, 0.0, 14, 0.0)


def mao(vez, maior, sim):
    return {"vez": vez, "maior": maior, "sim": sim}


def test_sessenta_fichas_com_os_tres_na_frente():
    robos = fichas()
    assert len(robos) == 60 and list(robos)[:4] == ["Ana", "Bruno", "Carla", "r04"]
    assert list(robos)[-1] == "r60"


def test_a_semente_refaz_as_fichas():
    assert fichas() == fichas(semente=2026) != fichas(semente=2027)


def test_os_costumes_somam_a_turma_inteira():
    assert sum(parte for parte, *_ in COSTUMES) == pytest.approx(1)


def test_sem_os_tres_nao_ha_turma():
    with pytest.raises(ValueError):
        fichas(2)
    assert list(fichas(3)) == ["Ana", "Bruno", "Carla"]


@pytest.mark.parametrize("blefe, paga", [(-0.1, 0), (1.1, 0), (0, -0.1), (0, 1.1)])
def test_chance_fora_de_zero_a_um(blefe, paga):
    with pytest.raises(ValueError):
        Ficha(9, blefe, 9, paga)


def test_as_chances_podem_ser_zero_e_um():
    assert Ficha(9, 0, 9, 1).paga == 1


def test_quem_so_fala_com_manilha():
    for semente in range(300):
        for vez in ("fala", "ouve"):
            jogada = joga(SO_COM_MANILHA, semente, vez)
            assert jogada["sim"] == (jogada["maior"] >= 10) and jogada["vez"] == vez


def test_a_carta_de_gritar_nao_e_a_de_aceitar():
    ficha = Ficha(0, 0.0, 14, 0.0)
    assert joga(ficha, 1, "fala")["sim"] and not joga(ficha, 1, "ouve")["sim"]


def test_o_blefe_so_vale_na_fala_e_o_pagar_so_quando_ouve():
    assert joga(Ficha(14, 1.0, 14, 0.0), 1, "fala")["sim"] and not joga(Ficha(14, 1.0, 14, 0.0), 1, "ouve")["sim"]
    assert joga(Ficha(14, 0.0, 14, 1.0), 1, "ouve")["sim"] and not joga(Ficha(14, 0.0, 14, 1.0), 1, "fala")["sim"]


def test_a_mao_e_a_mesma_para_qualquer_ficha():
    assert all(joga(SEMPRE, s)["maior"] == joga(NUNCA, s)["maior"] for s in range(50))


def test_a_chance_de_ter_manilha_em_tres_cartas():
    com = sum(joga(NUNCA, s)["maior"] >= 10 for s in range(20_000)) / 20_000
    assert com == pytest.approx(1 - 36 * 35 * 34 / (40 * 39 * 38), abs=0.01)


def test_o_zap_aparece():
    com = sum(joga(NUNCA, s)["maior"] == 13 for s in range(20_000)) / 20_000
    assert com == pytest.approx(3 / 40, abs=0.006)


def test_vez_que_nao_existe():
    with pytest.raises(ValueError):
        joga(SEMPRE, 1, "canta")


def test_o_caderno_alterna_falar_e_ouvir():
    jogadas = caderno({"x": SEMPRE}, 5)["x"]
    assert [m["vez"] for m in jogadas] == ["fala", "ouve", "fala", "ouve", "fala"]


def test_cada_robo_joga_maos_so_dele():
    livro = caderno({"x": NUNCA, "y": NUNCA}, 40, semente=0)
    assert livro["x"] != livro["y"]
    assert livro["x"] == [joga(NUNCA, n, "fala" if n % 2 else "ouve") for n in range(1, 41)]
    assert livro["y"][0] == joga(NUNCA, 41, "fala")


def test_caderno_curto_demais():
    with pytest.raises(ValueError):
        caderno({"x": SEMPRE}, 1)
    assert len(caderno({"x": SEMPRE}, 2)["x"]) == 2


def test_os_gritos_sao_so_os_da_vez_de_falar():
    assert gritos([mao("fala", 9, True), mao("fala", 2, False), mao("ouve", 9, True)]) == [mao("fala", 9, True)]


def test_o_resumo_na_conta():
    jogadas = [mao("fala", 9, True), mao("fala", 8, True), mao("fala", 3, True), mao("fala", 3, False),
               mao("ouve", 3, True), mao("ouve", 3, False), mao("ouve", 3, False), mao("ouve", 3, False)]
    r = resumo(jogadas)
    assert r == {"grita": 75, "blefa": pytest.approx(200 / 3), "aceita": 25}
    assert taxas(jogadas) == {"grita": 75, "aceita": 25}


def test_um_tres_nao_e_blefe():
    assert FORTE == 9
    assert resumo([mao("fala", 9, True), mao("ouve", 0, False)])["blefa"] == 0


@pytest.mark.parametrize("jogadas", [[], [mao("fala", 9, True)], [mao("ouve", 9, True)]])
def test_faltam_maos(jogadas):
    with pytest.raises(ValueError):
        taxas(jogadas)


def test_sem_gritos_nao_ha_blefe_para_contar():
    with pytest.raises(ValueError):
        resumo([mao("fala", 9, False), mao("ouve", 9, True)])


def test_a_tabela_tem_nome_e_os_tres_numeros():
    assert tabela({"x": [mao("fala", 9, True), mao("ouve", 0, False)]}) == [{"nome": "x", "grita": 100, "blefa": 0, "aceita": 0}]


def test_os_robos_novos_nao_sao_da_turma():
    novos = robos_novos(20)
    assert len(novos) == 20 and all(nome.startswith("r") for nome in novos)
    assert list(novos.values())[:5] != list(fichas().values())[3:8]


def test_o_bruno_nao_grita_so_com_o_zap():
    livro = caderno(fichas())
    do_bruno = gritos(livro["Bruno"])
    assert len(do_bruno) == 54 and sum(m["maior"] == 13 for m in do_bruno) == 13
    assert sum(m["maior"] < FORTE for m in do_bruno) == 4
    da_carla = gritos(livro["Carla"])
    assert (sum(m["maior"] < FORTE for m in da_carla), len(da_carla)) == (61, 162)
