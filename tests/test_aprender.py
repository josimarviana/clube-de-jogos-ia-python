import random
from collections import Counter

import pytest

from laboratorio.aprender import Tabela, acerto, do_registro, maos, margem, sem_as_vistas, separa
from laboratorio.partidas import simula, uma_partida
from laboratorio.vinte_e_um import distribui, mao_de_21

EXEMPLOS = [{"cor": c, "lado": l, "vencedor": v} for c, l, v in [
    ("azul", "esq", "A"), ("azul", "esq", "A"), ("azul", "dir", "B"),
    ("rosa", "esq", "B"), ("rosa", "dir", "B"), ("rosa", "dir", "A"),
]]


# ---- o modelo de tabela
def test_cada_casa_fica_com_o_mais_comum():
    modelo = Tabela(["cor"]).treina(EXEMPLOS)
    assert modelo.regra == {("azul",): "A", ("rosa",): "B"}
    assert acerto(modelo, EXEMPLOS) == pytest.approx(4 / 6)


def test_sem_atributos_e_a_linha_de_base():
    modelo = Tabela().treina(EXEMPLOS + [{"cor": "azul", "lado": "esq", "vencedor": "B"}])
    assert modelo.regra == {(): "B"} and modelo.preve({"qualquer": 1}) == "B"


def test_casa_que_o_treino_nao_viu_fica_com_o_mais_comum():
    modelo = Tabela(["cor", "lado"]).treina(EXEMPLOS[:3])
    assert modelo.preve({"cor": "verde", "lado": "esq"}) == "A"


def test_mais_atributos_acertam_mais_no_treino():
    uma, duas = Tabela(["cor"]).treina(EXEMPLOS), Tabela(["cor", "lado"]).treina(EXEMPLOS)
    assert acerto(duas, EXEMPLOS) > acerto(uma, EXEMPLOS)


def test_decorar_acerta_tudo_no_treino_e_chuta_no_resto():
    partidas = list(simula("damas", 200, 2026))
    decorado = Tabela(["jogo", "semente"]).treina(partidas)
    assert acerto(decorado, partidas) == 1
    novas = list(simula("damas", 300, 5000))
    assert all(decorado.preve(p) == decorado.padrao for p in novas)


def test_o_rotulo_pode_ter_outro_nome():
    modelo = Tabela(["cor"], rotulo="lado").treina(EXEMPLOS)
    assert modelo.preve({"cor": "rosa"}) == "dir"


# ---- treino e teste
def test_separa_sem_perder_nem_repetir():
    treino, teste = separa(range(100), 0.25, random.Random(1))
    assert len(treino) == 75 and len(teste) == 25
    assert sorted(treino + teste) == list(range(100))


def test_separa_com_a_mesma_semente_da_o_mesmo_corte():
    assert separa(range(50), 0.2, random.Random(7)) == separa(range(50), 0.2, random.Random(7))


def test_separa_nao_mexe_na_lista_original():
    original = list(range(10))
    separa(original, 0.5, random.Random(1))
    assert original == list(range(10))


def test_tira_do_teste_o_que_o_treino_viu():
    ana, carla = list(simula("damas", 30, 2026)), list(simula("damas", 30, 2027))
    assert [p["semente"] for p in sem_as_vistas(ana, carla)] == [2057]


def test_a_mesma_semente_em_jogos_diferentes_nao_e_repetida():
    damas, vinte_e_um = [uma_partida("damas", 9)], [uma_partida("21", 9)]
    assert sem_as_vistas(damas, vinte_e_um) == vinte_e_um


def test_a_margem_cai_com_a_raiz_do_tamanho():
    assert margem(0.5, 100) == pytest.approx(0.1)
    assert margem(0.5, 10_000) == pytest.approx(0.01)
    assert margem(1, 50) == 0


# ---- o 21
def test_o_comeco_da_mao_e_o_mesmo_do_jogo():
    for semente in range(2027, 2127):
        registro = do_registro(semente)
        assert (registro["vencedor"], registro["lances"]) == mao_de_21(random.Random(semente))
        _, jogador, banca = distribui(random.Random(semente))
        assert registro["aberta"] == banca[0] and registro["fechada"] == banca[1]


def test_maos_e_registro_contam_a_mesma_mao():
    for mao in maos(200, 2026):
        registro = do_registro(mao["semente"])
        assert {k: mao[k] for k in registro} == registro


def test_a_soma_conta_o_as_como_onze_quando_cabe():
    for semente in range(2027, 3027):
        _, jogador, _ = distribui(random.Random(semente))
        if 1 in jogador and 10 in jogador:
            assert do_registro(semente)["soma"] == 21
            return
    pytest.fail("nenhuma mão com ás e dez em mil")


def test_distribui_nao_muda_nenhuma_mao_do_bruno():
    """As contagens da aula 3: banca 6.335, jogador 3.221, empate 444."""
    contas = Counter(r["vencedor"] for r in simula("21", 10_000, 2026))
    assert contas == {"banca": 6335, "jogador": 3221, "empate": 444}


def test_maos_seguem_as_sementes_do_bruno():
    lista = maos(20, 2026)
    assert [m["semente"] for m in lista] == list(range(2027, 2047))
    assert all(4 <= m["soma"] <= 21 and 1 <= m["aberta"] <= 10 for m in lista)


def test_com_21_nas_duas_cartas_o_jogador_nao_perde():
    vinte_e_um = [m for m in maos(3000, 2026) if m["soma"] == 21]
    assert vinte_e_um and all(m["vencedor"] != "banca" for m in vinte_e_um)


def test_a_soma_aprende_algo_que_vale_fora_do_treino():
    treino, teste = maos(3000, 2026), maos(3000, 9026)
    base = Tabela().treina(treino)
    soma = Tabela(["soma"]).treina(treino)
    assert acerto(soma, teste) > acerto(base, teste) + 0.02


def test_a_carta_fechada_acerta_mais_no_treino_do_que_no_teste():
    treino, teste = maos(3000, 2026), maos(3000, 9026)
    tudo = Tabela(["soma", "aberta", "fechada"]).treina(treino)
    assert acerto(tudo, treino) - acerto(tudo, teste) > 0.05


# ---- inválidos
def test_nao_treina_sem_exemplos():
    with pytest.raises(ValueError):
        Tabela(["cor"]).treina([])


def test_nao_preve_sem_treinar():
    with pytest.raises(ValueError):
        Tabela(["cor"]).preve({"cor": "azul"})


def test_exemplo_sem_o_atributo():
    with pytest.raises(ValueError, match="lado"):
        Tabela(["cor", "lado"]).treina([{"cor": "azul", "vencedor": "A"}])


def test_nao_mede_sem_exemplos():
    with pytest.raises(ValueError):
        acerto(Tabela().treina(EXEMPLOS), [])


@pytest.mark.parametrize("fracao", [0, 1, -0.2, 1.5])
def test_parte_do_teste_fora_de_zero_a_um(fracao):
    with pytest.raises(ValueError):
        separa(range(10), fracao, random.Random(1))
