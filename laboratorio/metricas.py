"""Aula 19: além do acerto. Precisão, revocação e F1, a validação cruzada e o erro de cada grupo.

    python3 -m laboratorio.metricas

O rótulo é 1 se o sócio venceu o robô do clube, 0 se não. O modelo do Bruno olha a hora e a cor das peças.
"""

import random
from collections import namedtuple

from laboratorio.aprender import Tabela, acerto
from laboratorio.classificar import Logistica
from laboratorio.clube import planilha, socios


def parte(quantos: int, de: int):
    """Uma divisão que pode não existir: None quando não há de onde tirar a parte."""
    return quantos / de if de else None


class Contas(namedtuple("Contas", "vp fp fn vn")):
    """As quatro casas da matriz de confusão, para a pergunta "venceu?".
    vp: disse sim e era; fp: disse sim e não era; fn: disse não e era; vn: disse não e não era."""

    @property
    def acerto(self):
        """De todos os exemplos, quantos ele acertou."""
        return parte(self.vp + self.vn, sum(self))

    @property
    def precisao(self):
        """Dos que ele disse que sim, quantos eram."""
        return parte(self.vp, self.vp + self.fp)

    @property
    def revocacao(self):
        """Dos que eram sim, quantos ele achou."""
        return parte(self.vp, self.vp + self.fn)

    @property
    def f1(self):
        """Um número só para as duas, puxado para a menor."""
        return parte(2 * self.vp, 2 * self.vp + self.fp + self.fn)


def contas(modelo, exemplos, sim=1, corte: float = None) -> Contas:
    """Compara o modelo com o que aconteceu. Com `corte`, diz sim quando a chance chega nele."""
    exemplos = list(exemplos)
    if not exemplos:
        raise ValueError("não dá para medir sem exemplos")
    casas = {(True, True): 0, (False, True): 0, (True, False): 0, (False, False): 0}
    for e in exemplos:
        disse = modelo.preve(e) == sim if corte is None else modelo.chance(e) >= corte
        casas[e[modelo.rotulo] == sim, disse] += 1
    return Contas(casas[True, True], casas[False, True], casas[True, False], casas[False, False])


def fatias(exemplos, k: int, rng: random.Random, grupo: str = None) -> list:
    """Embaralha e reparte em k fatias. Com `grupo`, quem tem o mesmo valor fica inteiro numa fatia só."""
    exemplos = list(exemplos)
    chaves = sorted({e[grupo] for e in exemplos}) if grupo else list(range(len(exemplos)))
    if not 2 <= k <= len(chaves):
        raise ValueError(f"dá para fazer de 2 a {len(chaves)} fatias")
    rng.shuffle(chaves)
    if not grupo:
        return [[exemplos[i] for i in chaves[f::k]] for f in range(k)]
    onde = {chave: posicao % k for posicao, chave in enumerate(chaves)}
    return [[e for e in exemplos if onde[e[grupo]] == f] for f in range(k)]


def cruzada(cria, exemplos, k: int = 5, semente: int = 2026, grupo: str = None) -> list:
    """O acerto em cada fatia, com um modelo novo treinado nas outras. `cria()` devolve um modelo sem treino."""
    partes = fatias(exemplos, k, random.Random(semente), grupo)
    notas = []
    for f, prova in enumerate(partes):
        treino = [e for g, fatia in enumerate(partes) if g != f for e in fatia]
        notas.append(acerto(cria().treina(treino), prova))
    return notas


def media(notas) -> float:
    return sum(notas) / len(notas)


def por_grupo(modelo, exemplos, chave: str) -> dict:
    """As contas de cada grupo, separadas."""
    grupos = {}
    for e in exemplos:
        grupos.setdefault(e[chave], []).append(e)
    return {g: contas(modelo, grupos[g]) for g in sorted(grupos)}


def vitorias(exemplos, *chaves) -> dict:
    """Quantas partidas há em cada combinação das chaves, e a parte vencida: {casa: (quantas, parte)}."""
    casas = {}
    for e in exemplos:
        casas.setdefault(tuple(e[c] for c in chaves), []).append(e["venceu"])
    return {casa: (len(v), sum(v) / len(v)) for casa, v in sorted(casas.items())}


