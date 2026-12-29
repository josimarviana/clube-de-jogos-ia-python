"""Aula 10: o relatório da temporada, refeito do zero com um comando só.

    python3 -m laboratorio.relatorio              # joga, limpa, calcula e escreve
    python3 -m laboratorio.relatorio --registra   # e aceita os números de hoje como os certos

O texto fica em relatorio/modelo.html, com uma lacuna em cada número. Os números aceitos ficam
em relatorio/numeros.json. O que sai vai para dados/relatorio, e pode ser apagado sem medo.
"""

import argparse
import base64
import hashlib
import io
import json
import platform
import re
from fractions import Fraction
from math import isclose, sqrt
from pathlib import Path
from string import Template

import matplotlib
import matplotlib.pyplot as plt
import pandas as pd

from laboratorio import arena
from laboratorio.amostra import intervalo
from laboratorio.graficos import DESTAQUE, TINTA, le_limpa, limpa_eixos
from laboratorio.hipotese import LIMITE, poder, valor_p
from laboratorio.limpeza import carrega, confere, padroniza, sem_repetidas
from laboratorio.medidas import media
from laboratorio.poquer import QUANTAS, TODAS
from laboratorio.relacao import AQUECIMENTO, acertos, le_temporada
from laboratorio.torneio import do_sabado, vencedor
from laboratorio.turma import monta

PASTA, MODELO, ACEITOS = Path("dados/relatorio"), Path("relatorio/modelo.html"), Path("relatorio/numeros.json")
SEMENTE, TEMPORADA, META = 2026, 2_000, 2_200          # a meta é a do papel no mural


def refaz(pasta=PASTA, da_turma: int = 10_000, temporada: int = TEMPORADA) -> None:
    """Joga e limpa tudo de novo. Nenhum arquivo de ontem é aproveitado."""
    pasta = Path(pasta)
    monta(pasta / "turma", da_turma)
    limpa = confere(sem_repetidas(padroniza(carrega(pasta / "turma"))))
    limpa.to_csv(pasta / "partidas.csv", index=False)
    for nome, cor in (("arena", arena.quem_ganhou), ("arena-moeda", arena.na_moeda)):
        arena.grava(arena.temporada(temporada, SEMENTE, cor), pasta / f"{nome}.csv")


def brancas(vencedores) -> tuple:
    """Quantas vitórias das brancas, em quantas partidas decididas."""
    v = list(vencedores)
    return v.count("brancas"), v.count("brancas") + v.count("pretas")


def estoura(total: int, na_mao: list) -> Fraction:
    """A chance exata de estourar pedindo mais uma carta (aula 4)."""
    monte = [min(valor, 10) for valor in range(1, 14)] * 4
    for carta in na_mao:
        monte.remove(carta)
    return Fraction(sum(total + carta > 21 for carta in monte), len(monte))


def numeros(pasta=PASTA) -> dict:
    """Todos os números do relatório, ainda sem arredondar."""
    pasta = Path(pasta)
    tabela = le_limpa(pasta / "partidas.csv")
    mural = tabela[tabela["arquivo"] == "mural"]
    lances = mural["lances"].dropna().astype(int).tolist() + do_sabado()
    n = {"linhas": len(carrega(pasta / "turma")), "partidas": len(tabela), "mural": len(mural),
         "sabado": len(do_sabado()), "com_lances": len(lances), "lances": media(lances)}
    n["lances_de"], n["lances_a"] = intervalo(lances)
    grupos = {"clube": mural["vencedor"].tolist() + [vencedor(v) for v in do_sabado()],
              "robos": le_temporada(pasta / "arena-moeda.csv")["vencedor"]}
    for nome, quem_venceu in grupos.items():
        venceu, decididas = brancas(quem_venceu)
        n |= {f"{nome}_brancas": venceu, f"{nome}_decididas": decididas, f"{nome}_p": valor_p(venceu, decididas)}
    n["elo_certos"], n["elo_total"] = acertos(le_temporada(pasta / "arena.csv"))
    n["estoura"] = float(estoura(16, [10, 6]))
    n["maos_por_trinca"] = TODAS / QUANTAS["trinca"]
    n["poder_da_meta"] = poder(0.53, META)
    return n


def br(valor: float, casas: int = 0) -> str:
    """O número como se escreve aqui: 1.247 e 0,61."""
    return f"{valor:,.{casas}f}".translate(str.maketrans(",.", ".,"))


def conclui(p: float, limite: float = LIMITE) -> str:
    """A frase também é resultado: ela sai do valor-p, e não de quem escreve."""
    return "combina com o acaso" if p > limite else "é difícil de explicar só pelo acaso"


def impressao(arquivo) -> str:
    """Oito letras que mudam se o conteúdo mudar. O fim de linha de cada sistema não conta."""
    texto = Path(arquivo).read_text(encoding="utf-8")          # aqui, \r\n vira \n
    return hashlib.sha256(texto.encode()).hexdigest()[:8]


