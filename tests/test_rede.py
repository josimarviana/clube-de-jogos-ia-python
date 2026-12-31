import random

import pytest

from laboratorio.aprender import acerto
from laboratorio.classificar import Logistica, sigmoide
from laboratorio.rede import (ATIVACOES, Rede, aprenderam, da_carla, do_21, do_par_ou_impar, main, neuronio,
                              par_ou_impar, parada, paradas, por_tentativa)
from laboratorio.vinte_e_um import distribui, pontos

JOGADAS = par_ou_impar()


def dados(rede, exemplos=JOGADAS):
    return [(rede.ponto(e), float(e[rede.rotulo] == rede.sim), 1) for e in exemplos]


def solta(ativacao="sigmoide", escondidos=2, semente=7):
    """Uma rede com os pesos do sorteio, sem treino."""
    rede = do_par_ou_impar(escondidos, ativacao=ativacao, semente=semente).sorteia()
    rede.escala, rede.nao = {}, 0
    return rede


@pytest.fixture(scope="module")
def treinada():
    return do_par_ou_impar().treina(JOGADAS)


@pytest.fixture(scope="module")
def maos():
    return paradas(1, 1_500)


@pytest.fixture(scope="module")
def rede21(maos):
    return do_21().treina(maos)


# o neurônio

def test_a_conta_do_neuronio():
    assert neuronio([2, -1], 0.5, [3, 4], ATIVACOES["nenhuma"][0]) == 2.5
    assert neuronio([2, -1], -2, [3, 4]) == 0.5


def test_o_neuronio_e_a_regressao_logistica():
    exemplos = [{"a": a, "b": b, "vencedor": "brancas" if a + 2 * b > 3 else "pretas"} for a in range(4) for b in range(4)]
    m = Logistica(["a", "b"]).treina(exemplos)
    for e in exemplos:
        assert neuronio(m.pesos, m.altura, m.ponto(e)) == pytest.approx(m.chance(e))


def test_um_peso_para_cada_entrada():
    with pytest.raises(ValueError):
        neuronio([1, 2], 0, [1, 2, 3])


@pytest.mark.parametrize("nome", ATIVACOES)
def test_a_inclinacao_da_ativacao(nome):
    f, inclinacao = ATIVACOES[nome]
    for z in (-2.0, -0.3, 0.4, 1.7):
        assert inclinacao(f(z)) == pytest.approx((f(z + 1e-6) - f(z - 1e-6)) / 2e-6, abs=1e-6)


def test_as_ativacoes_em_pontos_conhecidos():
    respostas = {nome: [f(z) for z in (-3, 0, 3)] for nome, (f, _) in ATIVACOES.items()}
    assert respostas["relu"] == [0, 0, 3] and respostas["nenhuma"] == [-3, 0, 3]
    assert respostas["sigmoide"] == pytest.approx([0.0474, 0.5, 0.9526], abs=1e-4)
    assert respostas["tanh"] == pytest.approx([-0.9951, 0, 0.9951], abs=1e-4)


# a ida

def test_a_ida_na_mao():
    rede = solta("nenhuma")
    rede.camada, rede.saida = [([1, 2], 3), ([-1, 0], 1)], ([2, -1], -9)
    meio, chance = rede.ida([1, 1])
    assert meio == [6, 0] and chance == sigmoide(3)


def test_quantos_numeros_a_rede_tem():
    assert solta().numeros() == 9
    assert solta(escondidos=3).numeros() == 13


def test_a_rede_da_carla():
    rede = da_carla()
    assert [rede.preve(e) for e in JOGADAS] == [0, 1, 1, 0]
    assert [[round(y) for y in rede.ida(rede.ponto(e))[0]] for e in JOGADAS] == [[0, 0], [1, 0], [1, 0], [1, 1]]
    assert all(min(rede.chance(e), 1 - rede.chance(e)) < 0.001 for e in JOGADAS)


def test_sem_treino_nao_ha_resposta():
    with pytest.raises(ValueError, match="treinado"):
        do_par_ou_impar().chance(JOGADAS[0])


# a volta

