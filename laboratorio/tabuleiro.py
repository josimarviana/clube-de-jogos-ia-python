"""Aula 21: a rede que avalia damas. O tabuleiro vira 128 entradas, e ninguém escolhe as colunas.

    python3 -m laboratorio.tabuleiro

Aqui não entra biblioteca nenhuma. O treino é do `laboratorio.treino`, que precisa do PyTorch; os
pesos que ele achou vêm prontos em `rede-damas.json`, e com eles dá para jogar sem instalar nada.
"""

import json
from math import exp
from pathlib import Path

from laboratorio.avaliar import atributos, avaliacao, da_carla, fotos, robo
from laboratorio.busca import material
from laboratorio.damas import Damas
from laboratorio.mcts import duelo

TIPOS = (1, 2, -1, -2)                                # de quem tem a vez: peão, dama; do outro: peão, dama
NOMES = ("meu peão", "minha dama", "peão dele", "dama dele")
ENTRADAS = 32 * len(TIPOS)
PESOS = Path(__file__).with_name("rede-damas.json")
DA_TURMA = {"peoes": 1.0, "damas": 2.24, "guarda": 0.41, "avanco": 0.12}      # o que a aula 16 aprendeu


def entrada(tipo: int, casa: int) -> int:
    """O número da entrada que acende quando há uma peça deste tipo nesta casa."""
    return 32 * TIPOS.index(tipo) + casa - 1


def acesas(jogo: Damas) -> list:
    """As entradas que valem 1. As outras valem 0. Quem tem a vez se vê sempre de baixo, subindo:
    com as pretas na vez, o tabuleiro gira meia-volta e as cores trocam."""
    if jogo.vez == 1:
        return [entrada(peca, casa) for casa, peca in enumerate(jogo.casas) if peca]
    return [entrada(-peca, 33 - casa) for casa, peca in enumerate(jogo.casas) if peca]


def de_volta(ligadas) -> list:
    """As 33 casas, a partir das entradas acesas."""
    casas = [0] * 33
    for i in ligadas:
        casas[i % 32 + 1] = TIPOS[i // 32]
    return casas


def fotos_da_liga(semente: int, partidas: int = 2_000) -> list:
    """Uma liga da aula 9: (entradas acesas, pontos que fez quem tinha a vez) para cada foto da aula 16."""
    olha = lambda jogo: {"acesas": acesas(jogo), "vez": jogo.vez}
    return [(f["acesas"], f["pontos"] if f["vez"] == 1 else 1 - f["pontos"])
            for f in fotos(partidas, semente, foto=olha)]


class RedeDeDamas:
    """A ida da rede já treinada. `tabela[i]` são os fios que saem da entrada i, um para cada neurônio."""

    def __init__(self, tabela, alturas, fios, altura):
        if len(tabela) != ENTRADAS or any(len(linha) != len(alturas) for linha in tabela) or len(fios) != len(alturas):
            raise ValueError("os pesos não têm o tamanho desta rede")
        self.tabela, self.alturas, self.fios, self.altura = tabela, alturas, fios, altura

    def meio(self, ligadas) -> list:
        """O que cada neurônio escondido responde. Entrada apagada não soma nada: basta passar pelas acesas."""
        somas = map(sum, zip(self.alturas, *(self.tabela[i] for i in ligadas)))
        return [max(0.0, z) for z in somas]

    def nota(self, ligadas) -> float:
        """A conta do último neurônio, antes da curva em S. Zero é jogo igual."""
        return self.altura + sum(p * y for p, y in zip(self.fios, self.meio(ligadas)))

    def chance(self, ligadas) -> float:
        """Os pontos que a rede espera para quem tem a vez, de 0 a 1."""
        return 1 / (1 + exp(-self.nota(ligadas)))

    def avalia(self, jogo: Damas) -> float:
        """A nota para a busca da aula 11."""
        return round(self.nota(acesas(jogo)), 3)

    def numeros(self) -> int:
        return (ENTRADAS + 1) * len(self.alturas) + len(self.fios) + 1

    def grava(self, arquivo=PESOS) -> None:
        pesos = {"tabela": self.tabela, "alturas": self.alturas, "fios": self.fios, "altura": self.altura}
        curto = json.loads(json.dumps(pesos), parse_float=lambda n: round(float(n), 4))
        Path(arquivo).write_text(json.dumps(curto), encoding="utf-8")

    @classmethod
    def le(cls, arquivo=PESOS) -> "RedeDeDamas":
        return cls(**json.loads(Path(arquivo).read_text(encoding="utf-8")))


def quanto_vale(rede: RedeDeDamas, linhas) -> dict:
    """{(tipo, casa): (diferença média, quantas vezes)}: quanto a nota cai quando se tira aquela peça.
    Um peso sozinho não diz quanto vale a peça, porque passa por vários neurônios. Tirar e olhar, diz."""
    soma = {}
    for ligadas, _ in linhas:
        inteira = rede.nota(ligadas)
        for i in ligadas:
            total, vezes = soma.get(i, (0.0, 0))
            soma[i] = total + inteira - rede.nota([j for j in ligadas if j != i]), vezes + 1
    return {(TIPOS[i // 32], i % 32 + 1): (total / vezes, vezes) for i, (total, vezes) in soma.items()}


def por_fila(vale: dict, tipo: int) -> list:
    """O valor médio do tipo em cada fila, de cima (a oitava, onde o meu peão vira dama) para baixo."""
    filas = []
    for fila in range(8):
        daqui = [vale[tipo, casa] for casa in range(4 * fila + 1, 4 * fila + 5) if (tipo, casa) in vale]
        vezes = sum(n for _, n in daqui)
        filas.append(sum(v * n for v, n in daqui) / vezes if vezes else None)
    return filas


def erro_tipico(prevista, linhas) -> float:
    """A raiz da média dos erros ao quadrado, como na aula 16. `prevista` recebe as entradas acesas."""
    linhas = list(linhas)
    if not linhas:
        raise ValueError("não dá para medir sem fotos")
    return (sum((prevista(ligadas) - pontos) ** 2 for ligadas, pontos in linhas) / len(linhas)) ** 0.5


def main() -> None:
    rede = RedeDeDamas.le()
    print(f"a rede tem {rede.numeros()} números")
    linhas = fotos_da_liga(2037)
    print(f"{len(linhas)} fotos de uma liga que ela nunca viu, erro típico {erro_tipico(rede.chance, linhas):.3f}")
    print(f"\nquanto vale cada peça, da fila onde o meu peão vira dama até a minha primeira\n{'':<12}"
          + "".join(f"{f'{fila}ª':>7}" for fila in range(8, 0, -1)))
    vale = quanto_vale(rede, linhas)
    for tipo, nome in zip(TIPOS, NOMES):
        print(f"{nome:<12}" + "".join(f"{'-' if v is None else f'{v:.2f}':>7}" for v in por_fila(vale, tipo)))
    print(f"\na posição da Carla: {rede.chance(acesas(da_carla())):.2f} para as brancas")
    for nome, outra in (("da turma", avaliacao(DA_TURMA)), ("feita à mão", material)):
        placar = duelo(robo(rede.avalia, 2), robo(outra, 2), Damas, 100, 2026)
        print(f"duelo, 2 lances à frente: rede {placar[0]}, empates {placar[1]}, nota {nome} {placar[2]}")


if __name__ == "__main__":
    main()
