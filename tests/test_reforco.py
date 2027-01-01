import random

import pytest

from laboratorio.reforco import (ABERTAS, BARALHO, PARAR, PEDIR, PRONTAS, Aprendiz, basica, cartas, desenha, estado,
                                 estados, final_da_banca, joga, main, regra, saldo, sem, so_nao_estourar,
                                 valor_da_mao, valor_de_parar, valor_exato)
from laboratorio.vinte_e_um import distribui, pontos


def sempre(acao):
    return lambda onde: acao


@pytest.fixture(scope="module")
def tabela():
    return basica()


@pytest.fixture(scope="module")
def treinado():
    return Aprendiz().treina(60_000)


# o estado e a recompensa

def test_o_dezesseis_da_carla():
    assert estado([10, 6], 10) == (16, False, 10)


def test_o_as_valendo_onze_muda_o_estado():
    assert estado([1, 5], 10) == (16, True, 10)
    assert estado([1, 5, 10], 10) == (16, False, 10)


def test_sao_260_situacoes_diferentes():
    todas = estados()
    assert len(todas) == len(set(todas)) == 260
    assert {aberta for _, _, aberta in todas} == set(range(1, 11))


def test_toda_mao_jogada_cai_numa_situacao_da_lista():
    rng, todas = random.Random(3), set(estados())
    for _ in range(3_000):
        decisoes, _ = joga(lambda onde: rng.choice((PEDIR, PARAR)), rng)
        assert {onde for onde, _ in decisoes} <= todas


@pytest.mark.parametrize("jogador, banca, ganho", [(20, 19, 1), (19, 20, -1), (18, 18, 0), (12, 22, 1), (21, 21, 0),
                                                   (22, 26, -1), (22, 17, -1)])
def test_a_recompensa(jogador, banca, ganho):
    assert saldo(jogador, banca) == ganho


# uma mão

def test_quem_para_decide_uma_vez_so():
    for semente in range(200):
        decisoes, ganho = joga(sempre(PARAR), random.Random(semente))
        assert len(decisoes) <= 1 and ganho in (-1, 0, 1)


def test_quem_sempre_pede_so_para_no_21_ou_no_estouro():
    for semente in range(300):
        decisoes, ganho = joga(sempre(PEDIR), random.Random(semente))
        assert all(acao == PEDIR for _, acao in decisoes)
        somas = [soma for (soma, as11, _), _ in decisoes]
        assert max(somas, default=0) < 21


def test_com_21_nas_duas_cartas_nao_ha_o_que_decidir():
    vazias = [joga(sempre(PEDIR), random.Random(s)) for s in range(400)]
    assert any(not decisoes and ganho >= 0 for decisoes, ganho in vazias)
    assert all(ganho >= 0 for decisoes, ganho in vazias if not decisoes)


def test_a_banca_mostra_a_mesma_carta_a_mao_toda():
    for semente in range(200):
        decisoes, _ = joga(sempre(PEDIR), random.Random(semente))
        assert len({aberta for (_, _, aberta), _ in decisoes}) <= 1


def test_o_jogador_ve_a_primeira_carta_da_banca():
    for semente in range(200):
        _, jogador, banca = distribui(random.Random(semente))
        decisoes, _ = joga(sempre(PARAR), random.Random(semente))
        assert decisoes == ([(estado(jogador, banca[0]), PARAR)] if pontos(jogador) < 21 else [])


def test_o_sorteio_concorda_com_a_conta():
    rng, maos = random.Random(5), 30_000
    politica = regra(PRONTAS["pedir até 17, como a banca"])
    media = sum(joga(politica.get, rng)[1] for _ in range(maos)) / maos
    assert media == pytest.approx(valor_exato(politica), abs=0.02)


def test_a_recompensa_pode_ser_outra():
    for semente in range(200):
        _, ganho = joga(sempre(PEDIR), random.Random(semente), so_nao_estourar)
        assert ganho in (-1, 0)


# o aprendiz

def test_toda_decisao_da_mao_recebe_a_mesma_recompensa():
    a = Aprendiz()
    mao = [((12, False, 10), PEDIR), ((16, False, 10), PEDIR), ((20, False, 10), PARAR)]
    a.anota(mao, 1)
    assert [a.media[par] for par in mao] == [1, 1, 1]


def test_a_media_anda_um_pouco_de_cada_vez():
    a, par = Aprendiz(), ((16, False, 10), PEDIR)
    for ganho in (1, -1, -1, 0):
        a.anota([par], ganho)
    assert a.media[par] == pytest.approx(-0.25) and a.vezes[par] == 4