@pytest.mark.parametrize("ativacao", ["sigmoide", "tanh", "nenhuma"])
@pytest.mark.parametrize("escondidos", [1, 3])
def test_a_volta_da_o_mesmo_que_tentar_peso_por_peso(ativacao, escondidos):
    rede = solta(ativacao, escondidos)
    camada, saida, _ = rede.gradiente(dados(rede))
    for (pesos, altura), (tentados, tentada) in zip(camada + [saida], por_tentativa(rede, dados(rede)), strict=True):
        assert pesos == pytest.approx(tentados, abs=1e-7) and altura == pytest.approx(tentada, abs=1e-7)


def test_a_volta_da_relu_longe_da_quina():
    rede = solta("relu")
    rede.camada, rede.saida = [([1.0, 0.5], 0.3), ([-1.0, -2.0], -0.2)], ([0.7, 1.0], -0.4)
    camada, saida, _ = rede.gradiente(dados(rede))
    assert camada[1] == [[0, 0], 0]                       # apagado em todas as jogadas: não aprende nada
    for (pesos, altura), (tentados, tentada) in zip(camada + [saida], por_tentativa(rede, dados(rede)), strict=True):
        assert pesos == pytest.approx(tentados, abs=1e-7) and altura == pytest.approx(tentada, abs=1e-7)


def test_tentar_nao_estraga_a_rede():
    rede = solta()
    antes = rede.camada, rede.saida
    por_tentativa(rede, dados(rede))
    assert (rede.camada, rede.saida) == antes


def test_exemplo_repetido_conta_de_novo():
    rede = solta()
    x, y = dados(rede)[1], dados(rede)[3]
    separados, juntos = rede.gradiente([x, x, x, y]), rede.gradiente([(*x[:2], 3), y])
    assert juntos[2] == pytest.approx(separados[2])
    assert juntos[1][0] == pytest.approx(separados[1][0]) and juntos[0][0][0] == pytest.approx(separados[0][0][0])


# o treino

def test_um_neuronio_nao_aprende_par_ou_impar():
    um = Logistica(["ana", "bruno"], sim=1, rotulo="impar", padronizar=False).treina(JOGADAS)
    assert [um.chance(e) for e in JOGADAS] == [0.5] * 4


def test_a_rede_aprende_par_ou_impar(treinada):
    assert [treinada.preve(e) for e in JOGADAS] == [0, 1, 1, 0]
    assert treinada.custos[0] > 0.69 and treinada.custo(JOGADAS) < 0.01


def test_a_rede_acha_uma_conta_diferente_da_carla(treinada):
    respostas = [[round(y) for y in treinada.ida(treinada.ponto(e))[0]] for e in JOGADAS]
    assert respostas == [[0, 0], [1, 0], [0, 1], [0, 0]]  # um para cada jogada ímpar


def test_um_custo_por_passo(treinada):
    assert len(treinada.custos) == 1_000
    assert treinada.custos[0] == pytest.approx(0.751, abs=5e-4)


def test_um_passo_e_o_gradiente_vezes_a_taxa():
    antes = solta(semente=2026)
    camada, saida, _ = antes.gradiente(dados(antes))
    depois = do_par_ou_impar(taxa=0.5, passos=1).treina(JOGADAS)
    for (pesos, altura), (g, ga), (novos, nova) in zip(antes.camada + [antes.saida], camada + [saida], depois.camada + [depois.saida]):
        assert novos == pytest.approx([p - 0.5 * d for p, d in zip(pesos, g)]) and nova == pytest.approx(altura - 0.5 * ga)


def test_sem_ativacao_a_camada_nao_ajuda():
    rede = do_par_ou_impar(4, ativacao="nenhuma", taxa=0.5).treina(JOGADAS)
    assert [rede.chance(e) for e in JOGADAS] == pytest.approx([0.5] * 4, abs=0.01)


def test_neuronios_iguais_continuam_iguais():
    rede = solta()
    rede.camada, rede.saida = [([0.3, 0.3], 0.1)] * 2, ([0.5, 0.5], 0)
    camada, saida, _ = rede.gradiente(dados(rede))
    assert camada[0] == camada[1] and saida[0][0] == saida[0][1]


