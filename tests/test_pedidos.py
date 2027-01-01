import json

import pytest

from laboratorio import pedidos
from laboratorio.comentarista import INSTRUCAO, fatos_damas, pedido
from laboratorio.modelos import ErroDoModelo, Resposta
from laboratorio.pedidos import (COM_EXEMPLO, COM_REGRAS, GRAVADOS, VERSOES, PedidosGravados, cabe, digital, erradas,
                                 momentos, monta, pares, resumo, sinal, tokens)

FITAS = json.loads(GRAVADOS.read_text(encoding="utf-8"))
MATE = "g2g4 g7g6 g1f3 g6g5 f3g5 b8a6 g5f7 e8f7 b2b4 h7h5 a2a3 a6b4 g4h5 b4d3"


def partida(quantos):
    """Uma partida gravada com esse número de lances."""
    return next(f["lances"] for f in FITAS if f["jogo"] == "damas" and len(f["lances"].split()) == quantos)


# ---- as versões

def test_cada_versao_acrescenta_uma_coisa():
    assert monta("antiga", "damas", "23-18") == (INSTRUCAO, pedido("damas", "23-18"))
    assert COM_REGRAS.startswith(INSTRUCAO) and COM_EXEMPLO.startswith(COM_REGRAS)
    assert monta("regras", "damas", "23-18") == (COM_REGRAS, pedido("damas", "23-18"))
    assert monta("exemplo", "damas", "23-18") == (COM_EXEMPLO, pedido("damas", "23-18"))
    assert monta("resumo", "damas", "23-18") == (COM_REGRAS, resumo("damas", "23-18"))


def test_o_exemplo_e_uma_partida_de_verdade():
    assert "\n".join(fatos_damas("23-18 12-16 18-14 10x17 21x14")) in COM_EXEMPLO
    assert "onze peças para cada lado" in COM_EXEMPLO


def test_versao_ou_jogo_que_nao_existe():
    with pytest.raises(ValueError, match="versão desconhecida: nova"):
        monta("nova", "damas", "")
    with pytest.raises(ValueError, match="jogo desconhecido: truco"):
        resumo("truco", "")


# ---- o resumo

def test_resumo_de_damas():
    linhas = resumo("damas", "23-18 11-15 18x11 8x15").split("\n")
    assert linhas[:5] == ["Partida de damas, com 4 lances.", "A partida ainda não acabou.",
                          "As brancas capturaram 1 peça e fizeram 0 damas.",
                          "As pretas capturaram 1 peça e fizeram 0 damas.", "Lances, na ordem:"]
    assert linhas[5:] == fatos_damas("23-18 11-15 18x11 8x15")[:-1]


def test_resumo_da_partida_longa_tem_doze_momentos():
    lances = partida(64)
    linhas = resumo("damas", lances).split("\n")
    assert linhas[1] == "A partida acabou: vitória das pretas."
    assert linhas[2:5] == ["As brancas capturaram 6 peças e fizeram 0 damas.",
                           "As pretas capturaram 12 peças e fizeram 1 dama.", "Momentos, na ordem:"]
    numeros = [int(l.split(".")[0]) for l in linhas[5:]]
    assert len(numeros) == 12 and numeros == sorted(numeros) and numeros[0] == 1 and numeros[-1] == 64


def test_a_captura_dupla_conta_duas():
    assert "As pretas capturaram 6 peças e fizeram 1 dama." in resumo("damas", partida(52))


def test_resumo_de_xadrez_separa_xeque_de_mate():
    texto = resumo("xadrez", "e2e4 e7e5 d1h5 b8c6 f1c4 g8f6 h5f7")
    assert "As brancas capturaram 1 peça e deram 0 xeques sem mate. O último lance delas foi xeque-mate." in texto
    assert "As pretas capturaram 0 peças e deram 0 xeques sem mate.\n" in texto
    sem_mate = resumo("xadrez", MATE)
    assert "As pretas capturaram 2 peças e deram 1 xeque sem mate.\n" in sem_mate and "xeque-mate" not in sem_mate


def test_partida_vazia():
    assert resumo("damas", "").split("\n")[:2] == ["Partida de damas, com 0 lances.", "A partida ainda não acabou."]


def test_os_momentos_mais_importantes_primeiro():
    frases = ["1. brancas: o peão vai.", "2. pretas: o peão vai e captura 1 peça.", "3. brancas: o peão vai.",
              "4. pretas: o peão vai e captura 2 peças.", "5. brancas: o peão vai e vira dama.",
              "6. pretas: o peão vai. Xeque.", "7. brancas: o peão vai."]
    numeros = [[int(f[0]) for f in momentos(frases, n)] for n in range(2, 8)]
    assert numeros == [[1, 7], [1, 5, 7], [1, 4, 5, 7], [1, 4, 5, 6, 7], [1, 2, 4, 5, 6, 7], [1, 2, 3, 4, 5, 6, 7]]
    frases[2] += " Xeque-mate."
    assert [int(f[0]) for f in momentos(frases, 3)] == [1, 3, 7]


def test_quantos_momentos_se_pode_escolher():
    linhas = resumo("damas", partida(64), quantos=3).split("\n")
    assert len(linhas[5:]) == 3 and linhas[5].startswith("1. ") and linhas[-1].startswith("64. ")


# ---- o limite

def test_tokens_por_alto():
    assert [tokens(t) for t in ("", "a", "ab", "abc")] == [0, 1, 1, 2]


