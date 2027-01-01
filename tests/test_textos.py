"""Aula 23: os pedaços, os vetores, a medida e as dúvidas da turma."""

import math

import pytest

from laboratorio import textos
from laboratorio.textos import (acertos, aprende_juncoes, busca, cola, companhias, contagem, cosseno, inteiro,
                                jeitos_de_ler, lugar, mistura, palavras, parecidas, pedacos, perguntas, pesado,
                                raridade, regras, remonta)

LIVRO = regras()
TEXTOS = [inteiro(r) for r in LIVRO]
JUNCOES = aprende_juncoes(TEXTOS, 800)
JEITOS = jeitos_de_ler(LIVRO)
PESADO = JEITOS["pesar pela raridade"]


# ---- o livro e as dúvidas

def test_o_livro_tem_os_dez_jogos():
    assert len(LIVRO) == 74
    assert len({r["jogo"] for r in LIVRO}) == 10
    assert all(r["texto"].strip() and r["titulo"].strip() for r in LIVRO)


def test_o_texto_das_regras_vem_sem_marcas_de_pagina():
    assert not [r["titulo"] for r in LIVRO if any(m in r["texto"] for m in ("**", "](", "{", ":::", "`", "|"))]


def test_cada_duvida_aponta_para_regras_que_existem():
    existem = {(r["jogo"], r["titulo"]) for r in LIVRO}
    assert len(perguntas()) == 24
    for d in perguntas():
        assert d["regras"] and all((d["jogo"], t) in existem for t in d["regras"])
        assert d["livro"] != d["casa"]


# ---- as palavras

def test_palavras_em_minusculas_sem_pontuacao_e_com_os_naipes():
    assert palavras("Truco! Vale 3, não 1: o 7♦.") == ["truco", "vale", "3", "não", "1", "o", "7", "♦"]


@pytest.mark.parametrize("texto", ["", "   ", "?!..."])
def test_texto_sem_palavra_nenhuma(texto):
    assert palavras(texto) == []
    assert pedacos(texto, JUNCOES) == []
    assert contagem(texto) == {}


# ---- os pedaços

def test_cola_da_esquerda_para_a_direita():
    assert cola(("a", "a", "a"), ("a", "a")) == ("aa", "a")
    assert cola(("a", "b", "c", "a", "b"), ("a", "b")) == ("ab", "c", "ab")
    assert cola(("a",), ("a", "b")) == ("a",)


def test_a_primeira_juncao_e_o_par_que_mais_aparece():
    # "_pato" três vezes e "_rato" uma: a+t e t+o aparecem quatro; no empate, a maior na ordem alfabética
    assert aprende_juncoes(["pato pato pato rato"], 1) == [("t", "o")]
    assert aprende_juncoes(["pato pato pato rato"], 2) == [("t", "o"), ("a", "to")]


def test_as_juncoes_contam_a_palavra_tantas_vezes_quantas_ela_aparece():
    assert aprende_juncoes(["oi oi oi bu ba"], 1) == [("o", "i")]


def test_as_juncoes_param_quando_nao_ha_mais_pares():
    assert len(aprende_juncoes(["oi"], 50)) == 2
    assert pedacos("oi", aprende_juncoes(["oi"], 50)) == ["_oi"]


def test_sem_juncoes_cada_letra_e_um_pedaco():
    assert aprende_juncoes(TEXTOS, 0) == []
    assert pedacos("dama", []) == ["_", "d", "a", "m", "a"]


def test_quantidade_negativa_de_juncoes():
    with pytest.raises(ValueError):
        aprende_juncoes(["oi"], -1)


def test_os_pedacos_da_aula():
    assert JUNCOES[:4] == [("_", "c"), ("_", "a"), ("_", "d"), ("_", "p")]
    assert pedacos("canastra", JUNCOES) == ["_canastra"]
    assert pedacos("descartável", JUNCOES) == ["_descart", "á", "vel"]
    assert pedacos("se os dois fizerem 21, quem ganha?", JUNCOES) == \
        ["_se", "_os", "_dois", "_fi", "z", "e", "rem", "_21", "_quem", "_ganha"]


