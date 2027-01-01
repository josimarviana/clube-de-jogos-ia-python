"""Aula 24: o comentarista das finais da Arena. O motor conta o que aconteceu, e um modelo de linguagem narra.

    python3 -m laboratorio.comentarista                                             # as gravações, sem rede
    python3 -m laboratorio.comentarista damas "23-18 11-15" --modelo ollama          # ou claude, ou openai
"""

import argparse
import json

from laboratorio.damas import Damas
from laboratorio.modelos import GRAVACOES, Claude, ErroDoModelo, Gravadas, Ollama, OpenAI, custo
from laboratorio.xadrez import Xadrez, nome

COR = {1: "brancas", -1: "pretas"}
PECAS = {"P": "o peão", "C": "o cavalo", "B": "o bispo", "T": "a torre", "D": "a dama", "R": "o rei"}


def fatos_damas(texto: str) -> list:
    """Uma frase por lance. "23-18" anda e "18x11" captura; com mais de uma captura, "22x15x8"."""
    jogo, frases = Damas(), []
    for n, escrito in enumerate(texto.split(), start=1):
        sinal = "x" if "x" in escrito else "-"
        lance = next((l for l in jogo.lances()
                      if bool(l[1]) == (sinal == "x") and sinal.join(map(str, l[0])) == escrito), None)
        if lance is None:
            raise ValueError(f"lance {n} não permitido: {escrito}")
        caminho, tomadas = lance
        quem, dama = COR[jogo.vez], abs(jogo.casas[caminho[0]]) == 2
        frase = f"{n}. {quem}: {'a dama' if dama else 'o peão'} vai da casa {caminho[0]} para a {caminho[-1]}"
        jogo.joga(lance)
        if tomadas:
            frase += f" e captura {len(tomadas)} peça{'s' if len(tomadas) > 1 else ''}"
        if not dama and abs(jogo.casas[caminho[-1]]) == 2:
            frase += " e vira dama"
        brancas, pretas = (sum(p * lado > 0 for p in jogo.casas) for lado in (1, -1))
        frases.append(f"{frase}. Peças: brancas {brancas}, pretas {pretas}.")
    return frases + [_fim(jogo.resultado())]


def fatos_xadrez(texto: str) -> list:
    """Uma frase por lance, com as casas de saída e de chegada: "e2e4", ou "e7e8d" na promoção."""
    jogo, frases = Xadrez(), []
    for n, escrito in enumerate(texto.split(), start=1):
        lance = next((l for l in jogo.lances() if nome(l) == escrito), None)
        if lance is None:
            raise ValueError(f"lance {n} não permitido: {escrito}")
        saida, chegada, promocao = lance
        quem, peca, alvo = COR[jogo.vez], jogo.casas[saida].upper(), jogo.casas[chegada].upper()
        frase = f"{n}. {quem}: {PECAS[peca]} vai de {escrito[:2]} para {escrito[2:4]}"
        if peca == "R" and abs(saida - chegada) == 2:
            frase += ", no roque"
        if alvo != ".":
            frase += f" e captura {PECAS[alvo]}"
        elif peca == "P" and saida % 8 != chegada % 8:
            frase += " e captura o peão, en passant"
        if promocao:
            frase += f" e vira {PECAS[promocao.upper()].split()[1]}"
        jogo.joga(lance)
        if jogo.xeque():
            frase += ". Xeque-mate" if not jogo.lances() else ". Xeque"
        frases.append(frase + ".")
    return frases + [_fim(jogo.resultado())]


def _fim(resultado) -> str:
    if resultado is None:
        return "A partida ainda não acabou."
    return "A partida acabou empatada." if resultado == "empate" else f"A partida acabou: vitória das {resultado}."


INSTRUCAO = ("Você é o comentarista das finais da Arena, um clube de jogos. "
             "Narre a partida em português, em até quatro frases.")


def pedido(jogo: str, lances: str) -> str:
    """O que vai para o modelo: os fatos que o motor conferiu, um por linha."""
    if jogo not in FATOS:
        raise ValueError(f"jogo desconhecido: {jogo}")
    return f"Partida de {jogo}.\n" + "\n".join(FATOS[jogo](lances))


def narra(modelo, jogo: str, lances: str):
    """A narração de uma partida, por qualquer modelo que saiba `responde`."""
    return modelo.responde(INSTRUCAO, pedido(jogo, lances))


FATOS = {"damas": fatos_damas, "xadrez": fatos_xadrez}
MODELOS = {"gravadas": Gravadas, "ollama": Ollama, "claude": Claude, "openai": OpenAI}


def conferidas(fitas, modo: str, partidas=None) -> dict:
    """Para cada modelo, (narrações sem fato falso, narrações lidas). Quem acha o fato falso é gente, lendo."""
    conta = {}
    for fita in fitas:
        if fita["modo"] == modo and (partidas is None or fita["lances"] in partidas):
            certas, todas = conta.get(fita["modelo"], (0, 0))
            conta[fita["modelo"]] = (certas + (not fita["erro"]), todas + 1)
    return conta


def mostra_gravacoes() -> None:
    fitas = json.loads(GRAVACOES.read_text(encoding="utf-8"))
    print("Só os lances, 23-18 11-15, narrados pelo", fitas[0]["modelo"])
    print(" ", next(f["texto"] for f in fitas if f["modo"] == "lances"))
    print("\nOs fatos dos mesmos lances")
    print(pedido("damas", "23-18 11-15"))
    print("\nE a narração deles, do mesmo modelo")
    print(" ", narra(Gravadas(), "damas", "23-18 11-15").texto)
    seis = {f["lances"] for f in fitas if f["modo"] == "lances"}
    lances, mesmas, fatos = conferidas(fitas, "lances"), conferidas(fitas, "fatos", seis), conferidas(fitas, "fatos")
    print("\nNarrações sem fato falso    só os lances   os fatos   os fatos, 12 partidas")
    for modelo in fatos:
        celulas = [f"{certas} de {todas}" for certas, todas in (lances[modelo], mesmas[modelo], fatos[modelo])]
        print(f"{modelo:27} {celulas[0]:14} {celulas[1]:10} {celulas[2]}")


def principal() -> None:
    p = argparse.ArgumentParser(description="O comentarista das finais da Arena.")
    p.add_argument("jogo", nargs="?", choices=sorted(FATOS))
    p.add_argument("lances", nargs="?", default="")
    p.add_argument("--modelo", choices=sorted(MODELOS), default="gravadas")
    a = p.parse_args()
    if a.jogo is None:
        return mostra_gravacoes()
    try:
        resposta = narra(MODELOS[a.modelo](), a.jogo, a.lances)
    except (ErroDoModelo, ValueError) as erro:
        raise SystemExit(f"Não deu: {erro}") from None
    print(resposta.texto + (" [cortada]" if resposta.cortada else ""))
    print(f"({resposta.modelo}: {resposta.entrada} tokens foram, {resposta.saida} voltaram{custo_escrito(resposta)})")


def custo_escrito(resposta) -> str:
    valor = custo(resposta)
    return "" if valor is None else f", US$ {valor:.6f}"


if __name__ == "__main__":
    principal()
