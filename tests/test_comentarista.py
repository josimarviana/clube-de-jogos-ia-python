import json

import pytest

from laboratorio import comentarista
from laboratorio.comentarista import FATOS, INSTRUCAO, conferidas, fatos_damas, fatos_xadrez, narra, pedido
from laboratorio.modelos import GRAVACOES, Gravadas, Resposta

FITAS = json.loads(GRAVACOES.read_text(encoding="utf-8"))
FINAL = next(f["lances"] for f in FITAS if len(f["lances"].split()) == 52)


class DeMentira:
    def responde(self, instrucao, pedido):
        self.recebeu = (instrucao, pedido)
        return Resposta("Que lance!", "de-mentira", 1, 1)


# ---- os fatos

def test_a_abertura_da_final():
    assert fatos_damas("23-18 11-15") == [
        "1. brancas: o peão vai da casa 23 para a 18. Peças: brancas 12, pretas 12.",
        "2. pretas: o peão vai da casa 11 para a 15. Peças: brancas 12, pretas 12.",
        "A partida ainda não acabou."]


def test_captura_simples_e_dupla():
    fatos = fatos_damas(FINAL)
    assert fatos[2] == "3. brancas: o peão vai da casa 18 para a 11 e captura 1 peça. Peças: brancas 12, pretas 11."
    assert fatos[27] == "28. pretas: o peão vai da casa 12 para a 26 e captura 2 peças. Peças: brancas 9, pretas 11."


def test_o_peao_vira_dama_e_a_dama_anda():
    fatos = fatos_damas(FINAL)
    assert fatos[43] == "44. pretas: o peão vai da casa 28 para a 32 e vira dama. Peças: brancas 7, pretas 9."
    assert fatos[45].startswith("46. pretas: a dama vai da casa 32 para a 28.")
    assert fatos[-1] == "A partida acabou: vitória das pretas."


def test_captura_que_vira_dama():
    lances = next(f["lances"] for f in FITAS if len(f["lances"].split()) == 64)
    assert "e captura 1 peça e vira dama. Peças: brancas 0, pretas 6." in fatos_damas(lances)[63]


@pytest.mark.parametrize("lances, numero", [("23-19x", 1), ("23-18 23-18", 2), ("23x18", 1), ("23-18 11-15 27-23", 3),
                                            ("oi", 1)])
def test_lance_que_nao_pode(lances, numero):
    with pytest.raises(ValueError, match=f"lance {numero} não permitido"):
        fatos_damas(lances)


def test_partida_vazia():
    assert fatos_damas("") == fatos_xadrez("") == ["A partida ainda não acabou."]


def test_xeque_mate():
    fatos = fatos_xadrez("e2e4 e7e5 d1h5 b8c6 f1c4 g8f6 h5f7")
    assert fatos[2] == "3. brancas: a dama vai de d1 para h5."
    assert fatos[6] == "7. brancas: a dama vai de h5 para f7 e captura o peão. Xeque-mate."
    assert fatos[7] == "A partida acabou: vitória das brancas."


def test_xeque_que_nao_e_mate():
    assert fatos_xadrez("e2e4 e7e5 g1f3 d7d6 f1b5")[-2:] == [
        "5. brancas: o bispo vai de f1 para b5. Xeque.", "A partida ainda não acabou."]


def test_roque():
    fatos = fatos_xadrez("e2e4 e7e5 g1f3 b8c6 f1c4 f8c5 e1g1")
    assert fatos[6] == "7. brancas: o rei vai de e1 para g1, no roque."
    assert "roque" not in fatos_xadrez("e2e4 e7e5 e1e2")[2]


def test_en_passant():
    assert fatos_xadrez("e2e4 a7a6 e4e5 d7d5 e5d6")[4] == (
        "5. brancas: o peão vai de e5 para d6 e captura o peão, en passant.")


def test_promocao():
    fatos = fatos_xadrez("a2a4 b7b5 a4b5 a7a6 b5a6 c8b7 a6b7 h7h6 b7a8d")
    assert fatos[8] == "9. brancas: o peão vai de b7 para a8 e captura a torre e vira dama."


def test_afogado():
    lances = "e2e3 a7a5 d1h5 a8a6 h5a5 h7h5 h2h4 a6h6 a5c7 f7f6 c7d7 e8f7 d7b7 d8d3 b7b8 d3h7 b8c8 f7g6 c8e6"
    assert fatos_xadrez(lances)[-1] == "A partida acabou empatada."


