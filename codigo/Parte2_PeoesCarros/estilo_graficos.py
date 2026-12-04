"""Paleta e tipografia partilhadas pelas figuras da análise."""

from pathlib import Path

from matplotlib import rcParams
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.font_manager import fontManager

AZUL_ISCTE = "#0D28C2"
TURQUESA = "#00615D"
TEXTO = "#171A23"
CINZA = "#595959"
GRELHA = "#E0E4EE"
FUNDO = "#FFFFFF"
AZUL_CLARO = "#E8EDFC"
TURQUESA_CLARO = "#E1F2EF"
RISCO = "#8B243B"

DENSIDADE = LinearSegmentedColormap.from_list(
    "densidade_vias", ["#EEF2FC", "#8497E9", AZUL_ISCTE, "#111A52"]
)


def aplica_estilo():
    """Carrega Montserrat junto do código e define o aspeto base das figuras."""
    for caminho in sorted(Path(__file__).with_name("fontes").glob("Montserrat-*.ttf")):
        fontManager.addfont(caminho)
    rcParams.update(
        {
            "font.family": ["Montserrat", "DejaVu Sans"],
            "font.weight": "medium",
            "font.size": 9.5,
            "axes.titlesize": 10.5,
            "axes.titleweight": "semibold",
            "axes.labelsize": 9,
            "axes.labelcolor": TEXTO,
            "axes.edgecolor": CINZA,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.linewidth": 0.75,
            "axes.facecolor": FUNDO,
            "figure.facecolor": FUNDO,
            "savefig.facecolor": FUNDO,
            "text.color": TEXTO,
            "xtick.color": TEXTO,
            "ytick.color": TEXTO,
            "xtick.labelsize": 8.5,
            "ytick.labelsize": 8.5,
            "legend.frameon": False,
            "legend.fontsize": 8,
            "grid.color": GRELHA,
            "grid.linewidth": 0.55,
            "axes.axisbelow": True,
        }
    )
