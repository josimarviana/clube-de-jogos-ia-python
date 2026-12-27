import pandas as pd
import pytest

from laboratorio.limpeza import carrega, confere, padroniza, resumo, sem_repetidas
from laboratorio.turma import monta


@pytest.fixture
def pasta(tmp_path):
    """Os arquivos da turma, com 50 partidas de cada um no lugar de dez mil."""
    monta(tmp_path / "turma", quantas=50)
    return tmp_path / "turma"


def tabela(*linhas):
    colunas = ["partida", "semente", "jogo", "vencedor", "lances", "arquivo"]
    return pd.DataFrame(linhas, columns=colunas)


# ---- casos normais
def test_junta_os_quatro_arquivos_e_guarda_a_origem(pasta):
    crua = carrega(pasta)
    assert len(crua) == 170
    assert crua["arquivo"].value_counts().to_dict() == {"ana": 50, "bruno": 50, "carla": 50, "mural": 20}


def test_as_repetidas_saem_e_as_do_mural_ficam(pasta):
    limpa = sem_repetidas(padroniza(carrega(pasta)))
    assert limpa["arquivo"].value_counts().to_dict() == {"ana": 50, "bruno": 50, "mural": 20, "carla": 1}


def test_tres_jeitos_de_escrever_viram_um(pasta):
    assert set(padroniza(carrega(pasta))["jogo"]) == {"damas", "21"}


def test_o_mural_tem_onze_vitorias_das_brancas(pasta):
    limpa = padroniza(carrega(pasta))
    mural = limpa[limpa["arquivo"] == "mural"]
    assert mural["vencedor"].value_counts().to_dict() == {"brancas": 11, "pretas": 9}


def test_padronizar_nao_mexe_na_tabela_crua(pasta):
    crua = carrega(pasta)
    copia = crua.copy()
    padroniza(crua)
    pd.testing.assert_frame_equal(crua, copia)


# ---- casos de limite
def test_a_mesma_semente_em_jogos_diferentes_nao_e_repetida():
    t = tabela((1, 7, "damas", "pretas", 40, "a"), (1, 7, "21", "banca", 2, "b"))
    assert len(sem_repetidas(padroniza(t))) == 2


def test_partidas_iguais_sem_semente_ficam():
    t = tabela((1, None, "damas", "pretas", 40, "a"), (1, None, "damas", "pretas", 40, "a"))
    assert len(sem_repetidas(padroniza(t))) == 2


def test_limpar_duas_vezes_da_o_mesmo(pasta):
    uma = sem_repetidas(padroniza(carrega(pasta)))
    pd.testing.assert_frame_equal(sem_repetidas(padroniza(uma)), uma)


def test_a_media_ignora_os_lances_vazios(pasta):
    r = resumo(padroniza(carrega(pasta))).loc[("damas", "mural")]
    assert (r["partidas"], r["com_lances"]) == (20, 17)
    assert r["media"] == pytest.approx(1009 / 17)


# ---- casos inválidos
def test_pasta_vazia_e_recusada(tmp_path):
    with pytest.raises(ValueError, match="nenhum CSV"):
        carrega(tmp_path)


def test_arquivo_com_outras_colunas_e_recusado(pasta):
    (pasta / "notas.csv").write_text("nome,nota\nAna,10\n", encoding="utf-8")
    with pytest.raises(ValueError, match="notas.csv"):
        carrega(pasta)


@pytest.mark.parametrize("jogo, vencedor, lances, erro", [
    ("dama", "pretas", 40, "jogo desconhecido"),
    (None, "pretas", 40, "jogo desconhecido"),
    ("damas", "banca", 40, "vencedor desconhecido"),
    ("damas", "pretas", -1, "negativos"),
])
def test_valor_estranho_e_recusado(jogo, vencedor, lances, erro):
    with pytest.raises(ValueError, match=erro):
        confere(padroniza(tabela((1, 7, jogo, vencedor, lances, "a"))))
