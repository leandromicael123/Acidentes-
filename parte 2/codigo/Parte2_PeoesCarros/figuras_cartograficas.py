"""Composição das 12 ortofotos originais: sem alterar enquadramento ou orientação."""
from pathlib import Path
import matplotlib.pyplot as plt
from PIL import Image

def figura_ortos(caminho):
    with Image.open(caminho) as imagem:
        assert imagem.size == (1134, 1440), "Rever os limites da grelha de origem"
        origem = imagem.convert("RGB")
    # Limites verificados no contacto original; não se recorta o interior das fotos.
    xs = (140, 481, 823)
    ys = (72, 426, 781, 1135)
    locais = ("Avenida Dom João II", "Rua Morais Soares", "Estrada de Benfica",
              "Avenida das Forças Armadas")
    anos = (2015, 2018, 2023)
    fig = plt.figure(figsize=(6.1, 8.85), facecolor="white")
    largura = .31
    altura = largura * 6.1 / 8.85
    for j, ano in enumerate(anos):
        fig.text(.025 + j * .32 + largura / 2, .982, str(ano),
                 ha="center", va="top", fontsize=10, weight="bold")
    for i, local in enumerate(locais):
        topo = .94 - i * .235
        fig.text(.025, topo + .004, local, fontsize=9, weight="medium", va="bottom")
        for j in range(3):
            ax = fig.add_axes([.025 + j * .32, topo - altura, largura, altura])
            # Cada recorte preserva a foto e o círculo já assinalado.
            foto = origem.crop((xs[j], ys[i], xs[j] + 290, ys[i] + 290))
            assert foto.size == (290, 290)
            ax.imshow(foto, interpolation="nearest")
            ax.set_axis_off()
    # Os títulos não podem cobrir nenhuma ortofoto.
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for texto in fig.texts:
        for eixo in fig.axes:
            assert not texto.get_window_extent(renderer).overlaps(eixo.get_window_extent(renderer)), texto.get_text()
    return fig

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--origem", type=Path, required=True)
    parser.add_argument("--saida", type=Path, required=True)
    args = parser.parse_args()
    args.saida.mkdir(parents=True, exist_ok=True)
    fig = figura_ortos(args.origem)
    fig.savefig(args.saida / "fig-ortos-dgt.png", dpi=300)
    plt.close(fig)
