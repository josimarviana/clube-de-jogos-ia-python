"""Aula 16: dar nota a uma posição. Atributos do tabuleiro, regressão linear e a nota dentro da busca.

    python3 -m laboratorio.avaliar

As posições são as da liga da aula 9, jogada de novo. Cada uma vem com um número: os pontos que
as brancas fizeram no fim da partida (1, 0,5 ou 0). A regressão acha quanto vale cada atributo, e
esses valores viram a nota que o robô da aula 11 usa quando para de olhar.
"""

import random
from collections import defaultdict
from math import sqrt

from laboratorio.arena import PONTOS, cuidado, pensa as pensa_na_liga, temporada
from laboratorio.busca import Busca, pensa
from laboratorio.classificar import LANCE, Modelo, partes
from laboratorio.damas import Damas
from laboratorio.mcts import duelo

TABULEIRO = ("peoes", "damas", "guarda", "avanco")      # o que se lê no tabuleiro, brancas menos pretas


def atributos(casas) -> dict:
    """O que a posição tem, sempre brancas menos pretas.

    peoes, damas: quantos de cada um; guarda: peões que não saíram da primeira fila do seu lado;
    avanco: quantas filas os peões já andaram, somadas.
    """
    conta = dict.fromkeys(TABULEIRO, 0)
    for casa in range(1, 33):
        peca = casas[casa]
        if peca == 0:
            continue
        lado, fila = (1 if peca > 0 else -1), (casa - 1) // 4
        if abs(peca) == 2:
            conta["damas"] += lado
            continue
        andou = 7 - fila if lado == 1 else fila          # as brancas sobem, as pretas descem
        conta["peoes"] += lado
        conta["guarda"] += lado * (andou == 0)
        conta["avanco"] += lado * andou
    return conta


def fotos(partidas: int = 2_000, semente: int = 2026, desde: int = LANCE, cada: int = 5,
          foto=lambda jogo: atributos(jogo.casas)) -> list:
    """A liga da aula 9, com uma foto do tabuleiro a cada cinco lances, do lance `desde` em diante:
    de um lance para o outro, o tabuleiro quase não muda, e a foto seria quase repetida.
    Só entram as posições quietas: a partida não acabou, e quem tem a vez não é obrigado a tomar.
    `foto` diz o que anotar da posição; a aula 21 troca os atributos pelas casas."""
    if desde < 1 or cada < 1:
        raise ValueError("o lance e o passo começam em 1")
    rolos = []

    def joga_e_fotografa(brancas, pretas, rng):           # o mesmo `joga` da aula 9, lance por lance
        jogo, lances, rolo = Damas(), 0, []
        while jogo.resultado() is None:
            robo = brancas if jogo.vez == 1 else pretas
            pensou = rng.random() < cuidado(robo)
            jogo.joga(pensa_na_liga(jogo, rng) if pensou else rng.choice(jogo.lances()))
            lances += 1
            na_hora = lances >= desde and (lances - desde) % cada == 0
            if na_hora and jogo.resultado() is None and not jogo.lances()[0][1]:
                rolo.append({"lance": lances, **foto(jogo)})
        rolos.append(rolo)
        return jogo.resultado(), lances

    linhas = temporada(partidas, semente, partida=joga_e_fotografa)
    return [{"partida": l["partida"], "elo": l["elo_brancas"] - l["elo_pretas"],
             "pontos": PONTOS[l["vencedor"]], **foto}
            for l, rolo in zip(linhas, rolos) for foto in rolo]


class Regressao(Modelo):
    """Regressão linear: uma altura mais um peso vezes cada atributo. O rótulo é um número, e a
    previsão também. É a conta da aula 15 sem a curva em S no fim."""

    def __init__(self, atributos, rotulo: str = "pontos", passos: int = 200, taxa: float = 0.4):
        super().__init__(atributos, rotulo)
        self.passos, self.taxa = passos, taxa
        self.pesos, self.altura = [], 0.0

    def treina(self, exemplos) -> "Regressao":
        exemplos = self._comeca(exemplos)
        pontos, alvos, n = [self.ponto(e) for e in exemplos], [e[self.rotulo] for e in exemplos], len(exemplos)
        self.pesos, self.altura = [0.0] * len(self.atributos), 0.0
        for _ in range(self.passos):                      # descer a ladeira do erro ao quadrado
            gradiente, na_altura = [0.0] * len(self.pesos), 0.0
            for x, alvo in zip(pontos, alvos):
                erro = self.altura + sum(p * v for p, v in zip(self.pesos, x)) - alvo
                na_altura += erro
                for i, v in enumerate(x):
                    gradiente[i] += erro * v
            self.altura -= self.taxa * na_altura / n
            self.pesos = [p - self.taxa * g / n for p, g in zip(self.pesos, gradiente)]
        return self

    def preve(self, exemplo: dict) -> float:
        x = self.ponto(exemplo)
        return self.altura + sum(p * v for p, v in zip(self.pesos, x))

    def valores(self) -> dict:
        """Quanto a previsão muda com uma unidade a mais de cada atributo: um peão, uma dama, um ponto de Elo."""
        if self.escala is None:
            raise ValueError("o modelo ainda não foi treinado")
        return {a: p / self.escala[a][1] for a, p in zip(self.atributos, self.pesos)}


