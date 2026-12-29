import random
from functools import lru_cache
from math import floor

import pandas as pd
import pytest

from laboratorio.arena import cuidado, esperado, grava, joga, na_moeda, quem_ganhou, temporada
from laboratorio.relacao import acertos, correlacao, le_temporada, margem_da_altura, por_faixa, reta, sobras

X, Y = [-2, -1, 0, 1, 2], [2, 4, 5, 6, 8]          # o exemplo da aula, que cabe na mão


@lru_cache
def cem(cor):
    return temporada(100, 2026, cor)


# ---- casos normais
def test_na_mao():
    assert correlacao(X, Y) == pytest.approx(14 / 200 ** 0.5)
    inclinacao, altura = reta(X, Y)
    assert inclinacao == pytest.approx(1.4) and altura == pytest.approx(5)
    assert [round(s, 6) for s in sobras(X, Y, 1.4, 5)] == [-0.2, 0.4, 0, -0.4, 0.2]


def test_nenhuma_reta_erra_menos():
    erro = lambda a, b: sum(s * s for s in sobras(X, Y, a, b))
    a, b = reta(X, Y)
    for da, db in ((0.01, 0), (-0.01, 0), (0, 0.01), (0, -0.01)):
        assert erro(a, b) < erro(a + da, b + db)


def test_a_margem_na_mao():
    """Sobras ao quadrado: 0,4. Dividido por 3 e por 5 pontos, a raiz, duas vezes."""
    assert margem_da_altura(X, Y) == pytest.approx(2 * (0.4 / 3 / 5) ** 0.5)


def test_a_margem_cobre_a_altura_verdadeira():
    rng, dentro = random.Random(2026), 0
    x = [rng.uniform(0, 10) for _ in range(50)]
    for _ in range(1_000):
        y = [3 + 2 * v + rng.gauss(0, 1) for v in x]
        dentro += abs(reta(x, y)[1] - 3) <= margem_da_altura(x, y)
    assert 0.93 < dentro / 1_000 < 0.97


def test_o_palpite_do_elo_e_o_da_arena():
    """A tabela da aula 25 do livro 4."""
    assert [round(esperado(d), 2) for d in (0, 100, 200, 400)] == [0.5, 0.64, 0.76, 0.91]


def test_quem_pensa_vence_quem_sorteia():
    rng = random.Random(2026)
    assert sum(joga(1, 16, rng)[0] == "pretas" for _ in range(20)) >= 19


def test_quem_ganhou_fica_com_as_brancas():
    venceu = {}
    for linha in cem(quem_ganhou):
        b, p = linha["brancas"], linha["pretas"]
        assert venceu.get(b, False) or not venceu.get(p, False)
        venceu[b], venceu[p] = linha["vencedor"] == "brancas", linha["vencedor"] == "pretas"


def test_a_conta_da_arena():
    """Refaz os cem Elos: todos vêm de 1200, o gravado é o de antes, e um ganha o que o outro perde."""
    elo = {}
    for linha in cem(na_moeda):
        b, p = linha["brancas"], linha["pretas"]
        assert (linha["elo_brancas"], linha["elo_pretas"]) == (elo.get(b, 1200), elo.get(p, 1200))
        ponto = {"brancas": 1, "empate": 0.5, "pretas": 0}[linha["vencedor"]]
        muda = floor(32 * (ponto - esperado(linha["elo_brancas"] - linha["elo_pretas"])) + 0.5)
        elo[b], elo[p] = linha["elo_brancas"] + muda, linha["elo_pretas"] - muda
    assert sum(elo.values()) == 1200 * len(elo) and max(elo.values()) > 1240


def test_a_mesma_semente_refaz_a_temporada():
    assert temporada(30, 2026) == cem(quem_ganhou)[:30]


def test_a_tabela_vai_e_volta(tmp_path):
    grava(cem(quem_ganhou), tmp_path / "arena.csv")
    t = le_temporada(tmp_path / "arena.csv", 40)
    assert len(t) == 60 and t["partida"].min() == 41
    assert (t["diferenca"] == t["elo_brancas"] - t["elo_pretas"]).all()
    assert set(t["pontos"]) <= {0, 0.5, 1} and t["pontos"].notna().all()


# ---- limites
def test_uma_reta_perfeita():
    assert correlacao(X, [3 * v - 7 for v in X]) == pytest.approx(1)
    assert correlacao(X, [-v for v in X]) == pytest.approx(-1)


def test_a_correlacao_nao_ve_curva():
    """y depende só de x, e a correlação é zero."""
    assert correlacao(X, [v * v for v in X]) == 0


def test_trocar_as_colunas_muda_a_reta_e_nao_a_correlacao():
    assert correlacao(X, Y) == pytest.approx(correlacao(Y, X))
    assert reta(X, Y)[0] * reta(Y, X)[0] == pytest.approx(correlacao(X, Y) ** 2)


def test_elo_igual_e_empate_ficam_fora_dos_acertos():
    t = pd.DataFrame({"diferenca": [0, 50, 50, -50, -50], "vencedor": ["brancas", "empate", "brancas", "brancas", "pretas"]})
    assert acertos(t) == (2, 3)


def test_as_faixas_vao_do_limite_de_baixo_ate_antes_do_proximo():
    t = pd.DataFrame({"diferenca": [-1, 0, 99, 100], "pontos": [0.0, 1.0, 0.0, 1.0]})
    f = por_faixa(t)
    assert f["partidas"].to_dict() == {-100: 1, 0: 2, 100: 1}
    assert f.loc[0, "pontos"] == 0.5


def test_o_primeiro_sorteia_tudo_e_o_ultimo_pensa_em_tudo():
    assert (cuidado(1), cuidado(16)) == (0, 1)


# ---- casos inválidos
def test_colunas_que_nao_servem():
    for x, y in (([1, 2], [1]), ([3, 3, 3], [1, 2, 3]), ([], [])):
        for conta in (correlacao, reta):
            with pytest.raises(ValueError):
                conta(x, y)
    with pytest.raises(ValueError):
        correlacao([1, 2, 3], [5, 5, 5])


def test_reta_com_dois_pontos_nao_tem_margem():
    with pytest.raises(ValueError):
        margem_da_altura([1, 2], [3, 4])


def test_temporada_vazia():
    with pytest.raises(ValueError):
        temporada(0, 2026)