def figura(n: dict) -> str:
    """As brancas em cada grupo, com a margem. Volta como texto, para ir dentro da página."""
    fig, ax = plt.subplots(figsize=(6.4, 1.9))
    nomes = {"robos": "robôs, cor na moeda", "clube": "o clube"}
    for y, grupo in enumerate(nomes):
        venceu, decididas = n[f"{grupo}_brancas"], n[f"{grupo}_decididas"]
        parte = venceu / decididas
        ax.errorbar(100 * parte, y, xerr=200 * sqrt(parte * (1 - parte) / decididas), fmt="o", color=DESTAQUE, capsize=4)
    ax.axvline(50, color=TINTA, linestyle="--", linewidth=1)
    ax.set_yticks(range(len(nomes)), nomes.values())
    ax.set_ylim(-0.6, len(nomes) - 0.4)
    limpa_eixos(ax, "Vitórias das brancas, com a margem", "% das partidas decididas", "")
    memoria = io.BytesIO()
    fig.savefig(memoria, format="png", dpi=160, bbox_inches="tight")
    plt.close(fig)
    return base64.b64encode(memoria.getvalue()).decode()


def lacunas(n: dict, pasta=PASTA) -> dict:
    """O que entra em cada lacuna do modelo, já escrito em português."""
    textos = {nome: br(valor) for nome, valor in n.items() if isinstance(valor, int)}
    textos |= {nome: br(n[nome], 1) for nome in ("lances", "lances_de", "lances_a")}
    textos["maos_por_trinca"] = br(n["maos_por_trinca"])
    for grupo in ("clube", "robos"):
        textos[f"{grupo}_parte"] = br(100 * n[f"{grupo}_brancas"] / n[f"{grupo}_decididas"], 1)
        textos[f"{grupo}_p"], textos[f"{grupo}_conclui"] = br(n[f"{grupo}_p"], 2), conclui(n[f"{grupo}_p"])
    textos |= {"elo_parte": br(100 * n["elo_certos"] / n["elo_total"]), "estoura": br(100 * n["estoura"]),
               "poder_da_meta": br(100 * n["poder_da_meta"]), "meta": br(META), "semente": str(SEMENTE),
               "aquecimento": br(AQUECIMENTO), "temporada": br(TEMPORADA), "limite": br(100 * LIMITE)}
    textos["impressoes"] = " · ".join(f"{a} {impressao(Path(pasta) / a)}" for a in ("partidas.csv", "arena.csv", "arena-moeda.csv"))
    textos["versoes"] = f"Python {platform.python_version()}, pandas {pd.__version__}, matplotlib {matplotlib.__version__}"
    return textos | {"figura": figura(n)}


def digitados(modelo: str) -> list:
    """Os números que alguém escreveu à mão no texto. O certo é não haver nenhum. Comandos não contam."""
    texto = re.sub(r"<style.*?</style>|<code>.*?</code>|<[^>]+>|\$\{?\w+\}?", " ", modelo, flags=re.S)
    return re.findall(r"\d[\d.,]*", texto)


def le_modelo(arquivo=MODELO) -> str:
    """O texto com lacunas. Com número digitado, nem começa."""
    modelo = Path(arquivo).read_text(encoding="utf-8")
    if digitados(modelo):
        raise ValueError(f"números digitados à mão no modelo: {digitados(modelo)}")
    return modelo


def preenche(modelo: str, textos: dict) -> str:
    """O modelo com as lacunas cheias. Se faltar ou sobrar alguma, não sai relatório."""
    pedidas = set(Template(modelo).get_identifiers())
    if pedidas != set(textos):
        raise ValueError(f"lacunas sem valor: {sorted(pedidas - set(textos))}; valores sem lacuna: {sorted(set(textos) - pedidas)}")
    return Template(modelo).substitute(textos)


def mudou(novos: dict, aceitos: dict) -> list:
    """Os números que não são mais os aceitos, com o de antes e o de agora."""
    igual = lambda a, b: a is not None and b is not None and isclose(a, b, rel_tol=1e-9)
    return [(nome, aceitos.get(nome), novos.get(nome)) for nome in sorted(novos | aceitos)
            if not igual(novos.get(nome), aceitos.get(nome))]


def main() -> int:
    p = argparse.ArgumentParser(description="Refaz o relatório da temporada, do zero.")
    p.add_argument("--registra", action="store_true", help="aceita os números de hoje como os certos")
    registra = p.parse_args().registra
    modelo = le_modelo()                        # antes de jogar: assim o erro aparece logo
    print("jogando e limpando tudo de novo...")
    refaz()
    n = numeros()
    saida = PASTA / "relatorio.html"
    saida.write_text(preenche(modelo, lacunas(n)), encoding="utf-8")
    print(f"{saida}: {len(n)} números")
    if registra:
        ACEITOS.write_text(json.dumps(n, indent=2) + "\n", encoding="utf-8")
        print(f"registrados em {ACEITOS}")
        return 0
    diferentes = mudou(n, json.loads(ACEITOS.read_text(encoding="utf-8")))
    for nome, antes, agora in diferentes:
        print(f"MUDOU {nome}: era {antes}, agora {agora}")
    print("todos iguais aos registrados" if not diferentes else "confira antes de registrar")
    return 1 if diferentes else 0


if __name__ == "__main__":
    raise SystemExit(main())
