import json
from fractions import Fraction

import matplotlib.pyplot as plt
import pytest

from laboratorio import relatorio
from laboratorio.hipotese import valor_p
from laboratorio.relacao import acertos, le_temporada
from laboratorio.relatorio import (ACEITOS, br, brancas, conclui, digitados, estoura, impressao, lacunas,
                                   le_modelo, mudou, numeros, preenche, refaz)


@pytest.fixture(scope="module")
def pasta(tmp_path_factory):
    """Uma temporada pequena, para o teste não esperar."""
    p = tmp_path_factory.mktemp("relatorio")
    refaz(p, 200, 430)
    return p


# ---- casos normais
def test_duas_vezes_o_mesmo_relatorio(pasta, tmp_path):
    refaz(tmp_path, 200, 430)
    paginas = [preenche(le_modelo(), lacunas(numeros(p), p)) for p in (pasta, tmp_path)]
    assert paginas[0] == paginas[1]


def test_o_modelo_do_clube_pede_exatamente_o_que_se_calcula(pasta):
    pagina = preenche(le_modelo(), lacunas(numeros(pasta), pasta))
    assert "$" not in pagina and "não" in pagina
    assert "32 de 60 partidas" in pagina and "(53,3%)" in pagina


def test_os_numeros_do_clube_sao_os_das_aulas():
    n = json.loads(ACEITOS.read_text(encoding="utf-8"))
    assert (n["clube_brancas"], n["clube_decididas"]) == (32, 60)                # aula 8
    assert (n["elo_certos"], n["elo_total"]) == (1247, 1584)                     # aula 9
    assert (n["linhas"], n["partidas"]) == (30_020, 20_021)                      # aula 2
    assert br(n["maos_por_trinca"]) == "47" and n["estoura"] == 0.6              # aulas 6 e 4


def test_de_onde_vem_cada_numero(pasta):
    """Na temporada pequena, a turma joga 200 de cada: da Carla fica uma, e do mural, as vinte."""
    n = numeros(pasta)
    assert (n["linhas"], n["partidas"], n["com_lances"]) == (620, 421, 57)
    assert n["clube_p"] == pytest.approx(valor_p(32, 60))
    assert (n["elo_certos"], n["elo_total"]) == acertos(le_temporada(pasta / "arena.csv"))
    assert (n["elo_certos"], n["elo_total"]) != acertos(le_temporada(pasta / "arena-moeda.csv"))


def test_os_aceitos_tem_os_mesmos_nomes(pasta):
    assert set(json.loads(ACEITOS.read_text(encoding="utf-8"))) == set(numeros(pasta))


def test_estoura_como_na_aula_4():
    assert estoura(16, [10, 6]) == Fraction(3, 5)
    assert estoura(16, []) == Fraction(8, 13)


def test_escrito_em_portugues():
    assert [br(1247), br(0.605, 2), br(1_234_567.891, 1), br(-2.5, 1)] == ["1.247", "0,60", "1.234.567,9", "-2,5"]


def test_empate_nao_e_partida_decidida():
    assert brancas(["brancas", "empate", "pretas", "brancas"]) == (2, 3)


def test_a_frase_muda_com_o_numero():
    assert conclui(0.67) != conclui(0.047)


def test_a_figura_e_um_png_e_nao_fica_aberta(pasta):
    antes = len(plt.get_fignums())
    assert relatorio.figura(numeros(pasta)).startswith("iVBORw0KGgo")
    assert len(plt.get_fignums()) == antes


# ---- limites
def test_no_limite_ja_desconfia():
    """Como na aula 8: até 5%, incluindo o 5%."""
    assert conclui(0.05) == conclui(0.01) and conclui(0.0501) == conclui(0.9)


def test_a_impressao_ignora_o_sistema_e_ve_um_algarismo(tmp_path):
    a, b, c = (tmp_path / nome for nome in "abc")
    a.write_bytes(b"lances\n58\n71\n")
    b.write_bytes(b"lances\r\n58\r\n71\r\n")
    c.write_bytes(b"lances\n58\n17\n")
    assert impressao(a) == impressao(b) != impressao(c)
    assert len(impressao(a)) == 8


def test_o_ultimo_bit_nao_conta_como_mudanca():
    assert mudou({"x": 0.1 + 0.2}, {"x": 0.3}) == []
    assert mudou({"x": 0.301}, {"x": 0.3}) == [("x", 0.3, 0.301)]


def test_arquivo_velho_nao_e_aproveitado(pasta, tmp_path):
    for nome in ("partidas.csv", "arena.csv", "arena-moeda.csv"):
        (tmp_path / nome).write_text("coisa de ontem", encoding="utf-8")
    refaz(tmp_path, 200, 430)
    assert numeros(tmp_path) == numeros(pasta)


# ---- casos inválidos
def test_numero_digitado_nao_passa(tmp_path):
    assert digitados("<h2>Aula</h2><p>Foram 2.200 de $total, ou 53%.</p>") == ["2.200", "53"]
    assert digitados("<style>p { margin: 3px }</style><p>$total</p><code>python3</code>") == []
    modelo = tmp_path / "modelo.html"
    modelo.write_text("<p>As brancas venceram 97%.</p>", encoding="utf-8")
    with pytest.raises(ValueError, match="97"):
        le_modelo(modelo)


@pytest.mark.parametrize("textos", [{}, {"a": "1", "b": "2"}])
def test_lacuna_que_falta_ou_que_sobra(textos):
    with pytest.raises(ValueError, match="lacuna"):
        preenche("<p>$a</p>", textos)


def test_numero_novo_ou_sumido_tambem_e_mudanca():
    assert mudou({"a": 1, "novo": 2}, {"a": 1, "velho": 3}) == [("novo", None, 2), ("velho", 3, None)]


def test_o_comando_avisa_e_so_registra_se_pedir(pasta, tmp_path, monkeypatch, capsys):
    n, aceitos = numeros(pasta), tmp_path / "numeros.json"
    aceitos.write_text(json.dumps(n | {"elo_certos": 97}), encoding="utf-8")
    monkeypatch.setattr(relatorio, "ACEITOS", aceitos)
    monkeypatch.setattr(relatorio, "PASTA", tmp_path)
    monkeypatch.setattr(relatorio, "refaz", lambda: None)
    monkeypatch.setattr(relatorio, "numeros", lambda: n)
    monkeypatch.setattr(relatorio, "lacunas", lambda n, original=lacunas: original(n, pasta))
    monkeypatch.setattr("sys.argv", ["relatorio"])
    assert relatorio.main() == 1
    assert "MUDOU elo_certos: era 97" in capsys.readouterr().out
    assert json.loads(aceitos.read_text(encoding="utf-8"))["elo_certos"] == 97
    monkeypatch.setattr("sys.argv", ["relatorio", "--registra"])
    assert relatorio.main() == 0
    monkeypatch.setattr("sys.argv", ["relatorio"])
    assert relatorio.main() == 0
    assert "todos iguais" in capsys.readouterr().out