def test_sem_nada_anotado_ele_para():
    assert Aprendiz().melhor((16, False, 10)) == PARAR


def test_prefere_a_maior_media():
    a, onde = Aprendiz(explorar=0), (16, False, 10)
    a.anota([(onde, PARAR)], -1)
    assert a.melhor(onde) == a.escolhe(onde) == PEDIR
    a.anota([(onde, PEDIR)], -1)
    assert a.melhor(onde) == PARAR


def test_explorar_sempre_e_jogar_na_moeda():
    a, onde = Aprendiz(explorar=1), (16, False, 10)
    a.anota([(onde, PEDIR)], 1)
    assert sum(a.escolhe(onde) == PARAR for _ in range(4_000)) == pytest.approx(2_000, abs=150)


def test_explorar_um_em_dez_erra_de_proposito_um_em_vinte():
    a, onde = Aprendiz(explorar=0.1), (16, False, 10)
    a.anota([(onde, PEDIR)], 1)
    assert sum(a.escolhe(onde) == PARAR for _ in range(10_000)) == pytest.approx(500, abs=90)


def test_a_mesma_semente_aprende_a_mesma_coisa():
    assert Aprendiz(semente=8).treina(2_000).media == Aprendiz(semente=8).treina(2_000).media
    assert Aprendiz(semente=8).treina(2_000).media != Aprendiz(semente=9).treina(2_000).media


def test_treinar_em_duas_vezes_da_no_mesmo():
    partes = Aprendiz().treina(500).treina(1_500)
    assert partes.media == Aprendiz().treina(2_000).media and partes.maos == 2_000


def test_ele_aprende(treinado):
    politica = treinado.politica()
    assert len(politica) == 260
    assert valor_exato(politica) > valor_exato(regra(PRONTAS["pedir até 17, como a banca"]))
    assert politica[20, False, 10] == PARAR and politica[12, False, 10] == PEDIR


def test_sem_explorar_uma_tentativa_ruim_encerra_o_assunto():
    a = Aprendiz(explorar=0).treina(60_000)
    onde = (16, False, 10)
    assert min(a.vezes[onde, PEDIR], a.vezes[onde, PARAR]) < 5
    assert valor_exato(a.politica()) < -0.11


def test_a_recompensa_do_bruno_so_olha_o_estouro():
    assert [so_nao_estourar(meus, 20) for meus in (12, 21, 22)] == [0, 0, -1]


def test_quem_so_nao_quer_estourar_nunca_pede():
    politica = Aprendiz(recompensa=so_nao_estourar).treina(60_000).politica()
    assert set(politica.values()) == {PARAR}


@pytest.mark.parametrize("explorar", [-0.1, 1.1])
def test_explorar_e_uma_chance(explorar):
    with pytest.raises(ValueError, match="entre 0 e 1"):
        Aprendiz(explorar)


def test_zero_maos_nao_ensina_nada_e_menos_que_zero_nao_existe():
    a = Aprendiz().treina(0)
    assert a.maos == 0 and not a.media and set(a.politica().values()) == {PARAR}
    with pytest.raises(ValueError, match="negativa"):
        a.treina(-1)


# a conta

def test_o_baralho():
    assert sum(BARALHO) == 52 and sum(chance for _, chance in cartas(BARALHO)) == pytest.approx(1)
    assert sem(BARALHO, 1, 10, 10) == (3,) + (4,) * 8 + (14,)
    assert 1 not in dict(cartas(sem(BARALHO, 1, 1, 1, 1)))


@pytest.mark.parametrize("repoe", [False, True])
def test_a_banca_sempre_acaba_em_algum_lugar(repoe):
    for aberta in ABERTAS:
        assert sum(final_da_banca(sem(BARALHO, aberta), aberta, aberta == 1, repoe)) == pytest.approx(1)


def test_a_banca_para_com_17_mesmo_com_o_as():
    assert final_da_banca(BARALHO, 7, True) == (1, 0, 0, 0, 0, 0)
    assert final_da_banca(BARALHO, 17, True) == (1, 0, 0, 0, 0, 0)
    assert final_da_banca(BARALHO, 26, False) == (0, 0, 0, 0, 0, 1)


def test_a_banca_com_16_e_uma_carta_por_valor():
    chances = final_da_banca(BARALHO, 16, False)
    assert chances == pytest.approx((1 / 13,) * 5 + (8 / 13,))


