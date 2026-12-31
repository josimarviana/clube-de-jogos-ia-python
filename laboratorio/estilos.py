"""Aula 18: grupos sem rótulo. O k-médias, quantos grupos usar e o quanto confiar neles.

    python3 -m laboratorio.estilos

Cada robô da turma jogou quatrocentas mãos de truco. O que se sabe dele são três números: de quantas
mãos grita, quantos gritos são blefe e quantos gritos dos outros aceita. Ninguém disse o tipo de ninguém.
"""

import random
from math import dist, sqrt

from laboratorio.classificar import padroniza
from laboratorio.mesa import MAOS, caderno, fichas, gritos, robos_novos, tabela, taxas
from laboratorio.truco import ZAP

ATRIBUTOS = ("grita", "blefa", "aceita")


def pontos(exemplos, atributos=ATRIBUTOS) -> list:
    """Cada exemplo como um ponto, na régua padronizada da aula 15."""
    regua = padroniza(exemplos, atributos)
    return [tuple((e[a] - regua[a][0]) / regua[a][1] for a in atributos) for e in exemplos]


def media(grupo) -> tuple:
    """O centro de um grupo: a média em cada atributo."""
    return tuple(sum(coluna) / len(grupo) for coluna in zip(*grupo))


def mais_perto(ponto, centros) -> int:
    """O número do centro mais próximo (o primeiro, no empate)."""
    return min(range(len(centros)), key=lambda c: dist(ponto, centros[c]))


def uma_vez(dados, k: int, rng: random.Random) -> tuple:
    """Uma rodada do k-médias, a partir de k pontos sorteados: (soma, grupos, centros).
    `grupos[i]` é o número do grupo do ponto i."""
    centros, grupos = rng.sample(dados, k), None
    while True:
        novos = [mais_perto(p, centros) for p in dados]
        if novos == grupos:
            return soma(dados, grupos, centros), grupos, centros
        grupos = novos
        for c in range(k):
            membros = [p for p, g in zip(dados, grupos) if g == c]
            if membros:                                 # um grupo vazio fica com o centro onde estava
                centros[c] = media(membros)


def soma(dados, grupos, centros) -> float:
    """A soma dos quadrados das distâncias de cada ponto ao centro do grupo dele."""
    return sum(dist(p, centros[g]) ** 2 for p, g in zip(dados, grupos))


def k_medias(dados, k: int, tentativas: int = 20, semente: int = 2026) -> tuple:
    """A melhor de várias rodadas: a de menor soma. Os grupos saem do maior para o menor."""
    dados = list(dados)
    if not 1 <= k <= len(set(dados)):
        raise ValueError("o número de grupos vai de 1 até o de pontos diferentes")
    if tentativas < 1:
        raise ValueError("é preciso ao menos uma tentativa")
    rng = random.Random(semente)
    total, grupos, centros = min((uma_vez(dados, k, rng) for _ in range(tentativas)), key=lambda r: r[0])
    ordem = sorted(range(k), key=lambda c: (-grupos.count(c), centros[c]))
    return total, [ordem.index(g) for g in grupos], [centros[c] for c in ordem]


def silhuetas(dados, grupos) -> list:
    """Para cada ponto, (b − a) / o maior dos dois: `a` é a distância média aos do próprio grupo, e `b`,
    a distância média aos do grupo vizinho mais próximo. Perto de 1, está bem no grupo; perto de 0, na fronteira."""
    if len(set(grupos)) < 2:
        raise ValueError("a silhueta compara grupos: precisa de ao menos dois")
    notas = []
    for i, p in enumerate(dados):
        longe = {}
        for j, q in enumerate(dados):
            if i != j:
                longe.setdefault(grupos[j], []).append(dist(p, q))
        do_meu = longe.pop(grupos[i], None)
        if do_meu is None:                              # sozinho no grupo
            notas.append(0.0)
            continue
        a, b = sum(do_meu) / len(do_meu), min(sum(d) / len(d) for d in longe.values())
        notas.append((b - a) / max(a, b) if max(a, b) else 0.0)
    return notas


def silhueta(dados, grupos) -> float:
    """A média das silhuetas."""
    notas = silhuetas(dados, grupos)
    return sum(notas) / len(notas)


def embaralha(dados, rng: random.Random) -> list:
    """Os mesmos números, com cada coluna embaralhada: ninguém mais tem um jeito."""
    colunas = [list(coluna) for coluna in zip(*dados)]
    for coluna in colunas:
        rng.shuffle(coluna)
    return list(zip(*colunas))


def sem_grupos(dados, k: int, vezes: int = 100, semente: int = 2026) -> list:
    """A silhueta que o k-médias consegue em tabelas embaralhadas, da menor para a maior."""
    rng, notas = random.Random(semente), []
    for _ in range(vezes):
        falsos = embaralha(dados, rng)
        notas.append(silhueta(falsos, k_medias(falsos, k, 5)[1]))
    return sorted(notas)


def mesmos_pares(um, outro) -> float:
    """A parte dos pares em que as duas divisões concordam: juntos nas duas, ou separados nas duas.
    Não depende do número que cada grupo recebeu."""
    if len(um) != len(outro) or len(um) < 2:
        raise ValueError("as duas divisões precisam ter os mesmos pontos, e ao menos dois")
    pares = [(i, j) for i in range(len(um)) for j in range(i)]
    return sum((um[i] == um[j]) == (outro[i] == outro[j]) for i, j in pares) / len(pares)


