import random

import pytest

from laboratorio.partidas import COLUNAS, grava, le, simula, uma_partida
from laboratorio.vinte_e_um import mao_de_21, pontos


# ---- casos normais
def test_a_mesma_semente_joga_a_mesma_partida():
    assert uma_partida("damas", 2164) == uma_partida("damas", 2164)
    assert uma_partida("damas", 2164)["lances"] == 44


def test_gravar_e_ler_devolve_os_mesmos_registros(tmp_path):
    registros = list(simula("21", 50, 2026))
    assert grava(registros, tmp_path / "dados" / "vinte.csv") == 50
    assert le(tmp_path / "dados" / "vinte.csv") == registros


def test_mil_partidas_de_damas_ficam_perto_da_metade():
    brancas = sum(r["vencedor"] == "brancas" for r in simula("damas", 1000, 2026))
    assert brancas / 1000 == pytest.approx(0.5, abs=0.06)


def test_partida_do_meio_pode_ser_jogada_sozinha():
    registros = list(simula("damas", 20, 2026))
    assert uma_partida("damas", registros[12]["semente"], 13) == registros[12]


# ---- casos de limite
def test_uma_partida_so():
    assert [r["partida"] for r in simula("21", 1, 7)] == [1]


def test_arquivo_sem_partidas_tem_so_o_cabecalho(tmp_path):
    assert grava([], tmp_path / "vazio.csv") == 0
    assert (tmp_path / "vazio.csv").read_text(encoding="utf-8").strip() == ",".join(COLUNAS)
    assert le(tmp_path / "vazio.csv") == []


def test_virgula_dentro_do_campo_nao_quebra_a_linha(tmp_path):
    r = {"partida": 1, "semente": 1, "jogo": "damas, com pressa", "vencedor": "brancas", "lances": 30}
    grava([r], tmp_path / "v.csv")
    assert le(tmp_path / "v.csv") == [r]


def test_o_as_vale_onze_so_quando_cabe():
    assert [pontos([1, 10]), pontos([1, 5]), pontos([1, 10, 5]), pontos([1, 1])] == [21, 16, 16, 12]


def test_quem_vence_uma_mao_e_um_dos_tres():
    vistos = {mao_de_21(random.Random(s))[0] for s in range(300)}
    assert vistos == {"jogador", "banca", "empate"}


# ---- casos inválidos
def test_jogo_desconhecido_e_recusado():
    with pytest.raises(ValueError, match="desconhecido"):
        uma_partida("dominó", 1)


@pytest.mark.parametrize("quantas", [0, -5])
def test_quantidade_invalida_e_recusada(quantas):
    with pytest.raises(ValueError, match="positiva"):
        list(simula("damas", quantas, 1))


def test_arquivo_com_outras_colunas_e_recusado(tmp_path):
    (tmp_path / "outro.csv").write_text("nome,nota\nAna,10\n", encoding="utf-8")
    with pytest.raises(ValueError, match="colunas"):
        le(tmp_path / "outro.csv")
