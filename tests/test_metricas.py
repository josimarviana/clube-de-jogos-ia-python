import random

import pytest

from laboratorio.aprender import acerto
from laboratorio.clube import planilha, socios
from laboratorio.metricas import (Contas, com_os_dois, contas, cruzada, da_hora, do_tempo, fatias, main, media, parte,
                                  pc, por_grupo, tabela, vitorias)


class Diz:
    """Um modelo que lê a resposta numa coluna do exemplo."""
    rotulo = "venceu"

    def preve(self, e):
        return e["disse"]

    def chance(self, e):
        return e["chance"]


def exemplos(*pares):
    return [{"venceu": v, "disse": d} for v, d in pares]


@pytest.fixture(scope="module")
def clube():
    return planilha(socios())


@pytest.fixture(scope="module")
def seguinte():
    return planilha(socios(), 1_000, 2027)


@pytest.fixture(scope="module")
def hora(clube):
    return da_hora().treina(clube)


# as contas

def test_cada_casa_no_seu_lugar():
    lista = exemplos(*[(1, 1)] * 4, *[(0, 1)] * 3, *[(1, 0)] * 2, (0, 0))
    c = contas(Diz(), lista)
    assert c == Contas(vp=4, fp=3, fn=2, vn=1) == (4, 3, 2, 1)


def test_as_medidas_na_mao():
    c = Contas(vp=3, fp=2, fn=3, vn=12)
    assert c.acerto == 15 / 20 and c.precisao == 3 / 5 and c.revocacao == 3 / 6
    assert c.f1 == pytest.approx(2 * 0.6 * 0.5 / (0.6 + 0.5))


def test_o_f1_fica_perto_da_menor():
    c = Contas(vp=10, fp=0, fn=90, vn=0)
    assert c.precisao == 1 and c.revocacao == 0.1 and c.f1 == pytest.approx(0.1818, abs=1e-4)


def test_quem_nunca_diz_sim_nao_tem_precisao():
    c = contas(Diz(), exemplos((1, 0), (0, 0), (0, 0)))
    assert c.precisao is None and c.revocacao == 0 and c.f1 == 0 and c.acerto == 2 / 3


def test_sem_nenhum_sim_nao_ha_revocacao():
    c = contas(Diz(), exemplos((0, 0), (0, 1)))
    assert c.revocacao is None and c.precisao == 0
    assert contas(Diz(), exemplos((0, 0))).f1 is None


def test_o_sim_pode_ser_outro_rotulo():
    lista = exemplos((1, 1), (0, 1), (0, 0), (0, 0))
    assert contas(Diz(), lista, sim=0) == (2, 0, 1, 1)


def test_o_corte_entra_no_sim():
    lista = [{"venceu": 1, "chance": 0.3}, {"venceu": 0, "chance": 0.5}, {"venceu": 1, "chance": 0.5}]
    assert contas(Diz(), lista, corte=0.5) == (1, 1, 1, 0)
    assert contas(Diz(), lista, corte=0.3) == (2, 1, 0, 0)
    assert contas(Diz(), lista, corte=0.0) == (2, 1, 0, 0)


def test_sem_exemplos_nao_ha_contas():
    with pytest.raises(ValueError):
        contas(Diz(), [])


def test_parte_e_pc():
    assert parte(1, 4) == 0.25 and parte(0, 3) == 0 and parte(0, 0) is None
    assert pc(0.405) == "40.5%" and pc(None) == "—" and pc(0.0) == "0.0%"


# as fatias

def test_cada_exemplo_em_uma_fatia_so():
    lista = [{"n": i} for i in range(23)]
    partes = fatias(lista, 5, random.Random(1))
    assert sorted(len(p) for p in partes) == [4, 4, 5, 5, 5]
    assert sorted(e["n"] for p in partes for e in p) == list(range(23))


def test_as_fatias_sao_embaralhadas_e_a_semente_refaz():
    lista = [{"n": i} for i in range(20)]
    uma, outra = fatias(lista, 4, random.Random(1)), fatias(lista, 4, random.Random(2))
    assert uma == fatias(lista, 4, random.Random(1)) != outra
    assert [e["n"] for e in uma[0]] != [0, 4, 8, 12, 16]
    assert lista == [{"n": i} for i in range(20)]


def test_por_grupo_ninguem_se_divide(clube):
    partes = fatias(clube, 5, random.Random(3), "nome")
    nomes = [{e["nome"] for e in p} for p in partes]
    assert [len(n) for n in nomes] == [8] * 5 and len(set.union(*nomes)) == 40
    assert sum(len(p) for p in partes) == len(clube)


def test_os_grupos_sao_embaralhados(clube):
    assert fatias(clube, 5, random.Random(1), "nome") != fatias(clube, 5, random.Random(2), "nome")


def test_soltas_os_nomes_se_repetem(clube):
    partes = fatias(clube, 5, random.Random(3))
    assert len({e["nome"] for e in partes[0]} & {e["nome"] for e in partes[1]}) > 30


