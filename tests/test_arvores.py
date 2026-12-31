import random
from functools import lru_cache

import pytest

from laboratorio.arvores import (ATRIBUTOS, MINIMO, Arvore, Floresta, aceita, da_mesa, escolhe_fundura, importancia,
                                 melhor_pergunta, mistura, partes, quedas, saldo)
from laboratorio.avaliar import Media, Regressao, erro_tipico

# só ganha quem tem x alto E y alto: a soma não resolve, duas perguntas resolvem
JUNTOS = [{"x": x, "y": y, "venceu": int(x >= 3 and y >= 2)} for x in range(6) for y in range(6)]
# seis mãos para a conta de papel
SEIS = [{"a": a, "b": b, "venceu": v} for a, b, v in [(1, 1, 0), (1, 2, 0), (1, 1, 1), (2, 2, 1), (2, 1, 1), (2, 2, 1)]]


@lru_cache
def tudo():
    return partes()


@lru_cache
def arvore(fundura):
    return Arvore(fundura=fundura).treina(tudo()[0])


@lru_cache
def floresta(minimo=1):
    return Floresta(minimo=minimo).treina(tudo()[0])


# ---- a mistura e a pergunta

def test_a_mistura_e_p_vezes_1_menos_p():
    assert mistura([1, 1, 1]) == mistura([0]) == 0
    assert mistura([0, 1]) == 0.25
    assert mistura([0, 0, 0, 1]) == pytest.approx(0.25 * 0.75)


def test_a_mistura_serve_para_numeros():
    assert mistura([1, 0.5, 0]) == pytest.approx(1 / 6)


def test_a_melhor_pergunta_na_conta_de_papel():
    # 4 em 6: 0,2222. a >= 2 separa três ganhas de (0, 0, 1), que têm mistura 2/9: sobra 1/9
    queda, atributo, corte = melhor_pergunta(SEIS, ("b", "a"))
    assert (atributo, corte) == ("a", 2) and queda == pytest.approx(2 / 9 - 1 / 9)


def test_a_queda_e_a_mistura_de_antes_menos_a_de_depois():
    exemplos = tudo()[0][:400]
    queda, a, corte = melhor_pergunta(exemplos, ATRIBUTOS)
    lados = [[e["venceu"] for e in exemplos if (e[a] >= corte) == lado] for lado in (True, False)]
    depois = sum(len(lado) * mistura(lado) for lado in lados) / len(exemplos)
    assert queda == pytest.approx(mistura(e["venceu"] for e in exemplos) - depois)


def test_nenhuma_pergunta_vence_a_escolhida():
    exemplos = tudo()[0][:200]
    queda, *_ = melhor_pergunta(exemplos, ATRIBUTOS)
    antes = mistura(e["venceu"] for e in exemplos)
    for a in ATRIBUTOS:
        for corte in sorted({e[a] for e in exemplos})[1:]:
            lados = [[e["venceu"] for e in exemplos if (e[a] >= corte) == lado] for lado in (True, False)]
            assert antes - sum(len(x) * mistura(x) for x in lados) / 200 <= queda + 1e-9


def test_sem_nada_a_separar_nao_ha_pergunta():
    assert melhor_pergunta([{"x": 1, "venceu": 1}, {"x": 2, "venceu": 1}], ("x",)) is None
    assert melhor_pergunta([{"x": 1, "venceu": 0}, {"x": 1, "venceu": 1}], ("x",)) is None


def test_o_minimo_vale_para_os_dois_lados():
    um_so = [{"x": x, "venceu": int(x == 0)} for x in range(10)]
    assert melhor_pergunta(um_so, ("x",))[2] == 1
    assert melhor_pergunta(um_so, ("x",), minimo=3)[2] == 3
    outro = [{"x": x, "venceu": int(x == 9)} for x in range(10)]
    assert melhor_pergunta(outro, ("x",), minimo=3)[2] == 7
    assert melhor_pergunta(um_so, ("x",), minimo=6) is None


# ---- a árvore

def test_duas_perguntas_resolvem_o_que_a_soma_nao_resolve():
    modelo = Arvore(("x", "y")).treina(JUNTOS)
    assert all(modelo.preve(e) == e["venceu"] for e in JUNTOS)
    assert modelo.folhas() == 3


def test_a_fundura_limita_as_perguntas():
    for f in (0, 1, 2, 4):
        assert max(fundo for fundo, _ in Arvore(fundura=f).treina(tudo()[0][:500]).nos()) == f
    assert Arvore(fundura=0).treina(SEIS_COM_TUDO).preve(SEIS_COM_TUDO[0]) == pytest.approx(4 / 6)


SEIS_COM_TUDO = [{**dict.fromkeys(ATRIBUTOS, 0), "maior": e["a"], "menor": e["b"], "venceu": e["venceu"]} for e in SEIS]


