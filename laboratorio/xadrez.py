"""O xadrez, com as regras do livro 2: roque, en passant, promoção, mate, afogamento. Vem pronto.

As casas vão de 0 (a8) a 63 (h1), linha por linha, como quem lê o tabuleiro de cima para baixo.
Peças: maiúsculas são brancas, minúsculas são pretas, "." é casa vazia. As letras são as do livro 2, em português:
P peão, C cavalo, B bispo, T torre, D dama, R rei.

    jogo = Xadrez()
    jogo.lances()        # os lances permitidos, como (saída, chegada, promoção)
    jogo.joga(lance)     # faz um deles e passa a vez
    jogo.resultado()     # "brancas", "pretas", "empate" ou None, se ainda não acabou
    segue("e2e4 e7e5")   # a posição depois destes lances

Empata por afogamento, por 50 lances de cada lado sem captura nem peão, e quando sobram só os reis.
A repetição de posição não é conferida.
"""

INICIO = "tcbdrbct/pppppppp/......../......../......../......../PPPPPPPP/TCBDRBCT"
SEM_AVANCO = 100                                    # 50 lances de cada lado
COLUNAS = "abcdefgh"


def _alvos(passos, longe: bool) -> list:
    """Para cada casa, as casas em cada direção, até a borda ou só a primeira."""
    tabela = []
    for casa in range(64):
        raios = []
        for dl, dc in passos:
            raio, l, c = [], casa // 8 + dl, casa % 8 + dc
            while 0 <= l < 8 and 0 <= c < 8:
                raio.append(8 * l + c)
                if not longe:
                    break
                l, c = l + dl, c + dc
            if raio:
                raios.append(tuple(raio))
        tabela.append(tuple(raios))
    return tabela


RETAS, DIAGONAIS = ((-1, 0), (1, 0), (0, -1), (0, 1)), ((-1, -1), (-1, 1), (1, -1), (1, 1))
SALTOS = ((-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1))
ALVOS = {"T": _alvos(RETAS, True), "B": _alvos(DIAGONAIS, True), "D": _alvos(RETAS + DIAGONAIS, True),
         "R": _alvos(RETAS + DIAGONAIS, False), "C": _alvos(SALTOS, False)}
PULO = [tuple(raio[0] for raio in raios) for raios in ALVOS["C"]]
PASSO = [tuple(raio[0] for raio in raios) for raios in ALVOS["R"]]
MINHAS = {1: frozenset("PCBTDR"), -1: frozenset("pcbtdr")}
TIPO = {p: p.upper() for p in "PCBTDRpcbtdr"}
# quem sai destas casas (ou é tomado nelas) acaba com o roque daquele lado
PERDE = {60: "RD", 63: "R", 56: "D", 4: "rd", 7: "r", 0: "d"}


def nome(lance) -> str:
    """(52, 36, "") vira "e2e4"."""
    saida, chegada, promocao = lance
    return f"{COLUNAS[saida % 8]}{8 - saida // 8}{COLUNAS[chegada % 8]}{8 - chegada // 8}{promocao.lower()}"


def segue(texto: str) -> "Xadrez":
    """A posição depois de uma lista de lances: segue("e2e4 e7e5 g1f3")."""
    jogo = Xadrez()
    for escrito in texto.split():
        jogo.joga(next((lance for lance in jogo.lances() if nome(lance) == escrito), escrito))
    return jogo


