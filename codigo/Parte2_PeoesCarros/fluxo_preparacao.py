"""Fluxo de preparação: duas análises, com fontes contextuais separadas."""
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch

def figura_fluxo():
    fig, ax = plt.subplots(figsize=(6.1, 6.0))
    fig.subplots_adjust(0, 0, 1, 1)
    ax.set(xlim=(0, 10), ylim=(0, 10))
    ax.axis("off")
    cor = ["#E2EFEC", "#F2EDE3"]
    ax.text(2.5, 9.75, "Pergunta 1 | Passadeiras", ha="center", weight="bold", fontsize=10)
    ax.text(7.5, 9.75, "Pergunta 2 | Idade dos automóveis", ha="center", weight="bold", fontsize=10)
    pares_texto_caixa = []
    def caixa(x, y, w, h, texto, fundo):
        ret = Rectangle((x-w/2, y-h/2), w, h, facecolor=fundo, edgecolor="#50605E", linewidth=.8)
        ax.add_patch(ret)
        t = ax.text(x, y, texto, ha="center", va="center", fontsize=8.1, linespacing=1.2)
        pares_texto_caixa.append((t, ret))
    def seta(x, y, xx, yy, tracejada=False):
        ax.add_patch(FancyArrowPatch((x,y),(xx,yy), arrowstyle="-|>", mutation_scale=10,
                     linewidth=.85, color="#505D67", linestyle="--" if tracejada else "-",
                     shrinkA=.5, shrinkB=.5))
    # As fontes cartográficas não entram na regressão emparelhada.
    caixa(1.35, 8.95, 2.35, .9, "ANSR\nAcidentes e peões", "white")
    caixa(3.75, 8.95, 2.05, .9, "OSM e CAOP\nTravessias e limites", "white")
    caixa(6.65, 8.95, 3.15, .9, "ANSR\nAcidentes, condutores e peões", "white")
    caixa(9.1, 9.1, 1.45, .7, "Eurostat\nParque", "white")
    caixa(1.35, 7.55, 2.35, 1.1, "Consolidar registos\nCorrigir coordenadas\nProjetar PT-TM06", cor[0])
    caixa(3.75, 7.55, 2.05, 1.1, "Filtrar e agrupar\npontos até 5 m\nAtribuir concelho", cor[0])
    caixa(6.65, 7.55, 3.15, 1.1, "Consolidar registos\nLigar pelo ID do acidente\nValidar matrículas e lesões", cor[1])
    caixa(9.1, 8.18, 1.45, .72, "Comparar frota\ncom a ANSR", "white")
    caixa(9.1, 7.28, 1.45, .72, "Contextualizar\nidade da frota", "white")
    for x in (1.35,3.75,6.65): seta(x,8.5,x,8.1)
    seta(9.1,8.75,9.1,8.54,True)
    seta(9.1,7.82,9.1,7.64,True)
    caixa(2.5, 5.95, 4.5, 1.05, "Selecionar concelhos: ≥ 50 peões em\npassagens sinalizadas; ≥ 70% dos registos\naté 20 m de passadeiras\nAssociar à mais próxima (até 20 m)", cor[0])
    for x in (1.35,3.75): seta(x,7,x,6.475)
    caixa(1.35, 4.35, 2.35, 1.1, "Contagens e atributos\nComércio, vias,\nparagens e escolas", cor[0])
    caixa(3.75, 4.35, 2.05, 1.1, "Agrupar passadeiras\npróximas\nValidar localização\ne recorrência", cor[0])
    for x in (1.35,3.75): seta(x,5.425,x,4.9)
    caixa(1.35, 2.75, 2.35, 1.1, "Modelos de contagem\nBayes empírico e HGB\nAvaliação temporal", cor[0])
    caixa(3.75, 2.75, 2.05, 1.1, "Listas de inspeção\nPor método ou por\nrecorrência e gravidade", cor[0])
    for x in (1.35,3.75): seta(x,3.8,x,3.3)
    seta(2.525,2.75,2.725,2.75)
    caixa(3.75, 1.15, 2.05, .9, "INE e JRC/Eurostat\nPopulação residente", "white")
    caixa(1.35, 1.15, 2.35, .9, "Taxas por residentes\nIndicadores territoriais", cor[0])
    seta(2.725,1.15,2.525,1.15,True)
    # As taxas são descritivas, não critérios de prioridade.
    ax.plot([.09,.09],[4.35,1.15],color="#505D67",lw=.85)
    ax.plot([.175,.09],[4.35,4.35],color="#505D67",lw=.85)
    seta(.09,1.15,.175,1.15)
    caixa(6.2, 5.95, 2.0, 1.05, "Pares de condutores\nna mesma colisão", cor[1])
    caixa(8.65, 5.95, 2.15, 1.05, "Peões atropelados\npor um só ligeiro", cor[1])
    # Ramificação ortogonal a partir da preparação comum.
    ax.plot([6.65,6.65],[7,6.72],color="#505D67",lw=.85)
    ax.plot([6.2,8.65],[6.72,6.72],color="#505D67",lw=.85)
    for x in (6.2,8.65): seta(x,6.72,x,6.475)
    caixa(6.2, 4.35, 2.0, 1.1, "Idade e lesões\nAjustar atributos\ndos condutores", cor[1])
    caixa(8.65, 4.35, 2.15, 1.1, "Idade do veículo\nAtributos do peão\ne do acidente", cor[1])
    caixa(6.2, 2.75, 2.0, 1.1, "Logística condicional\nCorreção de Firth\nRazões de chances", cor[1])
    caixa(8.65, 2.75, 2.15, 1.1, "Regressão logística\nGravidade dos peões", cor[1])
    for x in (6.2,8.65):
        seta(x,5.425,x,4.9)
        seta(x,3.8,x,3.3)
    caixa(7.45, 1.15, 4.5, .9, "Análises de sensibilidade e validação", cor[1])
    for x in (6.2,8.65): seta(x,2.2,x,1.6)
    # A verificação é feita sobre as dimensões reais do texto renderizado.
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    margem = 2 * fig.dpi / 72
    for t, ret in pares_texto_caixa:
        caixa_px = ret.get_window_extent(renderer)
        for _ in range(12):
            texto_px = t.get_window_extent(renderer)
            if (texto_px.x0 >= caixa_px.x0 + margem and texto_px.x1 <= caixa_px.x1 - margem
                and texto_px.y0 >= caixa_px.y0 + margem and texto_px.y1 <= caixa_px.y1 - margem):
                break
            t.set_fontsize(t.get_fontsize() - .15)
        else:
            raise AssertionError(f"Texto fora da caixa: {t.get_text()}")
        assert t.get_fontsize() >= 7, t.get_text()
    return fig

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--saida", type=Path, required=True)
    destino = parser.parse_args().saida
    destino.mkdir(parents=True, exist_ok=True)
    fig = figura_fluxo()
    fig.savefig(destino / "fig-etapas.png", dpi=300)
    fig.savefig(destino / "fig-etapas.svg")
    plt.close(fig)
