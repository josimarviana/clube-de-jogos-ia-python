import random
from functools import lru_cache

import pytest

from laboratorio.aprender import Tabela, acerto
from laboratorio.arena import esperado, temporada
from laboratorio.classificar import (Logistica, Vizinhos, confusao, diferenca_de_pecas, escala_do_elo,
                                     escolhe_k, liga, mostra_confusao, padroniza, partes, sigmoide)
from laboratorio.damas import Damas

# dois atributos na mesma escala: brancas vencem quando a soma é positiva
PLANO = [{"x": x, "y": y, "vencedor": "brancas" if x + y > 0 else "pretas"}
         for x in range(-5, 6) for y in range(-5, 6) if x + y != 0]


@lru_cache
def pequena():
    return liga(partidas=60)


@lru_cache
def inteira():
    return liga()


@lru_cache
def no_elo(quantas=4_000, semente=15):
    """Partidas sorteadas com a própria conta do Elo: a diferença decide a chance das brancas."""
    rng = random.Random(semente)
    lista = []
    for _ in range(quantas):
        diferenca = rng.randint(-600, 600)
        lista.append({"elo": diferenca, "vencedor": "brancas" if rng.random() < esperado(diferenca) else "pretas"})
    return lista


# ---- o tabuleiro e a liga
def test_no_comeco_ninguem_tem_peca_a_mais():
    assert diferenca_de_pecas(Damas().casas) == 0


def test_a_dama_conta_como_uma_peca():
    casas = [0] * 33
    casas[1], casas[2], casas[30] = 2, 1, -2
    assert diferenca_de_pecas(casas) == 1


