"""Aula 14: o que é aprender. Atributos, rótulo, um modelo de tabela, treino e teste.

    python3 -m laboratorio.turma
    python3 -m laboratorio.limpeza
    python3 -m laboratorio.aprender
"""

import random
from collections import Counter, defaultdict
from math import sqrt

import pandas as pd

from laboratorio.partidas import simula
from laboratorio.vinte_e_um import distribui, mao_de_21, pontos


class Tabela:
    """O modelo mais simples que aprende. Cada casa é uma combinação dos atributos, e guarda
    o rótulo que mais apareceu nela no treino. Casa que o treino não viu fica com o mais comum de todos.
    Sem atributos, há uma casa só: é a linha de base."""

    def __init__(self, atributos=(), rotulo: str = "vencedor"):
        self.atributos, self.rotulo = tuple(atributos), rotulo
        self.regra, self.padrao = {}, None

    def casa(self, exemplo: dict) -> tuple:
        faltam = [a for a in self.atributos if a not in exemplo]
        if faltam:
            raise ValueError(f"o exemplo não tem {', '.join(faltam)}")
        return tuple(exemplo[a] for a in self.atributos)

    def treina(self, exemplos) -> "Tabela":
        contas, todos = defaultdict(Counter), Counter()
        for exemplo in exemplos:
            contas[self.casa(exemplo)][exemplo[self.rotulo]] += 1
            todos[exemplo[self.rotulo]] += 1
        if not todos:
            raise ValueError("não dá para treinar sem exemplos")
        self.padrao = todos.most_common(1)[0][0]
        self.regra = {casa: conta.most_common(1)[0][0] for casa, conta in contas.items()}
        return self

    def preve(self, exemplo: dict):
        if self.padrao is None:
            raise ValueError("o modelo ainda não foi treinado")
        return self.regra.get(self.casa(exemplo), self.padrao)


def acerto(modelo: Tabela, exemplos) -> float:
    """A parte dos exemplos em que o modelo acerta o rótulo."""
    exemplos = list(exemplos)
    if not exemplos:
        raise ValueError("não dá para medir sem exemplos")
    return sum(modelo.preve(e) == e[modelo.rotulo] for e in exemplos) / len(exemplos)


def margem(acerto: float, quantos: int) -> float:
    """Dois erros padrão do acerto medido em `quantos` exemplos (aula 7)."""
    return 2 * sqrt(acerto * (1 - acerto) / quantos)


def sem_as_vistas(treino, teste, chave=("jogo", "semente")) -> list:
    """O teste sem os exemplos que o treino já viu."""
    vistos = {tuple(e[c] for c in chave) for e in treino}
    return [e for e in teste if tuple(e[c] for c in chave) not in vistos]


def separa(exemplos, fracao_teste: float, rng: random.Random) -> tuple:
    """Embaralha uma cópia e corta em (treino, teste). O teste fica com `fracao_teste` dos exemplos."""
    if not 0 < fracao_teste < 1:
        raise ValueError("a parte do teste precisa estar entre 0 e 1")
    exemplos = list(exemplos)
    rng.shuffle(exemplos)
    corte = round(len(exemplos) * (1 - fracao_teste))
    return exemplos[:corte], exemplos[corte:]


def maos(quantas: int, semente: int) -> list:
    """Mãos de 21, como as do Bruno: a mão n usa a semente inicial mais n.
    Do começo da mão saem a soma do jogador e a carta aberta da banca; a fechada, só a banca vê."""
    lista = []
    for registro in simula("21", quantas, semente):
        _, jogador, banca = distribui(random.Random(registro["semente"]))
        lista.append({**registro, "soma": pontos(jogador), "aberta": banca[0], "fechada": banca[1]})
    return lista


def do_registro(semente: int) -> dict:
    """Refaz uma mão de 21 pela semente, com o começo dela."""
    vencedor, pedidas = mao_de_21(random.Random(semente))
    _, jogador, banca = distribui(random.Random(semente))
    return {"semente": semente, "jogo": "21", "vencedor": vencedor, "lances": pedidas,
            "soma": pontos(jogador), "aberta": banca[0], "fechada": banca[1]}


def compara(modelos, treino, teste) -> list:
    """Treina cada modelo e devolve (nome, casas, acerto no treino, acerto no teste)."""
    linhas = []
    for nome, atributos in modelos:
        modelo = Tabela(atributos).treina(treino)
        linhas.append((nome, len(modelo.regra), acerto(modelo, treino), acerto(modelo, teste)))
    return linhas


def mostra(titulo: str, linhas, teste) -> None:
    print(titulo)
    print(f"  {'atributos':<26}{'casas':>6}{'treino':>9}{'teste':>9}")
    for nome, casas, treino, testado in linhas:
        print(f"  {nome:<26}{casas:>6}{100 * treino:>8.2f}%{100 * testado:>8.2f}%")
    pior = max(margem(t, len(teste)) for *_, t in linhas)
    print(f"  {len(teste)} no teste: margem de até {100 * pior:.1f} pontos")


def main(tabela="dados/partidas.csv") -> None:
    registros = pd.read_csv(tabela).dropna(subset=["semente"]).astype({"semente": int}).to_dict("records")
    damas = [r for r in registros if r["jogo"] == "damas"]
    novas = sem_as_vistas(damas, simula("damas", 10_000, 12_026))     # as da aula 8 que não estão na tabela
    mostra(f"damas: {len(damas)} partidas no treino, {len(novas)} novas no teste", compara(
        [("nenhum (o mais comum)", ()), ("jogo e semente (decorar)", ("jogo", "semente")),
         ("lances (só no fim!)", ("lances",))], damas, novas), novas)
    print()
    bruno = [do_registro(r["semente"]) for r in registros if r["jogo"] == "21"]
    outras = sem_as_vistas(bruno, maos(10_000, 12_026))
    mostra(f"21: {len(bruno)} mãos do Bruno no treino, {len(outras)} novas no teste", compara(
        [("nenhum (o mais comum)", ()), ("semente (decorar)", ("semente",)), ("soma", ("soma",)),
         ("soma e aberta", ("soma", "aberta")), ("soma, aberta e fechada", ("soma", "aberta", "fechada"))],
        bruno, outras), outras)


if __name__ == "__main__":
    main()
