"""Aula 21: o treino da rede que avalia damas, com o PyTorch.

    python3 -m laboratorio.treino

Precisa do PyTorch, que roda no seu computador e não no site do livro. Sem placa de vídeo, a versão
só para CPU basta e é muito menor (no Windows, troque `python3` por `py`):

    Linux e Windows:  python3 -m pip install torch --index-url https://download.pytorch.org/whl/cpu
    Mac:              python3 -m pip install torch

Mesmo com a semente, os números podem mudar um pouco de uma máquina ou de uma versão para outra.
"""

from concurrent.futures import ProcessPoolExecutor

import torch
from torch import nn

from laboratorio.avaliar import TABULEIRO, atributos
from laboratorio.tabuleiro import ENTRADAS, PESOS, RedeDeDamas, de_volta, fotos_da_liga

TREINO, VALIDA, TESTE = range(2026, 2036), 2036, 2037          # cada semente é uma liga inteira


def tensores(linhas) -> tuple:
    """As fotos como duas tabelas do PyTorch: 128 colunas de zeros e uns, e uma coluna com os pontos."""
    x = torch.zeros(len(linhas), ENTRADAS)
    for linha, (ligadas, _) in enumerate(linhas):
        x[linha, ligadas] = 1
    return x, torch.tensor([[float(pontos)] for _, pontos in linhas])


def da_turma(linhas) -> tuple:
    """As mesmas fotos com as quatro colunas da aula 16, para comparar."""
    contas = [atributos(de_volta(ligadas)) for ligadas, _ in linhas]
    return torch.tensor([[float(c[a]) for a in TABULEIRO] for c in contas]), tensores(linhas)[1]


def nova(escondidos: int, semente: int = 2026, entradas: int = ENTRADAS) -> nn.Sequential:
    """A rede da aula 20, com ReLU no meio. Com zero escondidos, um neurônio só.
    A curva em S do fim fica por conta do custo."""
    torch.manual_seed(semente)
    if escondidos == 0:
        return nn.Sequential(nn.Linear(entradas, 1))
    return nn.Sequential(nn.Linear(entradas, escondidos), nn.ReLU(), nn.Linear(escondidos, 1))


def erro(rede, x, y) -> float:
    with torch.no_grad():                                      # só a ida: não é treino
        return ((torch.sigmoid(rede(x)) - y) ** 2).mean().sqrt().item()


def treina(rede, treino, valida, epocas: int = 8, lote: int = 256, taxa: float = 0.1, semente: int = 2026) -> list:
    """Um passo para cada lote de fotos. Devolve, por época, o erro típico no treino e na validação."""
    if epocas < 1 or lote < 1:
        raise ValueError("o treino pede ao menos uma época e uma foto por lote")
    (x, y), custo, historia = treino, nn.BCEWithLogitsLoss(), []
    passo = torch.optim.SGD(rede.parameters(), lr=taxa)
    sorteio = torch.Generator().manual_seed(semente)
    for _ in range(epocas):
        for quais in torch.randperm(len(x), generator=sorteio).split(lote):
            passo.zero_grad()                                  # apaga as subidas do lote anterior
            custo(rede(x[quais]), y[quais]).backward()         # a ida, o custo e a volta
            passo.step()                                       # peso menos taxa vezes subida
        historia.append((erro(rede, x, y), erro(rede, *valida)))
    return historia


def pura(rede) -> RedeDeDamas:
    """Os mesmos pesos, na rede sem biblioteca do `tabuleiro`."""
    meio, _, fim = rede
    return RedeDeDamas(meio.weight.T.tolist(), meio.bias.tolist(), fim.weight[0].tolist(), fim.bias.item())


def main() -> None:
    print("jogando doze ligas; leva de meio a dois minutos")
    with ProcessPoolExecutor() as processos:
        *treino, valida, teste = processos.map(fotos_da_liga, [*TREINO, VALIDA, TESTE])
    treino = sum(treino, [])
    print(f"{len(treino)} fotos no treino, {len(valida)} na validação, {len(teste)} no teste\n")
    for nome, le, escondidos in (("quatro colunas, um neurônio", da_turma, 0), ("128 casas, um neurônio", tensores, 0),
                                 ("128 casas, 16 no meio", tensores, 16)):
        x, y = le(treino)
        rede = nova(escondidos, entradas=x.shape[1])
        no_treino, na_valida = treina(rede, (x, y), le(valida))[-1]
        print(f"  {nome:<28} treino {no_treino:.3f}  validação {na_valida:.3f}  teste {erro(rede, *le(teste)):.3f}")
    pura(rede).grava()
    print(f"\npesos da última gravados em {PESOS.name}")


if __name__ == "__main__":
    main()
