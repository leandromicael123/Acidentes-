"""Cria um PDF navegável com as figuras e legendas do documento renderizado."""

import argparse
import re
from pathlib import Path

from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from estilo_graficos import AZUL_ISCTE, GRELHA, TEXTO

IMAGEM = re.compile(r"!\[(Figura (?:B)?\d+\. [^\]\n]+)\]\((figuras/[^)]+\.png)\)")


def cria_atlas(documento, saida):
    pasta_fontes = Path(__file__).with_name("fontes")
    for peso in ("Medium", "Bold"):
        pdfmetrics.registerFont(
            TTFont(f"Montserrat-{peso}", pasta_fontes / f"Montserrat-{peso}.ttf")
        )
    figuras = IMAGEM.findall(documento.read_text(encoding="utf-8"))
    if not figuras:
        raise ValueError(
            f"O ficheiro {documento.name} não contém figuras renderizadas."
        )

    saida.parent.mkdir(parents=True, exist_ok=True)
    pdf = Canvas(str(saida), pagesize=A4, pageCompression=1)
    pdf.setTitle("Figuras do estudo de sinistralidade rodoviária")
    pdf.setAuthor("Grupo 20")
    margem = 39
    for indice, (legenda, caminho) in enumerate(figuras, 1):
        grafico = ImageReader(str(documento.parent / caminho))
        w, h = grafico.getSize()
        largura, altura = landscape(A4) if w / h >= 1.55 else A4
        pdf.setPageSize((largura, altura))
        nome = Path(caminho).stem
        titulo, descricao = legenda.split(". ", 1)
        pdf.bookmarkPage(nome)
        pdf.addOutlineEntry(titulo, nome)
        pdf.setFillColor(AZUL_ISCTE)
        pdf.setFont("Montserrat-Bold", 17)
        pdf.drawString(margem, altura - 52, titulo)
        pdf.setFillColor(TEXTO)
        pdf.setFont("Montserrat-Medium", 10)
        for i, linha in enumerate(
            simpleSplit(descricao, "Montserrat-Medium", 10, largura - 2 * margem)
        ):
            pdf.drawString(margem, altura - 77 - i * 14, linha)
        escala = min((largura - 2 * margem) / w, (altura - 230) / h)
        pdf.drawImage(
            grafico,
            (largura - w * escala) / 2,
            altura - 147 - h * escala,
            w * escala,
            h * escala,
        )
        pdf.setStrokeColor(GRELHA)
        pdf.line(margem, 62, largura - margem, 62)
        pdf.setFont("Montserrat-Medium", 8)
        pdf.drawString(margem, 47, "Sinistralidade rodoviária em Portugal | Grupo 20")
        pdf.drawRightString(largura - margem, 47, f"{indice} / {len(figuras)}")
        pdf.showPage()
    pdf.save()
    return len(figuras)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("documento", type=Path, help="Markdown gerado por relatorio.py")
    parser.add_argument("saida", type=Path)
    args = parser.parse_args()
    print(f"{cria_atlas(args.documento, args.saida)} figuras exportadas")


if __name__ == "__main__":
    main()