def test_a_liga_e_a_mesma_da_aula_9():
    linhas = temporada(60, 2026)
    exemplos = pequena()
    assert [e["vencedor"] for e in exemplos] == [l["vencedor"] for l in linhas]
    assert [e["elo"] for e in exemplos] == [l["elo_brancas"] - l["elo_pretas"] for l in linhas]
    assert [e["metade"] for e in exemplos] == [l["lances"] // 2 for l in linhas]


def test_o_elo_da_primeira_partida_e_igual_para_os_dois():
    assert pequena()[0]["elo"] == 0


def test_no_lance_1_as_pecas_ainda_estao_todas():
    assert {e["pecas"] for e in liga(lance=1, partidas=20)} == {0}


def test_um_lance_depois_do_fim_de_alguma_partida():
    with pytest.raises(ValueError, match="acabou no lance"):
        liga(lance=400, partidas=20)


def test_lance_zero_nao_existe():
    with pytest.raises(ValueError):
        liga(lance=0, partidas=5)


def test_as_partes_vem_em_ordem_e_sem_o_aquecimento():
    exemplos = [{"partida": n} for n in range(1, 2001)]
    treino, valida, teste = partes(exemplos)
    assert (len(treino), len(valida), len(teste)) == (800, 400, 400)
    assert treino[0]["partida"] == 401 and valida[0]["partida"] == 1201 and teste[0]["partida"] == 1601


def test_partes_fora_de_ordem():
    with pytest.raises(ValueError):
        partes([], aquecimento=400, validacao=300, teste=1600)


# ---- padronizar
def test_padronizado_tem_media_zero_e_desvio_um():
    escala = padroniza(PLANO, ["x"])
    modelo = Vizinhos(["x"], 1).treina(PLANO)
    valores = [modelo.ponto(e)[0] for e in PLANO]
    assert escala["x"][0] == pytest.approx(0)
    assert sum(valores) / len(valores) == pytest.approx(0)
    assert sum(v * v for v in valores) / len(valores) == pytest.approx(1)


def test_a_regua_vem_do_treino_e_nao_do_exemplo():
    modelo = Vizinhos(["x"], 1).treina([{"x": 0, "vencedor": "a"}, {"x": 10, "vencedor": "b"}])
    assert modelo.ponto({"x": 20}) == [3.0]


def test_atributo_que_nao_muda_nao_se_padroniza():
    with pytest.raises(ValueError, match="não muda"):
        padroniza([{"x": 1}, {"x": 1}], ["x"])


# ---- vizinhos próximos
def test_um_vizinho_decora_o_treino():
    assert acerto(Vizinhos(["x", "y"], 1).treina(PLANO), PLANO) == 1


def test_todos_os_vizinhos_e_a_linha_de_base():
    exemplos = PLANO + [{"x": 9, "y": 9, "vencedor": "brancas"}]
    modelo = Vizinhos(["x", "y"], len(exemplos)).treina(exemplos)
    assert {modelo.preve(e) for e in exemplos} == {Tabela().treina(exemplos).padrao}


def test_no_empate_fica_o_vizinho_mais_perto():
    exemplos = [{"x": 0, "vencedor": "a"}, {"x": 3, "vencedor": "b"}, {"x": 10, "vencedor": "c"}]
    assert Vizinhos(["x"], 2).treina(exemplos).preve({"x": 2}) == "b"


def test_sem_padronizar_o_numero_grande_manda():
    # o Elo varia em centenas, as peças em unidades; quem decide aqui são as peças
    rng = random.Random(3)
    exemplos = []
    for _ in range(300):
        elo, pecas = rng.randint(-300, 300), rng.randint(-3, 3) or 1
        exemplos.append({"elo": elo, "pecas": pecas, "vencedor": "brancas" if pecas > 0 else "pretas"})
    treino, teste = exemplos[:200], exemplos[200:]
    cru = Vizinhos(["elo", "pecas"], 5, padronizar=False).treina(treino)
    padronizado = Vizinhos(["elo", "pecas"], 5).treina(treino)
    assert acerto(padronizado, teste) > acerto(cru, teste) + 0.2


def test_k_menor_que_um():
    with pytest.raises(ValueError):
        Vizinhos(["x"], 0)


def test_k_pela_validacao_e_o_primeiro_no_empate():
    k, notas = escolhe_k(["x", "y"], PLANO, PLANO, ks=(1, 3))
    assert k == 1 and [n for n, _ in notas] == [1, 1]


# ---- regressão logística
def test_a_curva_em_s():
    assert sigmoide(0) == 0.5
    assert sigmoide(-1000) == pytest.approx(0) and sigmoide(1000) == pytest.approx(1)
    assert sigmoide(2) + sigmoide(-2) == pytest.approx(1)


def test_separa_o_plano_pela_soma():
    modelo = Logistica(["x", "y"], passos=500).treina(PLANO)
    assert acerto(modelo, PLANO) == 1
    assert modelo.pesos[0] == pytest.approx(modelo.pesos[1], rel=0.01)


def test_mais_elo_mais_chance():
    modelo = Logistica(["elo"]).treina(no_elo())
    chances = [modelo.chance({"elo": d}) for d in (-400, -100, 0, 100, 400)]
    assert chances == sorted(chances) and chances[2] == pytest.approx(0.5, abs=0.05)


def test_reencontra_os_400_do_elo():
    assert escala_do_elo(Logistica(["elo"]).treina(no_elo())) == pytest.approx(400, rel=0.1)


def test_sem_padronizar_a_mesma_conta_desanda():
    # o mesmo passo, com o Elo em centenas, salta por cima do fundo da ladeira
    padronizado = Logistica(["elo"]).treina(no_elo())
    cru = Logistica(["elo"], padronizar=False).treina(no_elo())
    assert cru.custo(no_elo()) > padronizado.custo(no_elo()) + 0.1


def test_mais_passos_erram_menos_no_treino():
    poucos, muitos = Logistica(["elo"], passos=3).treina(no_elo()), Logistica(["elo"], passos=100).treina(no_elo())
    assert muitos.custo(no_elo()) < poucos.custo(no_elo())


def test_o_nao_e_o_mais_comum_dos_outros():
    exemplos = [{"x": -1, "vencedor": "pretas"}, {"x": -2, "vencedor": "pretas"},
                {"x": -3, "vencedor": "empate"}, {"x": 2, "vencedor": "brancas"}]
    modelo = Logistica(["x"]).treina(exemplos)
    assert modelo.nao == "pretas" and modelo.preve({"x": -5}) == "pretas"


def test_logistica_precisa_dos_dois_lados():
    with pytest.raises(ValueError, match="com e sem"):
        Logistica(["x"]).treina([{"x": 1, "vencedor": "brancas"}, {"x": 2, "vencedor": "brancas"}])
    with pytest.raises(ValueError, match="com e sem"):
        Logistica(["x"]).treina([{"x": 1, "vencedor": "pretas"}, {"x": 2, "vencedor": "empate"}])


def test_escala_do_elo_so_com_o_elo_sozinho():
    with pytest.raises(ValueError):
        escala_do_elo(Logistica(["x", "y"]).treina(PLANO))


# ---- a matriz de confusão
def test_a_diagonal_sao_os_acertos():
    modelo = Vizinhos(["x"], 3).treina(PLANO)
    contas = confusao(modelo, PLANO)
    assert sum(contas.values()) == len(PLANO)
    assert sum(contas[r, r] for r in ("brancas", "pretas")) == round(acerto(modelo, PLANO) * len(PLANO))


def test_a_linha_e_o_que_aconteceu():
    class SempreBrancas:
        rotulo = "vencedor"
        def preve(self, exemplo):
            return "brancas"
    contas = confusao(SempreBrancas(), PLANO)
    pretas = sum(e["vencedor"] == "pretas" for e in PLANO)
    assert contas["pretas", "brancas"] == pretas and contas["brancas", "pretas"] == 0


def test_a_matriz_mostra_linha_por_linha():
    texto = mostra_confusao({("a", "a"): 3, ("a", "b"): 1, ("b", "b"): 2}, ["a", "b"])
    assert texto.splitlines()[1].split() == ["a", "3", "1"]
    assert texto.splitlines()[2].split() == ["b", "0", "2"]


# ---- erros de uso
def test_modelo_sem_atributos():
    with pytest.raises(ValueError):
        Vizinhos([], 3)


def test_nao_treina_sem_exemplos():
    with pytest.raises(ValueError, match="treinar sem exemplos"):
        Logistica(["x"]).treina([])
    with pytest.raises(ValueError, match="treinar sem exemplos"):
        Vizinhos(["x"], 1).treina([])


def test_nao_preve_sem_treinar():
    with pytest.raises(ValueError, match="treinado"):
        Vizinhos(["x"], 1).preve({"x": 1})


def test_exemplo_sem_o_atributo():
    with pytest.raises(ValueError, match="não tem y"):
        Logistica(["x", "y"]).treina(PLANO).preve({"x": 1})


# ---- os números da aula
def test_os_numeros_da_liga():
    treino, valida, teste = partes(inteira())
    tudo = treino + valida
    assert acerto(Tabela().treina(tudo), teste) == pytest.approx(0.5825)
    assert acerto(Tabela(["pecas"]).treina(tudo), teste) == pytest.approx(0.74)
    elo, ambos = Logistica(["elo"]).treina(tudo), Logistica(["elo", "pecas"]).treina(tudo)
    assert acerto(elo, teste) == pytest.approx(0.785) and acerto(ambos, teste) == pytest.approx(0.835)
    assert round(escala_do_elo(elo)) == 365
    assert escolhe_k(["elo", "pecas"], treino, valida)[0] == 61
    contas = confusao(ambos, teste)
    assert (contas["brancas", "brancas"], contas["pretas", "pretas"]) == (201, 133)
    assert sum(contas["empate", d] for d in ("brancas", "pretas")) == 4 and contas["empate", "empate"] == 0
