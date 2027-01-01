"""Aula 23: como uma máquina lê um texto, e como ela diz que dois textos se parecem.

    python3 -m laboratorio.textos
    python3 -m laboratorio.textos "posso bater com uma canastra suja?"

Tudo aqui é de brinquedo, feito só com o livro de regras do clube, para se ver por dentro: os pedaços, os
vetores e a medida. Nenhum modelo pronto é usado.
"""

import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

PASTA = Path(__file__).parent
MARCA = "_"                              # o começo de cada palavra, para saber onde pôr o espaço de volta
JANELA = 5                               # quantas vizinhas de cada lado contam como companhia


def regras() -> list:
    """O livro de regras do clube: uma seção por item, com o jogo, o título e o texto."""
    return json.loads((PASTA / "regras.json").read_text(encoding="utf-8"))


def perguntas() -> list:
    """Vinte e quatro dúvidas, cada uma escrita com as palavras do livro e com as de casa."""
    return json.loads((PASTA / "perguntas.json").read_text(encoding="utf-8"))


def inteiro(regra: dict) -> str:
    return f"{regra['jogo']} {regra['titulo']} {regra['texto']}"


def palavras(texto: str) -> list:
    """As palavras em minúsculas, os números e os naipes. A pontuação fica de fora."""
    return re.findall(r"[♠♥♦♣]|\w+", texto.lower())


# ---- os pedaços

def cola(partes: tuple, par: tuple) -> tuple:
    """Junta as duas partes do par, da esquerda para a direita, em todo lugar em que aparecem lado a lado."""
    saida, i = [], 0
    while i < len(partes):
        if partes[i:i + 2] == par:
            saida.append(partes[i] + partes[i + 1])
            i += 2
        else:
            saida.append(partes[i])
            i += 1
    return tuple(saida)


def aprende_juncoes(textos, quantas: int) -> list:
    """Começa nas letras e junta, uma vez por volta, o par de vizinhos que mais aparece dentro das palavras."""
    if quantas < 0:
        raise ValueError("a quantidade de junções não pode ser negativa")
    vezes = Counter(p for texto in textos for p in palavras(texto))
    partes = {p: tuple(MARCA + p) for p in vezes}
    juncoes = []
    for _ in range(quantas):
        pares = Counter()
        for p, pedacos_dela in partes.items():
            for par in zip(pedacos_dela, pedacos_dela[1:]):
                pares[par] += vezes[p]
        if not pares:
            break
        melhor = max(pares, key=lambda par: (pares[par], par))        # no empate, a ordem alfabética decide
        juncoes.append(melhor)
        partes = {p: cola(d, melhor) for p, d in partes.items()}
    return juncoes


def pedacos(texto: str, juncoes) -> list:
    """O texto em pedaços: as mesmas junções, na ordem em que foram aprendidas."""
    saida = []
    for p in palavras(texto):
        partes = tuple(MARCA + p)
        for par in juncoes:
            partes = cola(partes, par)
        saida.extend(partes)
    return saida


def remonta(lista) -> str:
    return "".join(lista).replace(MARCA, " ").strip()


# ---- os vetores e a medida

def cosseno(a: dict, b: dict) -> float:
    """1 quando os vetores apontam para o mesmo lado, 0 quando não têm nada em comum (ou quando um é vazio)."""
    tamanhos = math.sqrt(sum(x * x for x in a.values())) * math.sqrt(sum(x * x for x in b.values()))
    return sum(x * b.get(k, 0) for k, x in a.items()) / tamanhos if tamanhos else 0.0


def contagem(texto: str) -> dict:
    return dict(Counter(palavras(texto)))


def raridade(textos) -> dict:
    """O peso de cada palavra: 0 se está em todos os textos, e maior quanto menos textos a usam."""
    textos = list(textos)
    em_quantos = Counter(p for texto in textos for p in set(palavras(texto)))
    return {p: math.log(len(textos) / n) for p, n in em_quantos.items()}


def pesado(texto: str, pesos: dict) -> dict:
    """A contagem de cada palavra vezes a raridade dela. Palavra que o livro nunca usou não entra."""
    return {p: n * pesos[p] for p, n in Counter(palavras(texto)).items() if p in pesos}


def companhias(textos, janela: int = JANELA) -> dict:
    """Um vetor por palavra: com quem ela anda mais do que andaria por acaso."""
    if janela < 1:
        raise ValueError("a janela precisa de pelo menos uma vizinha")
    juntas = defaultdict(Counter)
    for texto in textos:
        lista = palavras(texto)
        for i, p in enumerate(lista):
            for vizinha in lista[max(0, i - janela):i] + lista[i + 1:i + 1 + janela]:
                juntas[p][vizinha] += 1
    total = {p: sum(c.values()) for p, c in juntas.items()}
    tudo = sum(total.values())
    vetores = {}
    for p, c in juntas.items():
        forca = {v: math.log2(n * tudo / (total[p] * total[v])) for v, n in c.items()}
        vetores[p] = {v: f for v, f in forca.items() if f > 0}
    return vetores