def test_a_folha_tem_ao_menos_o_minimo():
    modelo = Arvore(minimo=20).treina(tudo()[0][:500])
    assert min(no["n"] for _, no in modelo.nos()) >= 20


def test_os_filhos_dividem_os_exemplos():
    for _, no in arvore(5).nos():
        if "atributo" in no:
            assert no["n"] == no["sim"]["n"] + no["nao"]["n"]


def test_o_caminho_explica_a_resposta():
    exemplo = {"primeira": -1, "maior": 9, "menor": 8, "sairam": 0, "tentos": 0}
    nos = arvore(2).caminho(exemplo)
    assert [(no.get("atributo"), no.get("corte")) for no in nos] == [("primeira", 0), ("menor", 5), (None, None)]
    assert nos[-1]["media"] == arvore(2).preve(exemplo)


def test_o_desenho():
    assert Arvore(("a", "b"), fundura=1).treina(SEIS).desenha() == "a >= 2?  (6)\n    sim: 1.00  (3)\n    não: 0.33  (3)"


def test_a_ordem_dos_exemplos_nao_importa():
    embaralhados = tudo()[0][:]
    random.Random(1).shuffle(embaralhados)
    assert Arvore(fundura=4).treina(embaralhados).desenha() == arvore(4).desenha()


def test_a_arvore_tambem_preve_numeros():
    degraus = [{"x": x, "pontos": 0.5 if x < 5 else 1} for x in range(10)]
    assert Arvore(("x",), "pontos").treina(degraus).preve({"x": 3}) == 0.5


# ---- a floresta

def test_a_floresta_e_a_media_das_arvores():
    modelo, exemplo = Floresta(quantas=5).treina(tudo()[0][:300]), tudo()[1][0]
    assert modelo.preve(exemplo) == pytest.approx(sum(a.preve(exemplo) for a in modelo.arvores) / 5)


def test_cada_arvore_ve_outro_sorteio():
    modelo = Floresta(quantas=5, sorteia=5, fundura=3).treina(tudo()[0][:300])
    assert all(a.raiz["n"] == 300 for a in modelo.arvores)
    assert len({a.desenha() for a in modelo.arvores}) == 5


def test_a_floresta_sorteia_os_atributos_de_cada_pergunta():
    modelo = Floresta(quantas=30, sorteia=1, fundura=2).treina(tudo()[0][:300])
    assert len({a.raiz["atributo"] for a in modelo.arvores}) >= 4
    dentro = {(a.raiz["atributo"], a.raiz["sim"].get("atributo")) for a in modelo.arvores}
    assert any(x != y for x, y in dentro)                # o sorteio é de novo em cada pergunta


def test_a_mesma_semente_da_a_mesma_floresta():
    treino, exemplo = tudo()[0][:300], tudo()[1][0]
    a, b, c = (Floresta(quantas=5, semente=s).treina(treino).preve(exemplo) for s in (1, 1, 2))
    assert a == b != c


# ---- decidir

def test_a_maquina_da_mesa_e_a_arvore_do_livro_3():
    def mao(maior, menor):
        return da_mesa({"maior": maior, "menor": menor})
    assert mao(13, 0) and mao(10, 0) and mao(9, 7)
    assert not mao(9, 6) and not mao(6, 6)


def test_aceitar_com_um_terco():
    assert MINIMO == pytest.approx(1 / 3)

    class Fixo:
        def __init__(self, p):
            self.p = p

        def preve(self, _):
            return self.p
    assert aceita(Fixo(0.34))({}) and not aceita(Fixo(0.33))({})


def test_o_saldo_na_conta():
    mao = [{"fim": "ganhou"}, {"fim": "perdeu"}, {"fim": "perdeu"}, {"fim": "ninguém"}]
    assert saldo(lambda e: True, mao) == -75
    assert saldo(lambda e: False, mao) == -100


# ---- os números da aula

def test_os_numeros_dos_gritos():
    treino, valida, teste = tudo()
    assert [len(p) for p in tudo()] == [3_000, 2_000, 20_000]
    assert len({e["semente"] for p in tudo() for e in p}) == 25_000
    assert saldo(da_mesa, teste) == pytest.approx(-83.2, abs=0.05)
    assert saldo(lambda e: True, teste) == pytest.approx(-43.3, abs=0.05)


def test_a_primeira_pergunta_e_quem_levou_a_vaza():
    nos = dict(zip(("raiz", "sim"), (no for _, no in arvore(1).nos())))
    assert (nos["raiz"]["atributo"], nos["raiz"]["corte"]) == ("primeira", 0)