def test_a_estimativa_nunca_fica_abaixo_do_que_o_modelo_local_contou():
    for f in FITAS:
        if f["modelo"].startswith("qwen") and f["versao"] in VERSOES:
            assert tokens("".join(monta(f["versao"], f["jogo"], f["lances"]))) >= f["entrada"]


def test_cabe_conta_o_espaco_da_resposta():
    assert cabe("a" * 100, "b" * 1900, limite=1300)
    assert not cabe("a" * 100, "b" * 1901, limite=1300)


# ---- as gravações

def test_toda_gravacao_diz_de_onde_veio():
    for f in FITAS:
        assert f["texto"] and f["data"] == "2027-01-01" and f["servico"] and f["parametros"]
        assert f["entrada"] > 0 and f["saida"] > 0


def test_o_pedido_gravado_e_o_que_o_programa_faz_hoje():
    for f in FITAS:
        if f["versao"] in VERSOES:
            assert digital(*monta(f["versao"], f["jogo"], f["lances"])) == f["digital"]


def test_o_xeque_mate_que_nao_aconteceu():
    texto = PedidosGravados("qwen3.5:4b").responde(*monta("antiga", "xadrez", MATE)).texto
    assert texto.endswith("O movimento final das brancas resultou em xeque-mate, encerrando a partida de forma dramática.")
    assert pedido("xadrez", MATE).endswith("o cavalo vai de b4 para d3. Xeque.\nA partida ainda não acabou.")


def test_cada_modelo_tem_a_sua_resposta():
    for modelo in ("qwen3.5:9b", "claude-haiku-5-5", "gpt-6-luna"):
        assert PedidosGravados(modelo).responde(*monta("antiga", "xadrez", MATE)).modelo == modelo


def test_pedido_que_ninguem_gravou():
    with pytest.raises(ErroDoModelo, match="não há gravação"):
        PedidosGravados().responde("Cante.", pedido("xadrez", MATE))


def test_a_digital_muda_com_uma_virgula():
    assert len({digital("a", "b"), digital("a,", "b"), digital("a", "b,"), digital("ab", "")}) == 4


# ---- a medida

def fita(modelo, versao, lances, erro, grupo="medida"):
    return {"modelo": modelo, "versao": versao, "lances": lances, "erro": erro, "grupo": grupo}


def test_erradas_conta_so_o_grupo():
    fitas = [fita("m", "antiga", "1", "x"), fita("m", "antiga", "2", ""), fita("m", "antiga", "3", "x", "escolha")]
    assert erradas(fitas, "medida") == {("m", "antiga"): (1, 2)}


def test_pares():
    fitas = [fita("m", "antiga", "1", "x"), fita("m", "resumo", "1", ""), fita("n", "antiga", "1", ""),
             fita("n", "resumo", "1", "x"), fita("m", "antiga", "2", "x"), fita("m", "resumo", "2", "x"),
             fita("m", "antiga", "3", "x"), fita("m", "antiga", "4", "x", "mate"), fita("m", "resumo", "4", "", "mate")]
    assert pares(fitas) == (1, 1, 1.0)
    assert pares(fitas, modelo="m")[:2] == (1, 0)


def test_a_medida_da_aula():
    medida = erradas(FITAS, "medida")
    assert [medida[m, v][0] for m in ("qwen3.5:4b", "qwen3.5:9b", "claude-haiku-5-5", "gpt-6-luna")
            for v in ("antiga", "resumo")] == [11, 8, 11, 5, 5, 1, 2, 1]
    assert {n for _, n in medida.values()} == {20}
    assert pares(FITAS)[:2] == (20, 6) and pares(FITAS)[2] < 0.01


def test_o_teste_do_sinal_e_o_da_aula_8():
    hipotese = pytest.importorskip("laboratorio.hipotese")
    for n in (1, 5, 10, 31):
        for k in range(n + 1):
            assert sinal(k, n - k) == pytest.approx(hipotese.valor_p(k, n))
    assert sinal(0, 0) == 1.0


# ---- o programa

def roda(monkeypatch, capsys, *argumentos):
    monkeypatch.setattr("sys.argv", ["pedidos", *argumentos])
    pedidos.principal()
    return capsys.readouterr().out


def test_o_programa_mostra_o_pedido_sem_mandar(monkeypatch, capsys):
    for nome in pedidos.MODELOS:
        monkeypatch.setitem(pedidos.MODELOS, nome, lambda: pytest.fail("chamou o modelo"))
    saida = roda(monkeypatch, capsys, "damas", "23-18 11-15")
    assert "Não invente lance" in saida and "Partida de damas, com 2 lances." in saida and "tokens, no máximo" in saida


def test_o_programa_manda_quando_se_pede(monkeypatch, capsys):
    class DeMentira:
        def responde(self, instrucao, texto):
            assert (instrucao, texto) == monta("antiga", "damas", "23-18")
            return Resposta("Que lance!", "m", 1, 1)
    monkeypatch.setitem(pedidos.MODELOS, "ollama", DeMentira)
    assert roda(monkeypatch, capsys, "damas", "23-18", "--versao", "antiga", "--modelo", "ollama").endswith("Que lance!\n")


def test_o_programa_explica_o_erro(monkeypatch, capsys):
    with pytest.raises(SystemExit, match="lance 1 não permitido"):
        roda(monkeypatch, capsys, "damas", "23-19x")
