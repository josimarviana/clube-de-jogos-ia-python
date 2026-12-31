import pytest

from laboratorio.clube import NOITE, planilha, socios


def test_quarenta_socios_metade_iniciante():
    lista = socios()
    assert len(lista) == 40 and sum(s["iniciante"] for s in lista) == 20
    assert [s["nome"] for s in lista[:6]] == ["Ana", "sócio 02", "Bruno", "sócio 04", "Carla", "sócio 06"]


def test_a_semente_refaz_os_socios_e_a_planilha():
    assert socios() == socios(2026) != socios(2027)
    lista = socios()
    assert planilha(lista) == planilha(lista, semente=2026) != planilha(lista, semente=2027)


def test_os_novos_tem_outros_nomes():
    novos = {s["nome"] for s in socios(2076, 40, 41)}
    assert len(novos) == 40 and not novos & {s["nome"] for s in socios()}


def test_os_antigos_sao_mais_fortes():
    lista = socios(quantos=400)
    forca = [sum(s["forca"] for s in lista if s["iniciante"] == i) / 200 for i in (0, 1)]
    assert forca == [pytest.approx(0.1, abs=0.12), pytest.approx(-2.0, abs=0.12)]


def test_a_forca_nao_vai_para_a_planilha():
    linha = planilha(socios(), 1)[0]
    assert list(linha) == ["partida", "nome", "iniciante", "hora", "noite", "brancas", "venceu"]
    assert linha["partida"] == 1


def test_a_noite_comeca_as_dezenove():
    linhas = planilha(socios())
    assert {e["hora"] for e in linhas if e["noite"]} == {19, 20, 21, 22} and NOITE == 19
    assert {e["hora"] for e in linhas if not e["noite"]} == {14, 15, 16, 17, 18}


def parte_da_noite(linhas, iniciante):
    noites = [e["noite"] for e in linhas if e["iniciante"] == iniciante]
    return sum(noites) / len(noites)


def test_os_iniciantes_jogam_na_hora_da_turma():
    lista = socios()
    de_noite, de_tarde = planilha(lista, 4_000), planilha(lista, 4_000, turma="tarde")
    assert [parte_da_noite(de_noite, i) for i in (0, 1)] == [pytest.approx(0.2, abs=0.03), pytest.approx(0.85, abs=0.03)]
    assert [parte_da_noite(de_tarde, i) for i in (0, 1)] == [pytest.approx(0.8, abs=0.03), pytest.approx(0.15, abs=0.03)]


def test_mudar_a_turma_de_hora_nao_muda_quem_vence():
    lista = socios()
    de_noite, de_tarde = planilha(lista), planilha(lista, turma="tarde")
    assert [e["venceu"] for e in de_noite] == [e["venceu"] for e in de_tarde]
    assert [e["noite"] for e in de_noite] == [1 - e["noite"] for e in de_tarde]


def test_comecar_com_as_brancas_ajuda():
    linhas = planilha(socios(), 8_000)
    parte = [sum(e["venceu"] for e in linhas if e["brancas"] == b) / sum(e["brancas"] == b for e in linhas) for b in (0, 1)]
    assert 0.04 < parte[1] - parte[0] < 0.13


def test_clube_vazio_e_turma_de_madrugada():
    with pytest.raises(ValueError):
        socios(quantos=0)
    with pytest.raises(ValueError):
        planilha(socios(), turma="madrugada")
