"""Estes testes precisam do PyTorch. Sem ele, o pytest pula o arquivo inteiro e os outros rodam."""

import pytest

torch = pytest.importorskip("torch")

from laboratorio.avaliar import TABULEIRO                       # noqa: E402
from laboratorio.rede import Rede                               # noqa: E402
from laboratorio.tabuleiro import ENTRADAS, entrada, erro_tipico, fotos_da_liga      # noqa: E402
from laboratorio.treino import da_turma, erro, nova, pura, tensores, treina     # noqa: E402


@pytest.fixture(scope="module")
def ligas():
    return fotos_da_liga(1, 300), fotos_da_liga(2, 200)


@pytest.fixture(scope="module")
def treinada(ligas):
    rede = nova(8)
    return rede, treina(rede, tensores(ligas[0]), tensores(ligas[1]), epocas=15, lote=32)


def test_os_tensores_acendem_as_entradas():
    x, y = tensores([([0, 5], 1), ([127], 0.5)])
    assert x.shape == (2, ENTRADAS) and x.sum() == 3
    assert x[0, 0] == x[0, 5] == x[1, 127] == 1
    assert y.tolist() == [[1.0], [0.5]]


def test_as_colunas_da_turma(ligas):
    x, y = da_turma(ligas[1])
    assert x.shape == (len(ligas[1]), len(TABULEIRO)) and torch.equal(y, tensores(ligas[1])[1])
    assert x[:, 0].min() < 0 < x[:, 0].max()
    assert da_turma([([entrada(1, 29), entrada(1, 10), entrada(-2, 1)], 1)])[0].tolist() == [[2, -1, 1, 5]]


def test_a_mesma_semente_da_os_mesmos_pesos(ligas):
    quantos = iter(range(1, 9))

    def pesos(semente):
        rede = nova(4, semente)
        torch.rand(next(quantos))                  # um sorteio no meio do caminho não muda o treino
        treina(rede, tensores(ligas[1]), tensores(ligas[1]), epocas=2, semente=semente)
        return rede[0].weight

    assert torch.equal(pesos(3), pesos(3))
    assert not torch.equal(pesos(3), pesos(4))


def test_o_backward_e_a_volta_da_aula_20():
    """Os mesmos pesos, os mesmos exemplos: o PyTorch e a nossa volta acham as mesmas subidas."""
    exemplos = [([1.0, 0.0, 1.0], 1.0), ([0.0, 1.0, 1.0], 0.0), ([1.0, 1.0, 0.0], 1.0)]
    nossa = Rede(["a", "b", "c"], 4, ativacao="relu", semente=5).sorteia()
    camada, saida, custo = nossa.gradiente([(x, y, 1) for x, y in exemplos])

    deles = nova(4, entradas=3).double()
    with torch.no_grad():
        deles[0].weight.copy_(torch.tensor([p for p, _ in nossa.camada]))
        deles[0].bias.copy_(torch.tensor([a for _, a in nossa.camada]))
        deles[2].weight.copy_(torch.tensor([nossa.saida[0]]))
        deles[2].bias.copy_(torch.tensor([nossa.saida[1]]))
    x = torch.tensor([x for x, _ in exemplos], dtype=torch.float64)
    y = torch.tensor([[y] for _, y in exemplos], dtype=torch.float64)
    do_torch = torch.nn.BCEWithLogitsLoss()(deles(x), y)
    do_torch.backward()

    assert do_torch.item() == pytest.approx(custo, abs=1e-6)
    for n, (pesos, altura) in enumerate(camada):
        assert deles[0].weight.grad[n].tolist() == pytest.approx(pesos, abs=1e-6)
        assert deles[0].bias.grad[n].item() == pytest.approx(altura, abs=1e-6)
    assert deles[2].weight.grad[0].tolist() == pytest.approx(saida[0], abs=1e-6)
    assert deles[2].bias.grad.item() == pytest.approx(saida[1], abs=1e-6)


def test_zero_escondidos_e_um_neuronio():
    assert sum(p.numel() for p in nova(0).parameters()) == ENTRADAS + 1
    assert sum(p.numel() for p in nova(16).parameters()) == 2081
    assert sum(p.numel() for p in nova(0, entradas=4).parameters()) == 5


def test_o_treino_melhora(treinada, ligas):
    _, historia = treinada
    assert len(historia) == 15
    assert historia[-1][0] < historia[0][0] - 0.01
    assert historia[-1][1] < 0.45


def test_o_erro_e_o_do_tabuleiro(treinada, ligas):
    rede, historia = treinada
    assert erro(rede, *tensores(ligas[1])) == pytest.approx(historia[-1][1])
    assert erro_tipico(pura(rede).chance, ligas[1]) == pytest.approx(historia[-1][1], abs=1e-4)


def test_a_rede_pura_responde_igual(treinada, ligas):
    rede, _ = treinada
    x, _ = tensores(ligas[1][:50])
    with torch.no_grad():
        deles = rede(x)[:, 0].tolist()
    assert [pura(rede).nota(ligadas) for ligadas, _ in ligas[1][:50]] == pytest.approx(deles, abs=1e-4)


def test_medir_so_faz_a_ida():
    ligado = []
    erro(lambda x: ligado.append(torch.is_grad_enabled()) or x[:, :1], *tensores([([0], 1)]))
    assert ligado == [False]


def test_medir_nao_mexe_nos_pesos(ligas):
    rede = nova(4)
    antes = rede[0].weight.clone()
    erro(rede, *tensores(ligas[1]))
    assert torch.equal(antes, rede[0].weight) and rede[0].weight.grad is None


@pytest.mark.parametrize("pedido", [{"epocas": 0}, {"lote": 0}])
def test_treino_sem_epoca_ou_sem_lote(pedido, ligas):
    with pytest.raises(ValueError):
        treina(nova(2), tensores(ligas[1]), tensores(ligas[1]), **pedido)