@pytest.mark.parametrize("texto", ["a banca compra com menos de 17", "desengonçadíssimo", "7 ♦ e 10 ♣"])
def test_os_pedacos_remontam_o_texto(texto):
    assert remonta(pedacos(texto, JUNCOES)) == texto


def test_a_mesma_frase_custa_mais_em_ingles():
    """O livro é em português, e as junções também."""
    nossa = pedacos("os dois têm o mesmo total e a aposta volta", JUNCOES)
    deles = pedacos("both have the same total and the bet goes back", JUNCOES)
    assert (len(nossa), len(deles)) == (12, 29)


# ---- a medida

def test_cosseno_de_vetores_conhecidos():
    assert cosseno({"a": 1}, {"a": 5}) == pytest.approx(1)
    assert cosseno({"a": 1}, {"b": 1}) == 0
    assert cosseno({"a": 1, "b": 1}, {"a": 1}) == pytest.approx(1 / math.sqrt(2))
    assert cosseno({"a": 3, "b": 4}, {"a": 4, "b": 3}) == pytest.approx(24 / 25)


def test_cosseno_nao_depende_da_ordem_nem_do_tamanho():
    a, b = {"a": 1, "b": 2, "c": 3}, {"a": 2, "c": 1}
    assert cosseno(a, b) == pytest.approx(cosseno(b, a))
    assert cosseno(a, b) == pytest.approx(cosseno({k: 10 * x for k, x in a.items()}, b))


@pytest.mark.parametrize("a, b", [({}, {"a": 1}), ({"a": 1}, {}), ({}, {}), ({"a": 0.0}, {"a": 1})])
def test_cosseno_com_vetor_vazio_e_zero(a, b):
    assert cosseno(a, b) == 0


def test_contagem():
    assert contagem("Peão captura peão") == {"peão": 2, "captura": 1}


# ---- a raridade

def test_raridade_de_quem_esta_em_todos_e_de_quem_esta_em_um():
    pesos = raridade(["a dama", "a torre", "a dama dama", "a"])
    assert pesos["a"] == 0
    assert pesos["torre"] == pytest.approx(math.log(4))
    assert pesos["dama"] == pytest.approx(math.log(2))      # conta textos, e não vezes


def test_raridade_aceita_um_gerador():
    assert raridade(t for t in ["a b", "a"]) == pytest.approx({"a": 0, "b": math.log(2)})


def test_pesado_multiplica_e_esquece_o_que_o_livro_nao_usa():
    assert pesado("dama dama comer", {"dama": 1.5}) == {"dama": 3.0}


def test_o_bispo_ataca_a_dama_e_o_contrario_sao_o_mesmo_vetor():
    for vetor in JEITOS.values():
        assert cosseno(vetor("o bispo ataca a dama"), vetor("a dama ataca o bispo")) == pytest.approx(1)


def test_o_nao_quase_nao_pesa():
    assert cosseno(PESADO("capturar é obrigatório"), PESADO("capturar não é obrigatório")) == pytest.approx(0.99, abs=0.005)


# ---- as companhias

def test_companhia_dos_dois_lados_dentro_da_janela():
    v = companhias(["um dois três quatro"], janela=1)
    assert set(v["dois"]) == {"um", "três"}
    assert set(v["um"]) == {"dois"}


def test_a_forca_e_o_que_passa_do_acaso():
    # juntas: a-b duas vezes de cada lado, a-c uma; total de 6 encontros
    v = companhias(["a b", "a b", "a c"], janela=1)
    assert v["a"]["b"] == pytest.approx(math.log2(2 * 6 / (3 * 2)))
    assert v["b"]["a"] == pytest.approx(v["a"]["b"])


def test_companhia_mais_fraca_que_o_acaso_fica_de_fora():
    v = companhias(["a a a a a a b", "b c c c c c c"], janela=1)
    assert "b" not in v["a"] or v["a"]["b"] > 0
    assert all(f > 0 for c in v.values() for f in c.values())
    assert "a" not in companhias(["a a a a a b", "b b b b b"], janela=1)["b"]


def test_quem_anda_junto_tanto_quanto_o_acaso_tambem_fica_de_fora():
    assert companhias(["a a"], janela=1) == {"a": {}}


def test_a_companhia_nao_passa_de_um_texto_para_outro():
    assert "c" not in companhias(["a b", "c d"], janela=5)["b"]