class Xadrez:
    def __init__(self, tabuleiro: str = INICIO, vez: int = 1, roques: str = "RDrd", passagem: int = -1):
        """roques: R e D são o roque pequeno e o grande das brancas. passagem: a casa do en passant, ou -1."""
        self.casas = list(tabuleiro.replace("/", ""))
        if len(self.casas) != 64 or self.casas.count("R") != 1 or self.casas.count("r") != 1:
            raise ValueError("o tabuleiro pede 64 casas e um rei de cada lado")
        self.vez, self.roques, self.passagem, self.parado = vez, roques, passagem, 0
        self._lances = None

    def rei(self, lado: int) -> int:
        return self.casas.index("R" if lado == 1 else "r")

    def atacada(self, casa: int, por: int) -> bool:
        """Alguma peça de `por` alcança esta casa?"""
        casas = self.casas
        cavalo, rei, torre, bispo, dama, peao = "CRTBDP" if por == 1 else "crtbdp"
        for alvo in PULO[casa]:
            if casas[alvo] == cavalo:
                return True
        for pecas, tabela in (((torre, dama), ALVOS["T"]), ((bispo, dama), ALVOS["B"])):
            for raio in tabela[casa]:
                for alvo in raio:
                    peca = casas[alvo]
                    if peca != ".":
                        if peca in pecas:
                            return True
                        break
        for alvo in PASSO[casa]:
            if casas[alvo] == rei:
                return True
        atras, coluna = casa + 8 * por, casa % 8     # o peão branco ataca para cima
        if 0 <= atras < 64:
            return coluna > 0 and casas[atras - 1] == peao or coluna < 7 and casas[atras + 1] == peao
        return False

    def xeque(self) -> bool:
        """O rei de quem tem a vez está atacado?"""
        return self.atacada(self.rei(self.vez), -self.vez)

    def lances(self) -> list:
        if self._lances is None:
            self._lances = [lance for lance in self._possiveis() if self._permitido(lance)]
        return self._lances

    def joga(self, lance) -> None:
        if lance not in self.lances():
            raise ValueError(f"lance não permitido: {lance}")
        self._mexe(lance)

    def resultado(self):
        if not self.lances():
            if not self.xeque():
                return "empate"                     # afogado
            return "pretas" if self.vez == 1 else "brancas"
        if self.parado >= SEM_AVANCO or self.casas.count(".") == 62:
            return "empate"
        return None

    def _mexe(self, lance) -> None:
        saida, chegada, promocao = lance
        casas, vez = self.casas, self.vez
        peca, tomada = casas[saida], casas[chegada]
        casas[saida], casas[chegada] = ".", peca
        passagem, self.passagem = self.passagem, -1
        self.parado = self.parado + 1 if tomada == "." else 0
        if peca in "Pp":
            self.parado = 0
            if promocao:
                casas[chegada] = promocao if vez == 1 else promocao.lower()
            elif chegada == passagem:
                casas[chegada + 8 * vez] = "."      # o peão tomado de passagem
            elif abs(chegada - saida) == 16:
                self.passagem = (saida + chegada) // 2
        elif peca in "Rr" and abs(chegada - saida) == 2:
            de, para = (chegada + 1, chegada - 1) if chegada > saida else (chegada - 2, chegada + 1)
            casas[para], casas[de] = casas[de], "."      # a torre passa por cima
        if self.roques:
            for casa in (saida, chegada):
                for lado in PERDE.get(casa, ""):
                    self.roques = self.roques.replace(lado, "")
        self.vez, self._lances = -vez, None

    def _permitido(self, lance) -> bool:
        """O rei de quem jogou não pode ficar atacado."""
        saida, chegada, _ = lance
        casas, vez = self.casas, self.vez
        peca, tomada = casas[saida], casas[chegada]
        casas[saida], casas[chegada] = ".", peca
        passou = chegada + 8 * vez if chegada == self.passagem and peca in "Pp" else -1
        if passou >= 0:
            casas[passou] = "."
        livre = not self.atacada(self.rei(vez), -vez)
        casas[saida], casas[chegada] = peca, tomada
        if passou >= 0:
            casas[passou] = "p" if vez == 1 else "P"
        return livre

    def _possiveis(self) -> list:
        """Os movimentos das peças, sem olhar se o próprio rei fica em xeque."""
        casas, vez, minhas, lances = self.casas, self.vez, MINHAS[self.vez], []
        for casa, peca in enumerate(casas):
            if peca not in minhas:
                continue
            if peca in "Pp":
                self._peao(casa, lances)
                continue
            for raio in ALVOS[TIPO[peca]][casa]:
                for alvo in raio:
                    if casas[alvo] == ".":
                        lances.append((casa, alvo, ""))
                        continue
                    if casas[alvo] not in minhas:
                        lances.append((casa, alvo, ""))
                    break
        if self.roques and not self.xeque():
            rei = self.rei(vez)
            for lado, vazias, passa in (("R", (1, 2), 1), ("D", (-1, -2, -3), -1)):
                if (lado if vez == 1 else lado.lower()) in self.roques \
                        and all(casas[rei + n] == "." for n in vazias) and not self.atacada(rei + passa, -vez):
                    lances.append((rei, rei + 2 * passa, ""))
        return lances

    def _peao(self, casa: int, lances: list) -> None:
        casas, vez = self.casas, self.vez
        frente, chegadas = casa - 8 * vez, []
        if casas[frente] == ".":
            chegadas.append(frente)
            if casa // 8 == (6 if vez == 1 else 1) and casas[frente - 8 * vez] == ".":
                chegadas.append(frente - 8 * vez)
        for lado in (-1, 1):
            if 0 <= casa % 8 + lado < 8:
                alvo = frente + lado
                if casas[alvo] in MINHAS[-vez] or alvo == self.passagem:
                    chegadas.append(alvo)
        for chegada in chegadas:
            for promocao in "DTBC" if chegada < 8 or chegada > 55 else ("",):
                lances.append((casa, chegada, promocao))
