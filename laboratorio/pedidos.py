"""Aula 25: o que pedir ao modelo, e o que contar a ele. Quatro versões do pedido, e a medida de cada uma.

    python3 -m laboratorio.pedidos                                                   # a medida, pelas gravações
    python3 -m laboratorio.pedidos damas "23-18 11-15" --versao resumo                # mostra o pedido, sem mandar
    python3 -m laboratorio.pedidos damas "23-18 11-15" --versao resumo --modelo ollama   # ou claude, ou openai
"""

import argparse
import hashlib
import json
import re
from math import comb
from pathlib import Path

from laboratorio.comentarista import FATOS, INSTRUCAO, pedido
from laboratorio.modelos import TAMANHO, Claude, ErroDoModelo, Ollama, OpenAI, Resposta

GRAVADOS = Path(__file__).parent / "pedidos-gravados.json"
LIMITE = 4096                                       # os tokens que o nosso Ollama lê: a ida mais a volta
MOMENTOS = 12

COM_REGRAS = INSTRUCAO + """
Regras:
- Conte só o que está escrito nos fatos.
- Não invente lance, casa, captura, xeque, xeque-mate nem placar.
- Diga quem fez cada coisa: as brancas ou as pretas.
- Se a partida não acabou, diga que ela continua."""

COM_EXEMPLO = COM_REGRAS + f"""

Exemplo de fatos:
{pedido("damas", "23-18 12-16 18-14 10x17 21x14")}

Exemplo de narração:
As brancas avançam até a casa 14 e oferecem um peão! As pretas aceitam e capturam primeiro, mas as brancas \
devolvem na hora: onze peças para cada lado. Está tudo igual, e a partida continua!"""


def peso(frase: str) -> tuple:
    """O que merece ser contado, do mais para o menos importante."""
    return ("Xeque-mate" in frase, " vira " in frase, bool(re.search(r"captura [2-9]", frase)),
            "Xeque" in frase, "captura" in frase)


def momentos(frases: list, quantos: int = MOMENTOS) -> list:
    """O primeiro lance, o último e os mais importantes, na ordem em que aconteceram."""
    pontas = (0, len(frases) - 1)
    ordem = sorted(range(len(frases)), key=lambda i: (i not in pontas, *(not p for p in peso(frases[i])), i))
    return [frases[i] for i in sorted(ordem[:quantos])]


def _conta(quantas: int, nome: str) -> str:
    return f"{quantas} {nome}{'' if quantas == 1 else 's'}"


def resumo(jogo: str, lances: str, quantos: int = MOMENTOS) -> str:
    """A partida sem os lances mornos: o fim, as contas de cada lado e os momentos."""
    if jogo not in FATOS:
        raise ValueError(f"jogo desconhecido: {jogo}")
    *frases, fim = FATOS[jogo](lances)
    linhas = [f"Partida de {jogo}, com {len(frases)} lances.", fim]
    for cor in ("brancas", "pretas"):
        delas = [f for f in frases if f.split(". ", 1)[1].startswith(cor)]
        if jogo == "damas":
            tomadas = sum(int(n) for f in delas for n in re.findall(r"captura (\d+)", f))
            damas = sum("vira dama" in f for f in delas)
            linhas.append(f"As {cor} capturaram {_conta(tomadas, 'peça')} e fizeram {_conta(damas, 'dama')}.")
        else:
            tomadas, xeques = sum("captura" in f for f in delas), sum(f.endswith("Xeque.") for f in delas)
            mate = " O último lance delas foi xeque-mate." if any("Xeque-mate" in f for f in delas) else ""
            linhas.append(f"As {cor} capturaram {_conta(tomadas, 'peça')} "
                          f"e deram {_conta(xeques, 'xeque')} sem mate.{mate}")
    escolhidos = momentos(frases, quantos)
    linhas.append("Momentos, na ordem:" if len(escolhidos) < len(frases) else "Lances, na ordem:")
    return "\n".join(linhas + escolhidos)


# a instrução e o jeito de contar a partida
VERSOES = {"antiga": (INSTRUCAO, pedido), "regras": (COM_REGRAS, pedido),
           "exemplo": (COM_EXEMPLO, pedido), "resumo": (COM_REGRAS, resumo)}


def monta(versao: str, jogo: str, lances: str) -> tuple:
    """(instrução, pedido) de uma versão."""
    if versao not in VERSOES:
        raise ValueError(f"versão desconhecida: {versao}")
    instrucao, conta = VERSOES[versao]
    return instrucao, conta(jogo, lances)


def tokens(texto: str) -> int:
    """Quantos tokens o texto deve ter, por alto e para mais: um a cada duas letras."""
    return (len(texto) + 1) // 2