def test_o_sorteio_do_comeco():
    a, b = solta(semente=1), solta(semente=1)
    assert a.camada == b.camada and a.saida == b.saida and solta(semente=2).camada != a.camada
    assert a.camada[0] != a.camada[1]
    assert all(-1 <= p <= 1 for pesos, altura in a.camada + [a.saida] for p in [*pesos, altura])


def test_alguns_comecos_ficam_presos():
    assert aprenderam(1, 10) == 0
    assert aprenderam(2, 30) < 30 and aprenderam(4, 30) == 30


def test_taxa_grande_demais_nao_aprende():
    rede = do_par_ou_impar(taxa=50).treina(JOGADAS)
    assert rede.custos[-1] > rede.custos[0]


@pytest.mark.parametrize("exemplos", [[], [JOGADAS[0], JOGADAS[3]], JOGADAS[1:3]])
def test_o_treino_precisa_dos_dois_lados(exemplos):
    with pytest.raises(ValueError):
        do_par_ou_impar().treina(exemplos)


def test_pedidos_invalidos():
    with pytest.raises(ValueError, match="ao menos um neurônio"):
        do_par_ou_impar(0)
    with pytest.raises(ValueError, match="desconhecida"):
        do_par_ou_impar(ativacao="degrau")
    with pytest.raises(ValueError, match="medir"):
        da_carla().custo([])


# o 21 parado na metade

def test_a_mao_parada_e_a_mesma_do_comeco():
    for semente in range(1, 60):
        _, jogador, banca = distribui(random.Random(semente))
        mao = parada(semente)
        assert mao["aberta"] == banca[0]
        assert (mao["soma"] == 22) == (mao["pontos"] == 0)
        assert mao["pontos"] in (0, mao["soma"]) and 4 <= mao["soma"] <= 22
        if pontos(jogador) == 21:
            assert mao["soma"] == 21


def test_quem_estoura_perde(maos):
    estouros = [m for m in maos if m["soma"] == 22]
    assert len(estouros) > 200 and {m["vencedor"] for m in estouros} == {"banca"}
    assert {m["vencedor"] for m in maos} == {"jogador", "banca", "empate"}


def test_as_sementes_das_maos():
    assert paradas(5, 7) == [parada(5), parada(6), parada(7)]


def test_a_rede_aprende_a_coluna_que_a_turma_fez_a_mao(maos, rede21):
    teste = paradas(1_501, 2_500)
    crua = Logistica(["soma", "aberta"], sim="jogador", passos=150).treina(maos)
    arrumada = Logistica(["pontos", "aberta"], sim="jogador", passos=150).treina(maos)
    assert acerto(crua, teste) == 0.653 and acerto(arrumada, teste) == 0.784
    assert acerto(rede21, teste) == pytest.approx(0.785, abs=0.005)


def test_um_neuronio_do_meio_virou_o_estouro(rede21):
    def meio(soma):
        return rede21.ida(rede21.ponto({"soma": soma, "aberta": 6}))[0][1]
    assert meio(20) < 0.05 and meio(21) < 0.2 and meio(22) > 0.5
    assert rede21.chance({"soma": 21, "aberta": 6}) > 0.8 and rede21.chance({"soma": 22, "aberta": 6}) < 0.05


def test_quem_nao_e_o_sim_e_o_mais_comum(rede21):
    assert rede21.nao == "banca"


def test_o_programa_mostra_a_aula(capsys, monkeypatch):
    monkeypatch.setattr("laboratorio.rede.aprenderam", lambda n: {1: 0, 2: 84, 3: 99, 4: 100}[n])
    monkeypatch.setattr("laboratorio.rede.liga", lambda: [
        {"partida": p, "elo": p % 7 - 3, "pecas": p % 3 - 1, "vencedor": "brancas" if p % 7 > 3 else "pretas"} for p in range(1, 2_001)])
    main()
    saida = capsys.readouterr().out
    for pedaco in ("a rede treinada         0.00    1.00    1.00    0.00", "84 com 2", "65.3%", "78.4%", "78.5%", "meio 2"):
        assert pedaco in saida