def test_repor_a_carta_muda_a_conta():
    so_ases = (4,) + (0,) * 9
    assert final_da_banca(so_ases, 14, True) != final_da_banca((4, 4) + (0,) * 8, 14, False)
    assert final_da_banca((1, 1) + (0,) * 8, 15, False, repoe=True)[0] == pytest.approx(0.5 + 0.25)
    assert final_da_banca((1, 1) + (0,) * 8, 14, False, repoe=True)[0] == pytest.approx(0.25 + 0.25 + 0.125)
    assert final_da_banca((1, 1) + (0,) * 8, 15, False)[0] == pytest.approx(0.5)


def test_parar_com_20_e_bom_e_com_12_e_ruim():
    resto = sem(BARALHO, 10)
    assert valor_de_parar(resto, 20, 10) > 0.4 > -0.5 > valor_de_parar(resto, 12, 10)
    assert valor_de_parar(resto, 12, 10) == valor_de_parar(resto, 16, 10)


def test_a_resposta_da_carla(tabela):
    pedir = valor_da_mao(tabela, (10, 6), 10, primeira=PEDIR)
    parar = valor_da_mao(tabela, (10, 6), 10, primeira=PARAR)
    assert pedir == pytest.approx(-0.540, abs=5e-4) and parar == pytest.approx(-0.580, abs=5e-4)


def test_a_troca_vale_so_na_primeira_decisao():
    para = regra(PRONTAS["parar sempre"])
    resto = sem(BARALHO, 10, 10, 6)
    uma_carta = sum(c * (valor_de_parar(sem(resto, k), 16 + k, 10) if k < 6 else -1) for k, c in cartas(resto))
    assert valor_da_mao(para, (10, 6), 10, primeira=PEDIR) == pytest.approx(uma_carta)


# a estratégia básica e as outras

def test_a_estrategia_basica(tabela):
    dura = {16: "7 8 9 10 1", 15: "7 8 9 10 1", 14: "7 8 9 10 1", 13: "7 8 9 10 1", 12: "2 3 7 8 9 10 1", 17: "", 18: ""}
    for soma, pede in dura.items():
        assert {a for a in ABERTAS if tabela[soma, False, a] == PEDIR} == {int(x) for x in pede.split()}
    assert {a for a in ABERTAS if tabela[18, True, a] == PEDIR} == {9, 10, 1}
    assert all(tabela[17, True, a] == PEDIR and tabela[19, True, a] == PARAR for a in ABERTAS)
    assert all(tabela[11, False, a] == PEDIR for a in ABERTAS)


def test_trocar_uma_resposta_dela_nao_melhora(tabela):
    base = valor_exato(tabela)
    for onde in [(16, False, 6), (17, True, 7)]:
        outra = dict(tabela) | {onde: PARAR if tabela[onde] == PEDIR else PEDIR}
        assert valor_exato(outra) < base


def test_os_numeros_do_livro(tabela):
    vale = {nome: round(100 * valor_exato(regra(f)), 2) for nome, f in PRONTAS.items()}
    assert list(vale.values()) == [-18.34, -8.51, -8.01, -4.69]
    assert round(100 * valor_exato(tabela), 2) == -4.28


def test_a_regra_do_bruno():
    bruno = regra(PRONTAS["a regra do Bruno"])
    assert bruno[16, False, 6] == PARAR and bruno[16, False, 7] == PEDIR and bruno[16, True, 6] == PEDIR
    assert bruno[16, False, 1] == PEDIR and bruno[11, False, 6] == PEDIR and bruno[17, False, 10] == PARAR


def test_empate_que_perde_muda_a_tabela(tabela):
    outra = basica(lambda jogador, banca: -1 if jogador == banca else saldo(jogador, banca))
    assert outra[17, False, 1] == PEDIR and tabela[17, False, 1] == PARAR


def test_desenha(tabela):
    linhas = desenha(tabela).split("\n")
    assert linhas[0] == "banca   2  3  4  5  6  7  8  9 10  A" and len(linhas) == 10
    assert linhas[5] == "16      .  .  .  .  .  P  P  P  P  P"
    assert desenha(tabela, as11=True).split("\n")[3] == "18      .  .  .  .  .  .  .  P  P  P"


def test_o_programa_conta_a_historia(capsys):
    main(maos=20_000)
    tela = capsys.readouterr().out
    assert "pede em 0 das 260" in tela and "-4.28" in tela and "-0.540" in tela and "-0.580" in tela


def test_pontos_do_laboratorio_sao_os_do_livro_3():
    assert pontos([1, 10]) == 21 and pontos([1, 1]) == 12 and pontos([1, 6, 10]) == 17
