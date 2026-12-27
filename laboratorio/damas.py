"""As damas brasileiras, com as regras do livro 1. Vem pronto.

As casas vão de 1 a 32, como no tabuleiro do clube: pretas em cima (1 a 12), brancas embaixo (21 a 32).
Peças: 1 peão branco, 2 dama branca, -1 peão preto, -2 dama preta, 0 vazia.

    jogo = Damas()
    jogo.lances()        # os lances permitidos
    jogo.joga(lance)     # faz um deles e passa a vez
    jogo.resultado()     # "brancas", "pretas", "empate" ou None, se ainda não acabou
"""

DIRECOES = ((-1, -1), (-1, 1), (1, -1), (1, 1))      # as duas primeiras sobem, as outras descem
SEM_CAPTURA = 30                                    # 15 lances de cada lado, só com damas


def _coluna(casa: int) -> int:
    linha = (casa - 1) // 4
    return 2 * ((casa - 1) % 4) + (1 if linha % 2 == 0 else 0)


def _raios() -> list:
    """Para cada casa e direção, as casas até a borda."""
    numero = {((c - 1) // 4, _coluna(c)): c for c in range(1, 33)}
    raios = [[] for _ in range(33)]
    for (linha, coluna), casa in numero.items():
        for dl, dc in DIRECOES:
            raio, l, c = [], linha + dl, coluna + dc
            while (l, c) in numero:
                raio.append(numero[l, c])
                l, c = l + dl, c + dc
            raios[casa].append(tuple(raio))
    return raios


RAIOS = _raios()


class Damas:
    def __init__(self):
        self.casas = [0] + [-1] * 12 + [0] * 8 + [1] * 12
        self.vez = 1                    # 1 brancas, -1 pretas
        self.so_damas = 0               # lances seguidos de dama, sem captura
        self._lances = None

    def lances(self) -> list:
        """Cada lance é (caminho, tomadas): ((22, 15, 8), (18, 11)). Capturar é obrigatório, e vale a maior."""
        if self._lances is None:
            self._lances = self._capturas() or self._simples()
        return self._lances

    def joga(self, lance) -> None:
        if lance not in self.lances():
            raise ValueError(f"lance não permitido: {lance}")
        caminho, tomadas = lance
        saida, chegada = caminho[0], caminho[-1]
        peca = self.casas[saida]
        self.casas[saida] = 0
        for casa in tomadas:
            self.casas[casa] = 0
        ultima = chegada <= 4 if self.vez == 1 else chegada >= 29
        self.so_damas = self.so_damas + 1 if abs(peca) == 2 and not tomadas else 0
        self.casas[chegada] = 2 * self.vez if ultima else peca
        self.vez = -self.vez
        self._lances = None

    def resultado(self):
        if not self.lances():
            return "pretas" if self.vez == 1 else "brancas"
        return "empate" if self.so_damas >= SEM_CAPTURA else None

    def _simples(self) -> list:
        lances = []
        for casa in range(1, 33):
            peca = self.casas[casa] * self.vez
            if peca <= 0:
                continue
            for d in range(4) if peca == 2 else ((0, 1) if self.vez == 1 else (2, 3)):
                for alvo in RAIOS[casa][d]:
                    if self.casas[alvo]:
                        break
                    lances.append(((casa, alvo), ()))
                    if peca == 1:
                        break
        return lances

    def _capturas(self) -> list:
        achadas = {}
        for casa in range(1, 33):
            peca = self.casas[casa] * self.vez
            if peca > 0:
                self.casas[casa] = 0                # a peça sai da casa de onde partiu
                self._pula(casa, peca == 2, (casa,), (), achadas)
                self.casas[casa] = peca * self.vez
        if not achadas:
            return []
        maior = max(len(tomadas) for _, tomadas in achadas.values())
        return [lance for lance in achadas.values() if len(lance[1]) == maior]

    def _pula(self, casa, dama, caminho, tomadas, achadas) -> None:
        continuou = False
        for raio in RAIOS[casa]:
            alcance = raio if dama else raio[:2]
            vitima = 0
            for alvo in alcance:
                if vitima:
                    if self.casas[alvo]:
                        break
                    continuou = True
                    self._pula(alvo, dama, caminho + (alvo,), tomadas + (vitima,), achadas)
                elif self.casas[alvo]:
                    if self.casas[alvo] * self.vez > 0 or alvo in tomadas:
                        break
                    vitima = alvo
                elif not dama:
                    break
        if tomadas and not continuou:
            # dois caminhos que saem, chegam e tomam o mesmo são o mesmo lance
            achadas.setdefault((caminho[0], casa, frozenset(tomadas)), (caminho, tomadas))