def cabe(instrucao: str, pedido: str, limite: int = LIMITE) -> bool:
    """A ida, mais o espaço reservado para a resposta, cabe no que o modelo lê de uma vez?"""
    return tokens(instrucao + pedido) + TAMANHO <= limite


def digital(instrucao: str, pedido: str) -> str:
    """As impressões digitais de um pedido: mudou uma vírgula, mudam elas."""
    return hashlib.sha256(f"{instrucao}\n---\n{pedido}".encode("utf-8")).hexdigest()[:16]


class PedidosGravados:
    """As respostas da medida. O arquivo guarda a digital de cada pedido, e não o pedido inteiro."""

    def __init__(self, modelo: str = None, arquivo=GRAVADOS):
        fitas = json.loads(Path(arquivo).read_text(encoding="utf-8"))
        self.fitas = [f for f in fitas if modelo is None or f["modelo"] == modelo]

    def responde(self, instrucao: str, pedido: str) -> Resposta:
        procurada = digital(instrucao, pedido)
        for fita in self.fitas:
            if fita["digital"] == procurada:
                return Resposta(**{campo: fita[campo] for campo in Resposta.__dataclass_fields__})
        raise ErroDoModelo("não há gravação para este pedido: use um modelo de verdade")


def erradas(fitas, grupo: str) -> dict:
    """{(modelo, versão): (narrações com fato falso, narrações lidas)}"""
    conta = {}
    for f in fitas:
        if f["grupo"] == grupo:
            erros, todas = conta.get((f["modelo"], f["versao"]), (0, 0))
            conta[f["modelo"], f["versao"]] = (erros + bool(f["erro"]), todas + 1)
    return conta


def sinal(de_um: int, do_outro: int) -> float:
    """O valor-p da aula 8: se cada par fosse uma moeda, com que frequência a diferença seria desta ou maior?"""
    n = de_um + do_outro
    return min(1.0, 2 * sum(comb(n, k) for k in range(min(de_um, do_outro) + 1)) / 2 ** n)


def pares(fitas, velha: str = "antiga", nova: str = "resumo", modelo: str = None) -> tuple:
    """(só a velha errou, só a nova errou, valor-p). Par é o mesmo modelo, na mesma partida, com os dois pedidos."""
    lados = {velha: {}, nova: {}}
    for f in fitas:
        if f["grupo"] == "medida" and f["versao"] in lados and modelo in (None, f["modelo"]):
            lados[f["versao"]][f["modelo"], f["lances"]] = bool(f["erro"])
    dois = [(errou, lados[nova][chave]) for chave, errou in lados[velha].items() if chave in lados[nova]]
    so_velha, so_nova = dois.count((True, False)), dois.count((False, True))
    return so_velha, so_nova, sinal(so_velha, so_nova)


MODELOS = {"ollama": Ollama, "claude": Claude, "openai": OpenAI}


def mostra_medida() -> None:
    fitas = json.loads(GRAVADOS.read_text(encoding="utf-8"))
    print("Escolher, com as doze partidas da aula 24: narrações com fato falso")
    escolha = erradas(fitas, "escolha")
    for versao in ("regras", "exemplo", "resumo"):
        erros = sum(e for (_, v), (e, _) in escolha.items() if v == versao)
        print(f"  {versao:8} {erros:2} de {sum(n for (_, v), (_, n) in escolha.items() if v == versao)}")
    print("\nMedir, com vinte partidas novas       antiga   resumo")
    medida = erradas(fitas, "medida")
    for modelo in dict.fromkeys(m for m, _ in medida):
        print(f"  {modelo:34} {medida[modelo, 'antiga'][0]:5}    {medida[modelo, 'resumo'][0]:5}")
    so_antiga, so_resumo, p = pares(fitas)
    print(f"\nSó a antiga errou: {so_antiga}. Só o resumo errou: {so_resumo}. Valor-p: {p:.4f}")


def principal() -> None:
    p = argparse.ArgumentParser(description="O que pedir ao comentarista.")
    p.add_argument("jogo", nargs="?", choices=sorted(FATOS))
    p.add_argument("lances", nargs="?", default="")
    p.add_argument("--versao", choices=list(VERSOES), default="resumo")
    p.add_argument("--modelo", choices=sorted(MODELOS))
    a = p.parse_args()
    if a.jogo is None:
        return mostra_medida()
    try:
        instrucao, texto = monta(a.versao, a.jogo, a.lances)
        print(f"{instrucao}\n\n{texto}\n\nPerto de {tokens(instrucao + texto)} tokens, no máximo.")
        if a.modelo:
            print("\n" + MODELOS[a.modelo]().responde(instrucao, texto).texto)
    except (ErroDoModelo, ValueError) as erro:
        raise SystemExit(f"Não deu: {erro}") from None


if __name__ == "__main__":
    principal()