def centro(exemplos, atributos=ATRIBUTOS) -> dict:
    """O centro de um grupo na régua de cada atributo, para poder ler."""
    exemplos = list(exemplos)
    if not exemplos:
        raise ValueError("um grupo vazio não tem centro")
    return {a: sum(e[a] for e in exemplos) / len(exemplos) for a in atributos}


def metades(maos: dict) -> tuple:
    """A tabela da primeira e a da segunda metade das mãos de cada robô."""
    return (tabela({nome: jogadas[:len(jogadas) // 2] for nome, jogadas in maos.items()}),
            tabela({nome: jogadas[len(jogadas) // 2:] for nome, jogadas in maos.items()}))


def palpites(robos: list, grupos: list, novos: dict, vistas: int) -> dict:
    """Um robô novo jogou só `vistas` mãos. Quanto ele vai gritar e aceitar nas duzentas últimas? Três
    palpites, e o erro típico de cada um, em pontos de porcentagem: a média de todos os robôs, o centro
    do grupo mais perto e o que ele mesmo fez até ali."""
    dois = ("grita", "aceita")                          # `blefa` precisa de gritos, e em poucas mãos eles faltam
    regua = padroniza(robos, dois)

    def ponto(e):
        return tuple((e[a] - regua[a][0]) / regua[a][1] for a in dois)

    centros = [centro([e for e, x in zip(robos, grupos) if x == g], dois) for g in range(max(grupos) + 1)]
    todos, erros = centro(robos, dois), {"todos": 0.0, "grupo": 0.0, "dele": 0.0}
    for maos in novos.values():
        dele, fim = taxas(maos[:vistas]), taxas(maos[-200:])
        do_grupo = centros[mais_perto(ponto(dele), [ponto(c) for c in centros])]
        for nome, palpite in (("todos", todos), ("grupo", do_grupo), ("dele", dele)):
            erros[nome] += sum((palpite[a] - fim[a]) ** 2 for a in dois)
    return {nome: sqrt(erro / (len(dois) * len(novos))) for nome, erro in erros.items()}


def main() -> None:
    maos = caderno(fichas())
    robos = tabela(maos)
    dados = pontos(robos)
    print(f"{len(robos)} robôs, {MAOS} mãos cada um")
    print(f"\n  {'':<8}{'grita':>7}{'blefa':>7}{'aceita':>8}")
    for robo in robos[:3]:
        print(f"  {robo['nome']:<8}{robo['grita']:>6.0f}%{robo['blefa']:>6.0f}%{robo['aceita']:>7.0f}%")
    gritou = gritos(maos["Bruno"])
    print(f"  Bruno: {len(gritou)} gritos, {sum(m['maior'] == ZAP for m in gritou)} com o zap")

    rng = random.Random(2026)
    somas = [uma_vez(dados, 3, rng)[0] for _ in range(1000)]
    print(f"\nmil começos com três grupos: soma de {min(somas):.1f} a {max(somas):.1f}, "
          f"e a menor em {sum(s < min(somas) + 0.05 for s in somas)}")

    print(f"\n  {'grupos':<8}{'soma':>7}{'silhueta':>10}{'embaralhada':>13}{'metades':>9}")
    um, outro = map(pontos, metades(maos))
    for k in range(1, 9):
        total, grupos, _ = k_medias(dados, k)
        linha = f"  {k:<8}{total:>7.1f}"
        if k > 1:
            falsas = sem_grupos(dados, k)
            iguais = mesmos_pares(k_medias(um, k)[1], k_medias(outro, k)[1])
            linha += f"{silhueta(dados, grupos):>10.2f}{sum(falsas) / len(falsas):>13.2f}{100 * iguais:>8.0f}%"
        print(linha)

    _, grupos, _ = k_medias(dados, 3)
    print(f"\n  {'grupo':<7}{'robôs':>6}{'grita':>8}{'blefa':>8}{'aceita':>8}  quem está nele")
    for g in range(3):
        do_grupo = [robo for robo, x in zip(robos, grupos) if x == g]
        c = centro(do_grupo)
        nomes = ", ".join(robo["nome"] for robo in do_grupo if not robo["nome"].startswith("r"))
        print(f"  {g + 1:<7}{len(do_grupo):>6}{c['grita']:>7.0f}%{c['blefa']:>7.0f}%{c['aceita']:>7.0f}%  {nomes}")
    notas = silhuetas(dados, grupos)
    print("\nna fronteira: " + ", ".join(f"{robo['nome']} ({nota:.2f})" for nota, robo in
                                       sorted(zip(notas, robos), key=lambda x: x[0])[:3]))
    dois = ("grita", "blefa")
    print("só com grita e blefa: " + ", ".join(
        f"{k} grupos {silhueta(pontos(robos, dois), k_medias(pontos(robos, dois), k)[1]):.2f}" for k in (2, 3, 4)))

    novos = caderno(robos_novos(), semente=500_000)
    print(f"\n  {'mãos vistas':<13}{'todos':>7}{'grupo':>7}{'dele':>7}   erro do palpite, em {len(novos)} robôs novos")
    for vistas in (4, 10, 20, 40, 200):
        erro = palpites(robos, grupos, novos, vistas)
        print(f"  {vistas:<13}{erro['todos']:>7.1f}{erro['grupo']:>7.1f}{erro['dele']:>7.1f}")


if __name__ == "__main__":
    main()