@pytest.mark.parametrize("k", [0, 1, 4])
def test_fatias_demais_ou_de_menos(k):
    with pytest.raises(ValueError):
        fatias([{"n": 1}, {"n": 2}, {"n": 2}], k, random.Random(1))


def test_o_limite_conta_os_grupos():
    lista = [{"n": 1}, {"n": 2}, {"n": 2}]
    assert len(fatias(lista, 3, random.Random(1))) == 3
    with pytest.raises(ValueError, match="de 2 a 2"):
        fatias(lista, 3, random.Random(1), "n")


# a validação cruzada

class Espia:
    """Guarda o que viu no treino e reclama se a prova já foi vista."""
    rotulo = "venceu"
    criados = []

    def treina(self, treino):
        self.vistos = {e["partida"] for e in treino}
        Espia.criados.append(self)
        return self

    def preve(self, e):
        assert e["partida"] not in self.vistos
        return e["venceu"]


def test_a_prova_nunca_esta_no_treino(clube):
    Espia.criados = []
    assert cruzada(Espia, clube, 5) == [1, 1, 1, 1, 1]
    assert len(set(map(id, Espia.criados))) == 5
    assert all(len(m.vistos) == 960 for m in Espia.criados)


def test_decorar_o_nome_so_serve_para_quem_ja_se_conhece(clube, seguinte):
    novos = planilha(socios(2076, 40, 41), 1_000, 2028)
    soltas, inteiras = media(cruzada(tabela("nome"), clube)), media(cruzada(tabela("nome"), clube, grupo="nome"))
    nome = tabela("nome")().treina(clube)
    assert soltas == pytest.approx(0.712, abs=0.001) and acerto(nome, seguinte) == 0.749
    assert inteiras == pytest.approx(0.614, abs=0.001) and acerto(nome, novos) == 0.604
    assert acerto(tabela()().treina(clube), novos) == 0.604


def test_a_tabela_maior_acerta_mais_no_treino_e_menos_na_prova(clube):
    pequena, grande = tabela("nome"), tabela("nome", "hora", "brancas")
    assert acerto(grande().treina(clube), clube) > acerto(pequena().treina(clube), clube) + 0.09
    assert media(cruzada(grande, clube)) < media(cruzada(pequena, clube))


# a hora e o tempo de clube

def test_a_noite_perde_mais_ate_separar_os_iniciantes(clube):
    turno, dois = vitorias(clube, "noite"), vitorias(clube, "noite", "iniciante")
    assert turno[(0,)] == (563, pytest.approx(0.520, abs=0.001)) and turno[(1,)] == (637, pytest.approx(0.267, abs=0.001))
    assert [dois[0, i][1] - dois[1, i][1] for i in (0, 1)] == [pytest.approx(-0.111, abs=0.001), pytest.approx(0.033, abs=0.001)]
    assert sum(n for n, _ in dois.values()) == 1_200


def test_o_peso_da_hora_encolhe(clube, hora):
    dois = com_os_dois().treina(clube)
    assert hora.pesos[0] == pytest.approx(-0.46, abs=0.01)
    assert dois.pesos[0] == pytest.approx(0.10, abs=0.01) and dois.pesos[1] == pytest.approx(-1.01, abs=0.01)


def test_o_modelo_da_hora_nao_acha_vitoria_de_noite(hora, seguinte):
    c = por_grupo(hora, seguinte, "noite")
    assert list(c) == [0, 1]
    assert c[1] == (0, 0, 125, 410) and c[1].acerto > c[0].acerto and c[0] == (136, 98, 118, 113)
    assert contas(hora, seguinte) == tuple(map(sum, zip(*c.values())))


def test_a_carla_venceu_as_cinco_da_noite(clube, hora):
    carla = [e for e in clube if e["nome"] == "Carla" and e["noite"]]
    assert contas(hora, carla) == (0, 0, 5, 0)


def test_o_outro_modelo_erra_os_iniciantes(clube, seguinte):
    c = por_grupo(do_tempo().treina(clube), seguinte, "iniciante")
    assert c[0].revocacao == 1 and c[1] == (0, 0, 69, 440)


def test_a_turma_muda_de_hora_e_o_modelo_da_hora_cai(clube, hora):
    trocada = planilha(socios(), 1_000, 2027, turma="tarde")
    assert contas(hora, trocada).acerto == 0.495
    assert contas(do_tempo().treina(clube), trocada) == contas(do_tempo().treina(clube), planilha(socios(), 1_000, 2027))


def test_corte_menor_acha_mais_e_erra_mais(hora, seguinte):
    c = [contas(hora, seguinte, corte=x) for x in (0.2, 0.3, 0.4, 0.5, 0.6)]
    revocacoes = [x.revocacao for x in c]
    assert revocacoes == sorted(revocacoes, reverse=True) and c[0].precisao < 0.4 < 0.52 < min(x.precisao for x in c[2:])
    assert c[3] == contas(hora, seguinte)


def test_o_programa_mostra_tudo(capsys):
    main()
    saida = capsys.readouterr().out
    assert "1200 partidas, 40 sócios; venceram 38.6%" in saida and "(136, 98, 243, 523)" in saida
