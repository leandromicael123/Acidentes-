"""Hipóteses causais para a gravidade das lesões e seleção dos acidentes.

Os testes são propriedades do grafo, não testes de independência nos dados.
Execução independente dos ficheiros ANSR: python dag_causal.py --saida PASTA
"""
import argparse
from pathlib import Path

import networkx as nx
import pandas as pd

# L inclui todos os níveis de lesão, incluindo ileso e ferido ligeiro.
# O inclui lesões de outras pessoas envolvidas no acidente.
NOS = {
    "C": ("Perfil do condutor", "parcialmente observado"),
    "A": ("Idade do veículo", "observado"),
    "I": ("Intensidade do embate", "não observado diretamente"),
    "P": ("Proteção do veículo", "não observado diretamente"),
    "L": ("Gravidade da lesão", "observado"),
    "O": ("Lesões de outros envolvidos", "parcialmente observado"),
    "S": ("Inclusão na ANSR", "condicionado"),
}
ARESTAS = (
    ("C", "A"), ("C", "I"), ("C", "L"),
    ("A", "P"), ("P", "L"), ("I", "L"),
    ("I", "O"), ("L", "S"), ("O", "S"),
)
NOS_PARES = {
    "A1": ("Idade do carro 1", "observado"),
    "A2": ("Idade do carro 2", "observado"),
    "I": ("Intensidade do embate", "não observado diretamente"),
    "Y1": ("Lesão grave: condutor 1", "observado"),
    "Y2": ("Lesão grave: condutor 2", "observado"),
    "D": ("Par discordante", "condicionado"),
}
ARESTAS_PARES = (
    ("A1", "Y1"), ("A1", "Y2"), ("A2", "Y1"), ("A2", "Y2"),
    ("I", "Y1"), ("I", "Y2"), ("Y1", "D"), ("Y2", "D"),
)


def grafo(pares=False):
    nos, arestas = (NOS_PARES, ARESTAS_PARES) if pares else (NOS, ARESTAS)
    g = nx.DiGraph()
    g.add_nodes_from(nos)
    g.add_edges_from(arestas)
    if not nx.is_directed_acyclic_graph(g):
        raise ValueError("O grafo causal contém ciclos.")
    return g


def dag_selecao():
    return pd.DataFrame([
        {"origem": a, "destino": b, "origem_rotulo": NOS[a][0],
         "destino_rotulo": NOS[b][0], "condicionado": b == "S",
         "regra": "S = 1" if b == "S" else "",
         "interpretacao": "Relação causal hipotética"}
        for a, b in ARESTAS
    ])


def testes_dag():
    g = grafo()
    pares = grafo(True)
    backdoor = g.copy()
    backdoor.remove_edges_from(list(backdoor.out_edges("A")))
    cenarios = [
        ("A_I_dado_C", g, "A", "I", {"C"}, True),
        ("A_I_dado_C_S", g, "A", "I", {"C", "S"}, False),
        ("A_L_dado_C_P", g, "A", "L", {"C", "P"}, True),
        ("backdoor_C_sem_selecao", backdoor, "A", "L", {"C"}, True),
        ("backdoor_C_com_selecao", backdoor, "A", "L", {"C", "S"}, False),
        ("Y1_Y2_dado_A1_A2_I", pares, "Y1", "Y2", {"A1", "A2", "I"}, True),
        ("Y1_Y2_dado_A1_A2_I_D", pares, "Y1", "Y2", {"A1", "A2", "I", "D"}, False),
    ]
    linhas = []
    for nome, modelo, a, b, z, esperado in cenarios:
        separado = nx.is_d_separator(modelo, {a}, {b}, z)
        if separado != esperado:
            raise AssertionError(f"{nome}: {separado} != {esperado}")
        linhas.append({"teste": nome, "x": a, "y": b,
                       "condicionamento": ";".join(sorted(z)),
                       "d_separados": separado, "esperado": esperado})
    return pd.DataFrame(linhas)


def figura_dag(pares=False):
    """Figura monocromática; caixas tracejadas: observação incompleta."""
    import matplotlib.pyplot as plt

    g = grafo(pares)
    nos = NOS_PARES if pares else NOS
    if pares:
        pos = {"A1": (.13, .80), "I": (.50, .80), "A2": (.87, .80),
               "Y1": (.25, .48), "Y2": (.75, .48), "D": (.50, .15)}
        labels = {"A1": "Idade carro 1", "A2": "Idade carro 2",
                  "I": "Intensidade\n do embate", "Y1": "Lesão grave 1",
                  "Y2": "Lesão grave 2", "D": "D = 1\nPar discordante"}
    else:
        pos = {"C": (.50, .86), "A": (.15, .60), "I": (.85, .60),
               "P": (.15, .32), "L": (.50, .32), "O": (.85, .32),
               "S": (.68, .07)}
        labels = {"C": "Perfil do condutor", "A": "Idade do veículo",
                  "I": "Intensidade\n do embate", "P": "Proteção\n do veículo",
                  "L": "Gravidade\n da lesão", "O": "Lesões de outros\n envolvidos",
                  "S": "S = 1\nInclusão na ANSR"}
    fig, ax = plt.subplots(figsize=(6.3, 2.8))
    fig.subplots_adjust(left=.025, right=.975, bottom=.08, top=.97)
    ax.set(xlim=(0, 1), ylim=(-.09, 1))
    ax.axis("off")
    textos = {}
    for n, (x, y) in pos.items():
        estado = nos[n][1]
        textos[n] = ax.text(
            x, y, labels[n], ha="center", va="center",
            fontsize=9, fontfamily="DejaVu Serif", color="black", zorder=3,
            bbox=dict(boxstyle="square,pad=.30", facecolor="white",
                      edgecolor="black",
                      linewidth=1.5 if estado == "condicionado" else .85,
                      linestyle="--" if estado in
                      ("parcialmente observado", "não observado diretamente") else "-"))
    fig.canvas.draw()
    for a, b in g.edges:
        ax.annotate("", xy=pos[b], xytext=pos[a], zorder=2,
                    arrowprops=dict(arrowstyle="-|>", color="black", lw=.85,
                                    mutation_scale=10, shrinkA=3, shrinkB=3,
                                    patchA=textos[a].get_bbox_patch(),
                                    patchB=textos[b].get_bbox_patch()))
    return fig


def exporta_dag(saida):
    import matplotlib.pyplot as plt

    saida = Path(saida)
    saida.mkdir(parents=True, exist_ok=True)
    testes = testes_dag()
    dag_selecao().to_csv(saida / "dag_selecao.csv", index=False)
    testes.to_csv(saida / "dag_testes.csv", index=False)
    pd.DataFrame(ARESTAS_PARES, columns=["origem", "destino"]).to_csv(
        saida / "dag_pares.csv", index=False)
    pd.DataFrame([
        {"grafo": nome, "nos": g.number_of_nodes(),
         "arestas": g.number_of_edges(), "aciclico": nx.is_directed_acyclic_graph(g)}
        for nome, g in (("selecao", grafo()), ("pares", grafo(True)))
    ]).to_csv(saida / "dag_estrutura.csv", index=False)
    for nome, pares in (("dag_selecao", False), ("dag_pares", True)):
        fig = figura_dag(pares)
        fig.savefig(saida / f"{nome}.png", dpi=300, facecolor="white")
        fig.savefig(saida / f"{nome}.svg", facecolor="white")
        plt.close(fig)
    print(testes.to_string(index=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--saida", type=Path,
                        default=Path(__file__).resolve().parents[2] / "outputs/validacao")
    exporta_dag(parser.parse_args().saida)