class Media:
    """A linha de base de quem prevê números: responde sempre a média do treino."""

    def __init__(self, rotulo: str = "pontos"):
        self.rotulo, self.media = rotulo, None

    def treina(self, exemplos) -> "Media":
        rotulos = [e[self.rotulo] for e in exemplos]
        if not rotulos:
            raise ValueError("não dá para treinar sem exemplos")
        self.media = sum(rotulos) / len(rotulos)
        return self

    def preve(self, exemplo: dict) -> float:
        return self.media


def erro_tipico(modelo, exemplos) -> float:
    """A raiz da média dos erros ao quadrado, na mesma unidade do rótulo. Para a `Media`, medida no
    próprio treino, é o desvio padrão da aula 5."""
    exemplos = list(exemplos)
    if not exemplos:
        raise ValueError("não dá para medir sem exemplos")
    return sqrt(sum((modelo.preve(e) - e[modelo.rotulo]) ** 2 for e in exemplos) / len(exemplos))


def por_material(exemplos) -> dict:
    """{(damas, peões): (média dos pontos, quantas fotos)}. Cada foto conta dos dois lados do tabuleiro."""
    pontos = defaultdict(list)
    for e in exemplos:
        pontos[e["damas"], e["peoes"]].append(e["pontos"])
        pontos[-e["damas"], -e["peoes"]].append(1 - e["pontos"])
    return {chave: (sum(v) / len(v), len(v)) for chave, v in pontos.items()}


def em_peoes(valores: dict) -> dict:
    """Os valores do tabuleiro, na régua em que um peão vale 1. O que não é do tabuleiro (o Elo) sai."""
    peao = valores.get("peoes", 0)
    if peao <= 0:
        raise ValueError("sem um peão que valha alguma coisa, não há régua")
    return {a: valores[a] / peao for a in TABULEIRO if a in valores}


def avaliacao(valores: dict):
    """Uma função que dá nota à posição, para quem tem a vez, como a `material` da aula 11.
    Cada atributo depende só da peça e da casa: dá para somar antes, uma vez, e depois só consultar."""
    desconhecidos = set(valores) - set(TABULEIRO)
    if desconhecidos:
        raise ValueError(f"isto não se lê no tabuleiro: {', '.join(sorted(desconhecidos))}")
    tabela = [{0: 0.0} for _ in range(33)]
    for casa in range(1, 33):
        for peca in (-2, -1, 1, 2):
            sozinha = [0] * 33
            sozinha[casa] = peca
            conta = atributos(sozinha)
            tabela[casa][peca] = sum(valor * conta[a] for a, valor in valores.items())

    def avalia(jogo) -> float:
        return round(jogo.vez * sum(vale[peca] for vale, peca in zip(tabela, jogo.casas)), 3)
    return avalia


def robo(avalia, fundo: int):
    """O robô da aula 11, com a nota que você quiser: serve para o `duelo` da aula 13."""
    return lambda jogo, rng: pensa(jogo, fundo, rng, avalia)


def da_carla() -> Damas:
    """A posição que a Carla montou: três peões brancos, uma dama preta na última fila, brancas jogam."""
    jogo = Damas()
    jogo.casas = [0] * 33
    for casa, peca in ((10, 1), (17, 1), (22, 1), (29, -2)):
        jogo.casas[casa] = peca
    return jogo


MODELOS = (("peões e damas", ("peoes", "damas")),
           ("Elo, peões e damas", ("elo", "peoes", "damas")),
           ("Elo e o tabuleiro inteiro", ("elo",) + TABULEIRO))


def main() -> None:
    treino, valida, teste = partes(fotos())
    tudo = treino + valida
    print(f"{len(tudo)} fotos de {len({e['partida'] for e in tudo})} partidas no treino, "
          f"{len(teste)} de {len({e['partida'] for e in teste})} no teste")
    base = Media().treina(tudo)
    print(f"\n  {'modelo':<28}{'treino':>8}{'teste':>8}\n  {'sempre a média':<28}"
          f"{erro_tipico(base, tudo):>8.3f}{erro_tipico(base, teste):>8.3f}")
    for nome, quais in MODELOS:
        modelo = Regressao(quais).treina(tudo)
        print(f"  {nome:<28}{erro_tipico(modelo, tudo):>8.3f}{erro_tipico(modelo, teste):>8.3f}   "
              + ", ".join(f"{a} {v:.2f}" for a, v in em_peoes(modelo.valores()).items()))
    aprendida = avaliacao(em_peoes(modelo.valores()))
    medias = por_material(tudo)
    print("\npontos de quem tem, pela diferença de peões:")
    for damas, texto in ((0, "damas iguais"), (1, "uma dama a mais")):
        print(f"  {texto:<16}" + "".join(f"{p:>+4}: {medias[damas, p][0]:.2f} ({medias[damas, p][1]})" for p in range(-3, 3)))
    jogo = da_carla()
    print(f"\na posição da Carla, Elos iguais: {modelo.preve({'elo': 0, **atributos(jogo.casas)}):.2f} para as brancas")
    for fundo in range(1, 7):
        print(f"  {fundo} à frente: {Busca(avalia=aprendida).nota(jogo, fundo):.2f}")
    placar = duelo(robo(aprendida, 2), robo(avaliacao({"peoes": 1, "damas": 1}), 2), Damas, 100, 2026)
    print(f"\nduelo, 2 lances à frente: aprendida {placar[0]}, empates {placar[1]}, peça é peça {placar[2]}")


if __name__ == "__main__":
    main()