def test_lance_de_xadrez_que_nao_pode():
    with pytest.raises(ValueError, match="lance 2 não permitido: e2e4"):
        fatos_xadrez("e2e4 e2e4")


# ---- o pedido e a narração

def test_o_pedido_leva_os_fatos():
    assert pedido("damas", "23-18") == (
        "Partida de damas.\n1. brancas: o peão vai da casa 23 para a 18. Peças: brancas 12, pretas 12.\n"
        "A partida ainda não acabou.")
    with pytest.raises(ValueError, match="desconhecido: gamão"):
        pedido("gamão", "")


def test_qualquer_modelo_que_responda_serve():
    modelo = DeMentira()
    assert narra(modelo, "xadrez", "e2e4").texto == "Que lance!"
    assert modelo.recebeu == (INSTRUCAO, pedido("xadrez", "e2e4"))


# ---- as gravações

def test_toda_gravacao_diz_de_onde_veio():
    assert len(FITAS) == 72
    for f in FITAS:
        assert f["texto"] and f["data"] == "2027-01-01" and f["servico"] and f["parametros"]
        assert f["entrada"] > 0 and f["saida"] > 0 and f["cortada"] is False
        assert f["instrucao"] == INSTRUCAO


def test_o_pedido_gravado_e_o_que_o_programa_faz_hoje():
    for f in FITAS:
        cru = f"Partida de {f['jogo']}.\n{f['lances']}"
        assert f["pedido"] == (pedido(f["jogo"], f["lances"]) if f["modo"] == "fatos" else cru)


def test_a_tabela_da_aula():
    seis = {f["lances"] for f in FITAS if f["modo"] == "lances"}
    ordem = ["qwen3.5:4b", "qwen3.5:9b", "claude-haiku-5-5", "gpt-6-luna"]
    assert [conferidas(FITAS, "lances")[m] for m in ordem] == [(1, 6), (1, 6), (4, 6), (6, 6)]
    assert [conferidas(FITAS, "fatos", seis)[m] for m in ordem] == [(4, 6), (4, 6), (6, 6), (6, 6)]
    assert [conferidas(FITAS, "fatos")[m] for m in ordem] == [(6, 12), (7, 12), (11, 12), (12, 12)]


def test_um_lance_virou_placar():
    cru = next(f for f in FITAS if f["modo"] == "lances" and f["lances"] == "23-18 11-15")
    assert "23 a 23 e 18 a 18" in cru["texto"] and cru["erro"]


# ---- o programa

def roda(monkeypatch, capsys, *argumentos):
    monkeypatch.setattr("sys.argv", ["comentarista", *argumentos])
    comentarista.principal()
    return capsys.readouterr().out


def test_o_programa_mostra_a_tabela(monkeypatch, capsys):
    saida = roda(monkeypatch, capsys)
    assert "23 a 23 e 18 a 18" in saida and "Peças: brancas 12, pretas 12." in saida
    assert "qwen3.5:9b                  1 de 6         4 de 6     7 de 12" in saida


def test_o_programa_narra_com_a_gravacao(monkeypatch, capsys):
    saida = roda(monkeypatch, capsys, "damas", "23-18 11-15")
    assert saida.startswith("As Brancas iniciaram com força") and "(qwen3.5:4b: 130 tokens foram, 127 voltaram)" in saida


def test_o_programa_diz_o_custo_e_se_cortou(monkeypatch, capsys):
    class Pago:
        def responde(self, *_):
            return Resposta("Que lan", "gpt-6-luna", 1000, 300, True)
    monkeypatch.setitem(comentarista.MODELOS, "openai", Pago)
    saida = roda(monkeypatch, capsys, "damas", "23-18", "--modelo", "openai")
    assert "Que lan [cortada]" in saida and "US$ 0.000250" in saida


@pytest.mark.parametrize("argumentos, frase", [(("damas", "23-19x"), "lance 1 não permitido"),
                                               (("xadrez", "a2a3"), "não há gravação")])
def test_o_programa_explica_o_que_deu_errado(monkeypatch, capsys, argumentos, frase):
    with pytest.raises(SystemExit, match=frase):
        roda(monkeypatch, capsys, *argumentos)