def da_hora() -> Logistica:
    """O modelo do Bruno."""
    return Logistica(["hora", "brancas"], sim=1, rotulo="venceu")


def do_tempo() -> Logistica:
    """O modelo com o que a Carla achou: se o sócio é iniciante."""
    return Logistica(["iniciante", "brancas"], sim=1, rotulo="venceu")


def com_os_dois() -> Logistica:
    return Logistica(["hora", "iniciante", "brancas"], sim=1, rotulo="venceu")


def tabela(*atributos):
    return lambda: Tabela(atributos, rotulo="venceu")


def pc(valor) -> str:
    return "—" if valor is None else f"{100 * valor:.1f}%"


def linha(nome: str, c: Contas) -> str:
    return f"  {nome:<26}{pc(c.acerto):>8}{pc(c.precisao):>10}{pc(c.revocacao):>11}{pc(c.f1):>8}   {tuple(c)}"


def main() -> None:
    lista = socios()
    clube = planilha(lista)
    seguinte = planilha(lista, 1_000, 2027)             # os mesmos sócios, no mês seguinte
    print(f"{len(clube)} partidas, {len(lista)} sócios; venceram {pc(media([e['venceu'] for e in clube]))}")
    print("\nquem vence, por turno e por turno e tempo de clube (0 não, 1 sim)")
    for casa, (n, p) in {**vitorias(clube, "noite"), **vitorias(clube, "noite", "iniciante")}.items():
        nome = f"noite {casa[0]}" + (f", iniciante {casa[1]}" if len(casa) > 1 else "")
        print(f"  {nome:<26}{n:>6}{pc(p):>8}")

    ninguem, hora, tempo, dois = [c().treina(clube) for c in (tabela(), da_hora, do_tempo, com_os_dois)]
    print(f"\npesos com a hora: {[round(p, 2) for p in hora.pesos]}; com os dois: {[round(p, 2) for p in dois.pesos]}")
    print(f"\nno mês seguinte{'':<13}{'acerto':>8}{'precisão':>10}{'revocação':>11}{'F1':>8}   (vp, fp, fn, vn)")
    for nome, modelo in (("ninguém vence", ninguem), ("hora e cor", hora), ("iniciante e cor", tempo)):
        print(linha(nome, contas(modelo, seguinte)))
    for corte in (0.2, 0.3, 0.4, 0.5, 0.6):
        print(linha(f"hora e cor, corte {corte}", contas(hora, seguinte, corte=corte)))
    for nome, modelo in (("hora e cor", hora), ("iniciante e cor", tempo)):
        for chave in ("noite", "iniciante"):
            for g, c in por_grupo(modelo, seguinte, chave).items():
                print(linha(f"{nome}, {chave} {g}", c))

    novos = planilha(socios(2076, 40, 41), 1_000, 2028)
    print(f"\n{'validação cruzada, 5 fatias':<30}{'treino':>8}{'partidas':>10}{'sócios':>8}{'mês seg.':>10}{'novos':>8}")
    for nome, cria in (("ninguém vence", tabela()), ("nome", tabela("nome")), ("nome e hora", tabela("nome", "hora")),
                       ("nome, hora e cor", tabela("nome", "hora", "brancas")), ("hora e cor", da_hora),
                       ("iniciante e cor", do_tempo)):
        modelo, soltas = cria().treina(clube), cruzada(cria, clube)
        print(f"  {nome:<28}{pc(acerto(modelo, clube)):>8}{pc(media(soltas)):>10}"
              f"{pc(media(cruzada(cria, clube, grupo='nome'))):>8}{pc(acerto(modelo, seguinte)):>10}"
              f"{pc(acerto(modelo, novos)):>8}   fatias {[round(100 * n, 1) for n in soltas]}")

    trocada = planilha(lista, 1_000, 2027, turma="tarde")
    print("\nse a turma dos iniciantes mudar para a tarde")
    for (de_noite,), (n, p) in vitorias(trocada, "noite").items():
        print(f"  noite {de_noite}: {n} partidas, venceram {pc(p)}")
    for nome, modelo in (("ninguém vence", ninguem), ("hora e cor", hora), ("iniciante e cor", tempo)):
        print(linha(nome, contas(modelo, trocada)))


if __name__ == "__main__":
    main()