def test_quem_ganhou_olha_a_maior_e_quem_perdeu_a_menor():
    raiz = arvore(2).raiz
    assert (raiz["sim"]["atributo"], raiz["sim"]["corte"]) == ("maior", 6)
    assert (raiz["nao"]["atributo"], raiz["nao"]["corte"]) == ("menor", 5)


def test_a_arvore_funda_decora():
    treino, valida, _ = tudo()
    assert arvore(None).folhas() == 847
    assert erro_tipico(arvore(None), treino) == pytest.approx(0.203, abs=5e-4)
    assert erro_tipico(arvore(None), valida) == pytest.approx(0.487, abs=5e-4)


def test_a_validacao_escolhe_a_fundura():
    melhor, erros = escolhe_fundura(*tudo()[:2])
    assert melhor == 5 and dict((f, e) for e, f in erros)[5] == pytest.approx(0.377, abs=5e-4)


def test_a_arvore_e_a_floresta_no_teste():
    teste = tudo()[2]
    assert erro_tipico(Media("venceu").treina(tudo()[0]), teste) == pytest.approx(0.495, abs=5e-4)
    assert erro_tipico(arvore(None), teste) == pytest.approx(0.479, abs=5e-4)
    assert erro_tipico(arvore(5), teste) == pytest.approx(0.361, abs=5e-4)
    assert saldo(aceita(arvore(5)), teste) == pytest.approx(22.7, abs=0.05)


def test_a_soma_da_aula_16_tambem_da_conta_do_truco():
    soma = Regressao(ATRIBUTOS, "venceu").treina(tudo()[0])
    assert erro_tipico(soma, tudo()[2]) == pytest.approx(0.359, abs=5e-4)
    assert saldo(aceita(soma), tudo()[2]) == pytest.approx(24.3, abs=0.1)


def test_a_floresta_conserta_as_arvores_fundas():
    valida = tudo()[1]
    sozinhas = [erro_tipico(a, valida) for a in floresta().arvores[:5]]
    assert erro_tipico(floresta(), valida) == pytest.approx(0.383, abs=5e-4) and min(sozinhas) > 0.42


def test_a_importancia_embaralhada_descobre_o_que_nao_serve():
    subiu, queda = importancia(floresta(), tudo()[1]), quedas(floresta().arvores)
    assert max(subiu, key=subiu.get) == "primeira" and subiu["primeira"] == pytest.approx(0.192, abs=5e-4)
    assert abs(subiu["tentos"]) < 0.001 < 0.1 < queda["tentos"]
    assert sum(queda.values()) == pytest.approx(1)


def test_a_floresta_com_dez_na_folha():
    assert min(no["n"] for a in floresta(10).arvores for _, no in a.nos()) >= 10
    assert erro_tipico(floresta(10), tudo()[2]) == pytest.approx(0.358, abs=5e-4)


def test_a_queda_pesa_o_tamanho_do_no():
    # a >= 2 vale para as seis e cai 1/9; b >= 2 só para as três do lado do não, e cai lá 1/18
    queda = quedas([Arvore(("a", "b")).treina(SEIS)])
    assert queda["a"] == pytest.approx((1 / 9) / (1 / 9 + 1 / 18 / 2))


def test_embaralhar_nao_mexe_nos_exemplos():
    copia = [dict(e) for e in tudo()[1][:50]]
    importancia(arvore(2), copia)
    assert copia == tudo()[1][:50]


# ---- o que não dá

@pytest.mark.parametrize("modelo", [Arvore(), Floresta(quantas=2)])
def test_treina_antes_e_com_exemplos(modelo):
    with pytest.raises(ValueError, match="ainda não foi treinado"):
        modelo.preve(tudo()[0][0])
    with pytest.raises(ValueError, match="sem exemplos"):
        modelo.treina([])


def test_o_desenho_precisa_de_treino():
    with pytest.raises(ValueError, match="ainda não foi treinado"):
        Arvore().desenha()


def test_o_exemplo_precisa_dos_atributos():
    with pytest.raises(ValueError, match="não tem tentos"):
        arvore(2).preve({a: 0 for a in ATRIBUTOS if a != "tentos"})


@pytest.mark.parametrize("errado", [dict(atributos=()), dict(fundura=-1), dict(minimo=0), dict(sorteia=0), dict(sorteia=6)])
def test_arvore_impossivel(errado):
    with pytest.raises(ValueError):
        Arvore(**errado)


def test_floresta_sem_arvores():
    with pytest.raises(ValueError, match="ao menos uma árvore"):
        Floresta(quantas=0)


def test_nao_se_mede_sem_exemplos():
    with pytest.raises(ValueError, match="não há mistura"):
        mistura([])
    with pytest.raises(ValueError, match="medir sem exemplos"):
        saldo(da_mesa, [])