@pytest.mark.parametrize("janela", [0, -2])
def test_janela_invalida(janela):
    with pytest.raises(ValueError):
        companhias(["a b"], janela)


def test_torre_bispo_e_dama_andam_juntas():
    vetores = companhias(TEXTOS)
    todas = [p for t in TEXTOS for p in palavras(t)]
    comuns = [p for p in vetores if todas.count(p) >= 5]
    assert [p for p, _ in parecidas("torre", vetores, entre=comuns)] == ["bispo", "dama", "anda", "cavalo"]
    assert parecidas("torre", vetores, 1, entre=comuns)[0][1] == pytest.approx(0.47, abs=0.005)


def test_palavra_que_o_livro_nao_usa_nao_tem_vizinhas():
    assert parecidas("comer", companhias(TEXTOS)) == []


def test_mistura_soma_os_vetores_com_a_raridade():
    vetores = {"a": {"x": 3.0, "y": 4.0}, "b": {"x": 2.0}}
    assert mistura("a b b comer", vetores, {"a": 1.0, "b": 0.5}) == pytest.approx({"x": 0.6 + 1.0, "y": 0.8})
    assert mistura("comer", vetores, {}) == {}


# ---- perguntar ao livro

def test_a_pergunta_da_elisa():
    nota, r = busca("se os dois fizerem 21, quem ganha?", LIVRO, PESADO)[0]
    assert (r["jogo"], r["titulo"]) == ("21", "Quem ganha")
    assert nota == pytest.approx(0.36, abs=0.005)


def test_a_busca_devolve_todas_da_maior_para_a_menor():
    notas = [n for n, _ in busca("quanto vale o ás", LIVRO, PESADO)]
    assert len(notas) == 74
    assert notas == sorted(notas, reverse=True)


def test_com_as_palavras_de_casa_ele_responde_com_o_jogo_errado():
    _, r = busca("posso deixar de comer uma pedra?", LIVRO, PESADO)[0]
    assert r["jogo"] == "escopa" and "capturar não é obrigatório" in r["texto"]


def test_ele_responde_ate_sobre_marte():
    assert busca("como é o clima em Marte?", LIVRO, PESADO)[0][0] > busca("posso deixar de comer uma pedra?", LIVRO, PESADO)[0][0]


def test_lugar():
    livro = [{"jogo": "x", "titulo": "A", "texto": "bola azul"}, {"jogo": "x", "titulo": "B", "texto": "bola bola"},
             {"jogo": "y", "titulo": "B", "texto": "bola bola bola"}]
    duvida = {"jogo": "x", "regras": ["A"], "livro": "azul", "casa": "bola", "nada": "verde"}
    assert lugar(duvida, "livro", livro, contagem) == 1
    assert lugar(duvida, "casa", livro, contagem) == 3
    assert lugar(duvida, "nada", livro, contagem) is None
    assert lugar({**duvida, "jogo": "y", "regras": ["B"]}, "casa", livro, contagem) == 1
    assert lugar({**duvida, "regras": ["C"]}, "casa", livro, contagem) is None


@pytest.mark.parametrize("jeito, esperado", [
    ("contar palavras", (12, 0, 14, 5)),
    ("pesar pela raridade", (18, 2, 21, 9)),
    ("somar as companhias", (17, 3, 21, 10)),
])
def test_a_tabela_da_aula(jeito, esperado):
    assert tuple(acertos(j, LIVRO, JEITOS[jeito], ate) for ate in (1, 3) for j in ("livro", "casa")) == esperado


def test_o_programa_mostra_a_tabela(capsys, monkeypatch):
    monkeypatch.setattr("sys.argv", ["textos"])
    textos.principal()
    saida = capsys.readouterr().out
    assert "74 regras, 5113 palavras, 839 diferentes" in saida
    assert "descartável → _descart á vel" in saida
    assert "comer: não está no livro" in saida


def test_o_programa_responde_a_uma_pergunta(capsys, monkeypatch):
    monkeypatch.setattr("sys.argv", ["textos", "posso", "bater", "com", "uma", "canastra", "suja?"])
    textos.principal()
    linhas = capsys.readouterr().out.splitlines()
    assert linhas[0] == "0.42  buraco: Três enganos comuns"
    assert len(linhas) == 3
