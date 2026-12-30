"""Aula 15: prever o vencedor no meio da partida. Vizinhos próximos, regressão logística e a matriz de confusão.

    python3 -m laboratorio.classificar

A liga é a da aula 9: dezesseis robôs, duas mil partidas, a semente 2026. Cada partida é jogada
de novo, igual, e o tabuleiro é fotografado num lance. O que se sabe nesse lance: a diferença de
Elo, que já existia antes da partida, e a diferença de peças no tabuleiro.
"""

from collections import Counter
from math import exp, log, sqrt

from laboratorio.aprender import Tabela, acerto, margem
from laboratorio.arena import cuidado, pensa, temporada
from laboratorio.damas import Damas
from laboratorio.relacao import AQUECIMENTO

LANCE = 20                 # a partida mais curta da liga tem 24 lances: no 20, todas ainda estão em jogo


def diferenca_de_pecas(casas) -> int:
    """Peças brancas menos peças pretas, contando a dama como uma peça."""
    return sum(1 for c in casas if c > 0) - sum(1 for c in casas if c < 0)


def liga(lance: int = LANCE, partidas: int = 2_000, semente: int = 2026) -> list:
    """A temporada da aula 9, jogada de novo, com o que se sabe de cada partida no `lance`.
    Também guarda a diferença de peças na metade da partida, que só se sabe no fim."""
    if lance < 1:
        raise ValueError("o lance começa em 1")
    fotos = []

    def joga_e_fotografa(brancas, pretas, rng):           # o mesmo `joga` da aula 9, lance por lance
        jogo, lances, tabuleiros = Damas(), 0, []
        while jogo.resultado() is None:
            robo = brancas if jogo.vez == 1 else pretas
            pensou = rng.random() < cuidado(robo)
            jogo.joga(pensa(jogo, rng) if pensou else rng.choice(jogo.lances()))
            lances += 1
            tabuleiros.append(diferenca_de_pecas(jogo.casas))
        if lances < lance:
            raise ValueError(f"uma partida acabou no lance {lances}, antes do {lance}")
        fotos.append((tabuleiros[lance - 1], tabuleiros[lances // 2 - 1]))
        return jogo.resultado(), lances

    linhas = temporada(partidas, semente, partida=joga_e_fotografa)
    return [{"partida": l["partida"], "brancas": l["brancas"], "pretas": l["pretas"],
             "elo": l["elo_brancas"] - l["elo_pretas"], "pecas": pecas, "na_metade": metade,
             "metade": l["lances"] // 2, "vencedor": l["vencedor"]}
            for l, (pecas, metade) in zip(linhas, fotos)]


def partes(exemplos, aquecimento: int = AQUECIMENTO, validacao: int = 1_200, teste: int = 1_600) -> tuple:
    """Pela ordem das partidas: o aquecimento fica de fora, depois treino, validação e teste."""
    if not aquecimento < validacao < teste:
        raise ValueError("as partes precisam vir em ordem")
    treino = [e for e in exemplos if aquecimento < e["partida"] <= validacao]
    valida = [e for e in exemplos if validacao < e["partida"] <= teste]
    testa = [e for e in exemplos if e["partida"] > teste]
    return treino, valida, testa


def padroniza(exemplos, atributos) -> dict:
    """A média e o desvio padrão de cada atributo, medidos no treino."""
    exemplos = list(exemplos)
    if not exemplos:
        raise ValueError("não dá para padronizar sem exemplos")
    escala = {}
    for a in atributos:
        valores = [e[a] for e in exemplos]
        media = sum(valores) / len(valores)
        desvio = sqrt(sum((v - media) ** 2 for v in valores) / len(valores))
        if desvio == 0:
            raise ValueError(f"{a} não muda no treino")
        escala[a] = (media, desvio)
    return escala


class Modelo:
    """O que os dois modelos têm em comum: os atributos, o rótulo e a régua de cada atributo."""

    def __init__(self, atributos, rotulo: str = "vencedor", padronizar: bool = True):
        if not atributos:
            raise ValueError("o modelo precisa de ao menos um atributo")
        self.atributos, self.rotulo, self.padronizar = tuple(atributos), rotulo, padronizar
        self.escala = None

    def ponto(self, exemplo: dict) -> list:
        """O exemplo como uma lista de números. Padronizado: quantos desvios longe da média."""
        if self.escala is None:
            raise ValueError("o modelo ainda não foi treinado")
        faltam = [a for a in self.atributos if a not in exemplo]
        if faltam:
            raise ValueError(f"o exemplo não tem {', '.join(faltam)}")
        if not self.padronizar:
            return [exemplo[a] for a in self.atributos]
        return [(exemplo[a] - self.escala[a][0]) / self.escala[a][1] for a in self.atributos]

    def _comeca(self, exemplos) -> list:
        exemplos = list(exemplos)
        if not exemplos:
            raise ValueError("não dá para treinar sem exemplos")
        self.escala = padroniza(exemplos, self.atributos) if self.padronizar else {}
        return exemplos


class Vizinhos(Modelo):
    """Os k vizinhos mais próximos: guarda o treino e, para prever, olha os k exemplos mais
    perto e fica com o rótulo que mais aparece entre eles. Empate: o do vizinho mais perto."""

    def __init__(self, atributos, k: int, rotulo: str = "vencedor", padronizar: bool = True):
        super().__init__(atributos, rotulo, padronizar)
        if k < 1:
            raise ValueError("k precisa ser pelo menos 1")
        self.k, self.guardados = k, []

    def treina(self, exemplos) -> "Vizinhos":
        exemplos = self._comeca(exemplos)
        self.guardados = [(self.ponto(e), e[self.rotulo]) for e in exemplos]
        return self

    def vizinhos(self, exemplo: dict) -> list:
        """Os rótulos dos k mais perto, do mais perto ao mais longe."""
        x = self.ponto(exemplo)
        perto = sorted(self.guardados, key=lambda g: sum((a - b) ** 2 for a, b in zip(g[0], x)))
        return [rotulo for _, rotulo in perto[:self.k]]

    def preve(self, exemplo: dict):
        rotulos = self.vizinhos(exemplo)
        contas = Counter(rotulos)
        mais = max(contas.values())
        return next(r for r in rotulos if contas[r] == mais)


def sigmoide(z: float) -> float:
    """A curva em S: leva qualquer número para entre 0 e 1."""
    return 1 / (1 + exp(-z)) if z >= 0 else exp(z) / (1 + exp(z))


class Logistica(Modelo):
    """Regressão logística: uma soma com pesos, passada pela curva em S, dá a chance do `sim`.
    Prevê `sim` quando a chance passa de meio; senão, o rótulo mais comum entre os outros."""

    def __init__(self, atributos, sim: str = "brancas", rotulo: str = "vencedor",
                 padronizar: bool = True, passos: int = 300, taxa: float = 1.0):
        super().__init__(atributos, rotulo, padronizar)
        self.sim, self.passos, self.taxa = sim, passos, taxa
        self.pesos, self.altura, self.nao = [], 0.0, None

    def chance(self, exemplo: dict) -> float:
        x = self.ponto(exemplo)
        return sigmoide(self.altura + sum(p * v for p, v in zip(self.pesos, x)))

    def treina(self, exemplos) -> "Logistica":
        exemplos = self._comeca(exemplos)
        outros = Counter(e[self.rotulo] for e in exemplos if e[self.rotulo] != self.sim)
        if not outros or sum(outros.values()) == len(exemplos):
            raise ValueError(f"o treino precisa de exemplos com e sem {self.sim}")
        self.nao = outros.most_common(1)[0][0]
        pontos = [self.ponto(e) for e in exemplos]
        alvos = [1.0 if e[self.rotulo] == self.sim else 0.0 for e in exemplos]
        n = len(exemplos)
        self.pesos, self.altura = [0.0] * len(self.atributos), 0.0
        for _ in range(self.passos):                      # descer a ladeira do erro, um passo de cada vez
            gradiente, na_altura = [0.0] * len(self.pesos), 0.0
            for x, alvo in zip(pontos, alvos):
                erro = sigmoide(self.altura + sum(p * v for p, v in zip(self.pesos, x))) - alvo
                na_altura += erro
                for i, v in enumerate(x):
                    gradiente[i] += erro * v
            self.altura -= self.taxa * na_altura / n
            self.pesos = [p - self.taxa * g / n for p, g in zip(self.pesos, gradiente)]
        return self

    def preve(self, exemplo: dict):
        return self.sim if self.chance(exemplo) >= 0.5 else self.nao

    def custo(self, exemplos) -> float:
        """A média do −log da chance que o modelo deu ao que aconteceu. Menor é melhor."""
        total = 0.0
        for e in exemplos:
            p = self.chance(e) if e[self.rotulo] == self.sim else 1 - self.chance(e)
            total -= log(max(p, 1e-300))              # chance zero no que aconteceu: custo enorme, não infinito
        return total / len(exemplos)


def confusao(modelo, exemplos) -> Counter:
    """Quantas vezes cada (o que aconteceu, o que o modelo disse)."""
    return Counter((e[modelo.rotulo], modelo.preve(e)) for e in exemplos)


def mostra_confusao(contas: Counter, rotulos) -> str:
    """A matriz de confusão: cada linha é o que aconteceu, cada coluna o que o modelo disse."""
    linhas = [f"  {'aconteceu / disse':<18}" + "".join(f"{r:>9}" for r in rotulos)]
    for real in rotulos:
        linhas.append(f"  {real:<18}" + "".join(f"{contas.get((real, disse), 0):>9}" for disse in rotulos))
    return "\n".join(linhas)


def escala_do_elo(modelo: Logistica) -> float:
    """O número do Elo que esta regressão encontrou: quantos pontos multiplicam a chance por 10.
    Na Arena (aula 9), são 400."""
    if modelo.atributos != ("elo",):
        raise ValueError("só vale para a regressão com o Elo sozinho")
    por_ponto = modelo.pesos[0] / (modelo.escala["elo"][1] if modelo.padronizar else 1)
    return log(10) / por_ponto


def escolhe_k(atributos, treino, valida, ks=(1, 5, 15, 31, 61), padronizar=True) -> tuple:
    """Treina um vizinhos para cada k e fica com o que mais acerta na validação (o primeiro, no empate)."""
    notas = [(acerto(Vizinhos(atributos, k, padronizar=padronizar).treina(treino), valida), k) for k in ks]
    melhor = max(nota for nota, _ in notas)
    return next(k for nota, k in notas if nota == melhor), notas


def main() -> None:
    exemplos = liga()
    treino, valida, teste = partes(exemplos)
    print(f"liga da aula 9: {len(treino)} partidas no treino, {len(valida)} na validação, {len(teste)} no teste")
    tudo = treino + valida
    na_metade = [{**e, "pecas": e["na_metade"]} for e in exemplos]
    t_metade, v_metade, s_metade = partes(na_metade)
    print(f"\nparando na metade (só se sabe no fim): peças acerta"
          f" {100 * acerto(Tabela(['pecas']).treina(t_metade + v_metade), s_metade):.2f}% no teste")
    print(f"\n  {'modelo':<40}{'treino':>9}{'teste':>9}")
    linhas = [("nenhum atributo (o mais comum)", Tabela().treina(tudo)),
              (f"peças no lance {LANCE}, tabela", Tabela(["pecas"]).treina(tudo)),
              ("Elo, logística", Logistica(["elo"]).treina(tudo)),
              ("Elo e peças, logística", Logistica(["elo", "pecas"]).treina(tudo))]
    for padronizar in (False, True):
        k, _ = escolhe_k(["elo", "pecas"], treino, valida, padronizar=padronizar)
        nome = f"Elo e peças, {k} vizinhos" + ("" if padronizar else ", sem padronizar")
        linhas.append((nome, Vizinhos(["elo", "pecas"], k, padronizar=padronizar).treina(tudo)))
    for nome, modelo in linhas:
        print(f"  {nome:<40}{100 * acerto(modelo, tudo):>8.2f}%{100 * acerto(modelo, teste):>8.2f}%")
    print(f"  {len(teste)} no teste: margem de até {100 * margem(0.5, len(teste)):.1f} pontos")
    elo = linhas[2][1]
    print(f"\nescala do Elo pela logística: {escala_do_elo(elo):.0f} pontos (a Arena usa 400)")
    melhor = linhas[3][1]
    print(f"\nmatriz de confusão de Elo e peças, logística, no teste:")
    print(mostra_confusao(confusao(melhor, teste), ["brancas", "pretas", "empate"]))


if __name__ == "__main__":
    main()