def parecidas(palavra: str, vetores: dict, quantas: int = 4, entre=None) -> list:
    """As palavras de vetor mais próximo. Quem não está no livro não tem vetor, e a lista volta vazia."""
    if palavra not in vetores:
        return []
    outras = [p for p in (entre or vetores) if p != palavra]
    notas = [(p, cosseno(vetores[palavra], vetores[p])) for p in outras]
    return sorted(notas, key=lambda par: (-par[1], par[0]))[:quantas]


def mistura(texto: str, vetores: dict, pesos: dict) -> dict:
    """O vetor de um texto inteiro: a soma dos vetores das palavras, cada uma com a sua raridade."""
    soma = defaultdict(float)
    for p, n in Counter(palavras(texto)).items():
        if p in vetores:
            tamanho = math.sqrt(sum(x * x for x in vetores[p].values())) or 1
            for v, x in vetores[p].items():
                soma[v] += n * pesos[p] * x / tamanho
    return dict(soma)


# ---- perguntar ao livro

def busca(pergunta: str, livro: list, vetor) -> list:
    """As regras, da mais parecida com a pergunta para a menos: pares (nota, regra)."""
    alvo = vetor(pergunta)
    notas = [(cosseno(alvo, vetor(inteiro(r))), r) for r in livro]
    return sorted(notas, key=lambda par: -par[0])


def lugar(duvida: dict, jeito: str, livro: list, vetor):
    """Em que lugar da lista aparece a primeira regra que responde. None se nada em comum foi achado."""
    for i, (nota, r) in enumerate(busca(duvida[jeito], livro, vetor), start=1):
        if nota <= 0:
            return None
        if r["jogo"] == duvida["jogo"] and r["titulo"] in duvida["regras"]:
            return i
    return None


def acertos(jeito: str, livro: list, vetor, ate: int = 1) -> int:
    """Quantas dúvidas têm a resposta entre as primeiras regras da lista."""
    guardados = {}

    def uma_vez(texto):                  # o vetor de cada regra é calculado uma vez só
        if texto not in guardados:
            guardados[texto] = vetor(texto)
        return guardados[texto]
    lugares = [lugar(d, jeito, livro, uma_vez) for d in perguntas()]
    return sum(l is not None and l <= ate for l in lugares)


def jeitos_de_ler(livro: list) -> dict:
    """As três maneiras da aula de transformar texto em vetor."""
    textos = [inteiro(r) for r in livro]
    pesos, vetores = raridade(textos), companhias(textos)
    return {"contar palavras": contagem,
            "pesar pela raridade": lambda t: pesado(t, pesos),
            "somar as companhias": lambda t: mistura(t, vetores, pesos)}


def principal() -> None:
    livro = regras()
    textos = [inteiro(r) for r in livro]
    jeitos = jeitos_de_ler(livro)
    if len(sys.argv) > 1:
        for nota, r in busca(" ".join(sys.argv[1:]), livro, jeitos["pesar pela raridade"])[:3]:
            print(f"{nota:.2f}  {r['jogo']}: {r['titulo']}")
        return
    todas = [p for t in textos for p in palavras(t)]
    print(f"o livro: {len(livro)} regras, {len(todas)} palavras, {len(set(todas))} diferentes")
    juncoes = aprende_juncoes(textos, 800)
    print("as primeiras junções:", ", ".join("+".join(par) for par in juncoes[:8]))
    for frase in ("se os dois fizerem 21, quem ganha?", "canastra", "descartável"):
        print(f"  {frase} → {' '.join(pedacos(frase, juncoes))}")
    print(f"\n{'acertos em 24 dúvidas':<22}{'livro':>7}{'casa':>6}   entre as três: {'livro':>5}{'casa':>6}")
    for nome, vetor in jeitos.items():
        n = [acertos(j, livro, vetor, ate) for ate in (1, 3) for j in ("livro", "casa")]
        print(f"{nome:<22}{n[0]:>7}{n[1]:>6}{'':>18}{n[2]:>5}{n[3]:>6}")
    vetores = companhias(textos)
    vezes = Counter(todas)
    comuns = [p for p in vetores if vezes[p] >= 5]
    print()
    for p in ("torre", "bispo", "capturar", "comer"):
        achadas = parecidas(p, vetores, entre=comuns)
        print(f"{p}: " + (", ".join(f"{q} {nota:.2f}" for q, nota in achadas) or "não está no livro"))


if __name__ == "__main__":
    principal()
