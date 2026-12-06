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
    """Desenha arestas dirigidas com portas distintas e pontas visíveis."""
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyArrowPatch, Rectangle

    g = grafo(pares)
    nos = NOS_PARES if pares else NOS
    # Coordenadas e dimensões dos nós em unidades dos eixos.
    if pares:
        caixas = {
            "A1": (1.65, 3.65, 2.65, .60, "Idade do carro 1"),
            "I": (5.00, 3.65, 2.65, .78, "Intensidade\ndo embate"),
            "A2": (8.35, 3.65, 2.65, .60, "Idade do carro 2"),
            "Y1": (2.65, 1.95, 2.85, .60, "Lesão grave: condutor 1"),
            "Y2": (7.35, 1.95, 2.85, .60, "Lesão grave: condutor 2"),
            "D": (5.00, .48, 2.90, .76, "Par discordante (D = 1)"),
        }
        # As três setas de cada desfecho terminam em portas diferentes.
        portas = {
            ("A1", "Y1"): ("b", -.50, "t", -.63),
            ("A1", "Y2"): ("b", .50, "t", -.63),
            ("I", "Y1"): ("b", -.44, "t", 0),
            ("I", "Y2"): ("b", .44, "t", 0),
            ("A2", "Y1"): ("b", -.50, "t", .63),
            ("A2", "Y2"): ("b", .50, "t", .63),
            ("Y1", "D"): ("b", 0, "t", -.48),
            ("Y2", "D"): ("b", 0, "t", .48),
        }
        altura = 4.30
    else:
        caixas = {
            "C": (5.00, 4.65, 2.95, .60, "Perfil do condutor"),
            "A": (1.65, 3.35, 2.85, .60, "Idade do veículo"),
            "I": (8.35, 3.35, 2.85, .78, "Intensidade\ndo embate"),
            "P": (1.65, 1.85, 2.85, .78, "Proteção\ndo veículo"),
            "L": (5.00, 1.85, 2.85, .78, "Gravidade\nda lesão"),
            "O": (8.35, 1.85, 2.85, .78, "Lesões de outros\nenvolvidos"),
            "S": (6.68, .48, 2.95, .76, "Inclusão na ANSR (S = 1)"),
        }
        portas = {
            ("C", "A"): ("b", -.65, "t", 0),
            ("C", "I"): ("b", .65, "t", 0),
            ("C", "L"): ("b", 0, "t", 0),
            ("A", "P"): ("b", 0, "t", 0),
            ("P", "L"): ("r", 0, "l", 0),
            ("I", "L"): ("b", -.60, "t", .65),
            ("I", "O"): ("b", .40, "t", 0),
            ("L", "S"): ("b", .20, "t", -.50),
            ("O", "S"): ("b", -.20, "t", .50),
        }
        altura = 5.12

    def ponto(no, lado, deslocamento):
        x, y, w, h, _ = caixas[no]
        if lado in ("t", "b"):
            return x + deslocamento * w / 2, y + (h / 2 if lado == "t" else -h / 2)
        return x + (w / 2 if lado == "r" else -w / 2), y + deslocamento * h / 2

    fig, ax = plt.subplots(figsize=(6.8, 6.8 * altura / 10))
    fig.subplots_adjust(left=.01, right=.99, bottom=.02, top=.98)
    fig.patch.set_facecolor("white")
    ax.set(xlim=(0, 10), ylim=(0, altura), aspect="equal")
    ax.axis("off")

    for n, (x, y, w, h, rotulo) in caixas.items():
        estado = nos[n][1]
        incompleto = estado in ("parcialmente observado", "não observado diretamente")
        ax.add_patch(Rectangle(
            (x-w/2, y-h/2), w, h, facecolor="white", edgecolor="black",
            linewidth=1.35 if estado == "condicionado" else .85,
            linestyle=(0, (4, 2.5)) if incompleto else "-", zorder=2,
        ))
        ax.text(x, y, rotulo, ha="center", va="center", linespacing=1.05,
                fontsize=8.5, fontfamily="DejaVu Serif", color="black", zorder=5)

    # Pontas explícitas, exteriores às caixas: não dependem da máscara
    # de uma anotação de texto nem podem ficar tapadas pelo fundo do nó.
    assert set(portas) == set(g.edges)
    for a, b in g.edges:
        la, da, lb, db = portas[a, b]
        seta = FancyArrowPatch(
            ponto(a, la, da), ponto(b, lb, db),
            arrowstyle="-|>,head_length=.72,head_width=.36",
            mutation_scale=10, linewidth=.95, color="black",
            shrinkA=1.2, shrinkB=3.0, zorder=4, clip_on=False,
        )
        ax.add_patch(seta)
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
