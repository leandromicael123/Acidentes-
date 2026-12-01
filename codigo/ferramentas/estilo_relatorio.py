"""Aplica a composição do relatório do Grupo 20 ao Word paginado."""

import sys

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from docx.text.paragraph import Paragraph


TINTA = "25221F"
TERRACOTA = "97401D"
LINHA = "BB764D"
CABECALHO = "F4DFC9"
FUNDO = "FBF5EF"


def tipografia(estilo, nome, tamanho, cor=TINTA, negrito=False, italico=False):
    estilo.font.name = nome
    estilo.font.size = Pt(tamanho)
    estilo.font.color.rgb = RGBColor.from_string(cor)
    estilo.font.bold = negrito
    estilo.font.italic = italico
    fontes = estilo.element.get_or_add_rPr().find(qn("w:rFonts"))
    for nome_atributo in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
        fontes.attrib.pop(qn("w:" + nome_atributo), None)
    for atributo in ("eastAsia", "cs"):
        fontes.set(qn("w:" + atributo), nome)


def fundo(celula, cor):
    props = celula._tc.get_or_add_tcPr()
    anterior = props.find(qn("w:shd"))
    if anterior is not None:
        props.remove(anterior)
    tom = OxmlElement("w:shd")
    tom.set(qn("w:val"), "clear")
    tom.set(qn("w:fill"), cor)
    props.insert_element_before(tom, "w:noWrap", "w:tcMar", "w:textDirection", "w:tcFitText", "w:vAlign")


def filete(paragrafo):
    props = paragrafo._p.get_or_add_pPr()
    bordas = OxmlElement("w:pBdr")
    base = OxmlElement("w:bottom")
    for nome, valor in {"val": "single", "sz": "22", "space": "12", "color": LINHA}.items():
        base.set(qn("w:" + nome), valor)
    bordas.append(base)
    props.insert_element_before(bordas, "w:shd", "w:tabs", "w:spacing", "w:ind", "w:jc")


def estilo_do_texto(doc):
    estilos = {estilo.style_id: estilo for estilo in doc.styles}
    for chave, nome in (("Normal", "Normal"), ("BodyText", "Body Text"), ("FirstParagraph", "First Paragraph")):
        estilo = estilos.get(chave)
        if estilo is None:
            estilo = doc.styles.add_style(nome, WD_STYLE_TYPE.PARAGRAPH)
            estilo.base_style = estilos["Normal"]
        tipografia(estilo, "Times New Roman", 12)
        p = estilo.paragraph_format
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.first_line_indent = Cm(0.55)
        p.space_before = Pt(0)
        p.space_after = Pt(5)
        p.line_spacing = 1.12
        p.widow_control = True

    for chave, tam, antes, depois in (("Heading1", 16, 18, 8), ("Heading2", 13, 12, 5), ("Heading3", 12, 8, 3)):
        estilo = estilos.get(chave)
        if estilo is None:
            continue
        tipografia(estilo, "Times New Roman", tam, TERRACOTA, negrito=True)
        p = estilo.paragraph_format
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if chave == "Heading1" else WD_ALIGN_PARAGRAPH.LEFT
        p.first_line_indent = Cm(0)
        p.space_before, p.space_after = Pt(antes), Pt(depois)
        p.line_spacing = 1.05
        p.keep_with_next = True
        p.keep_together = True

    for chave in ("Caption", "TableCaption", "ImageCaption"):
        if chave not in estilos:
            continue
        estilo = estilos[chave]
        tipografia(estilo, "Times New Roman", 10.5, cor="483C32", italico=True)
        p = estilo.paragraph_format
        p.first_line_indent = Cm(0)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if chave == "ImageCaption" else WD_ALIGN_PARAGRAPH.LEFT
        p.space_before = Pt(4)
        p.space_after = Pt(6)
        p.line_spacing = 1.08
        p.keep_together = True

    for chave in ("Figure", "CaptionedFigure"):
        if chave in estilos:
            p = estilos[chave].paragraph_format
            p.first_line_indent = Cm(0)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    indice = estilos["TOCHeading"]
    tipografia(indice, "Times New Roman", 16, TERRACOTA, negrito=True)
    indice.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    indice.paragraph_format.first_line_indent = Cm(0)
    for chave in ("TOC1", "TOC2"):
        p = estilos[chave].paragraph_format
        p.first_line_indent = Cm(0)
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.line_spacing = 1.0
        p.space_before, p.space_after = Pt(0), Pt(1.5)


def capa_e_rodapes(doc):
    for nome, tipo, tamanho, cor, antes, depois in (
        ("Title", "Arial", 30, TINTA, 42, 22),
        ("Subtitle", "Arial", 12, TERRACOTA, 0, 26),
        ("Author", "Arial", 11, TINTA, 0, 5),
        ("Date", "Arial", 10, "65554A", 22, 0),
    ):
        if nome not in doc.styles:
            continue
        estilo = doc.styles[nome]
        tipografia(estilo, tipo, tamanho, cor, negrito=nome in ("Title", "Subtitle"))
        p = estilo.paragraph_format
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.first_line_indent = Cm(0)
        p.space_before, p.space_after = Pt(antes), Pt(depois)
        p.line_spacing = 1.1
    titulo = next(p for p in doc.paragraphs if p.style.name == "Title")
    instituto = titulo.insert_paragraph_before()
    instituto.alignment = WD_ALIGN_PARAGRAPH.LEFT
    instituto.paragraph_format.first_line_indent = Cm(0)
    instituto.paragraph_format.space_after = Pt(0)
    r = instituto.add_run("ISCTE-IUL")
    r.font.name, r.font.size, r.font.bold = "Arial", Pt(13), True
    r.font.color.rgb = RGBColor.from_string(TERRACOTA)
    filete(titulo)
    for secao in doc.sections:
        for p in secao.footer.paragraphs:
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            p.paragraph_format.first_line_indent = Cm(0)


def estilo_dos_quadros(doc):
    for quadro in doc.tables:
        anterior = quadro._tbl.getprevious()
        legenda = Paragraph(anterior, quadro._parent).text if anterior is not None and anterior.tag == qn("w:p") else ""
        resumo = legenda == "Resumo executivo" and len(quadro.columns) == 3
        compacto = legenda.startswith(("Quadro A1.", "Quadro B12.", "Quadro B18."))
        inteiro = legenda.startswith("Quadro A1.")
        ultima = len(quadro.rows) - 1
        for n, linha in enumerate(quadro.rows):
            visitadas = set()
            for celula in linha.cells:
                if celula._tc in visitadas:
                    continue
                visitadas.add(celula._tc)
                cor = CABECALHO if n == 0 else FUNDO if resumo or n % 2 == 0 else "FFFFFF"
                fundo(celula, cor)
                for p in celula.paragraphs:
                    fmt = p.paragraph_format
                    fmt.first_line_indent = Cm(0)
                    margem = Pt(0.6 if compacto else 1.1)
                    fmt.space_before = margem
                    fmt.space_after = margem
                    fmt.line_spacing = 1 if compacto else 1.05
                    if resumo:
                        fmt.alignment = WD_ALIGN_PARAGRAPH.CENTER
                        fmt.space_before, fmt.space_after = Pt(4), Pt(4)
                    if inteiro and n < ultima:
                        fmt.keep_with_next = True
                    for r in p.runs:
                        r.font.name = "Times New Roman"
                        r.font.size = r.font.size or Pt(11.5)
                        if n == 0:
                            r.bold = True
                            r.font.color.rgb = RGBColor.from_string(TINTA)
                        if resumo:
                            r.font.size = Pt(15 if n == 0 else 10)
                            r.font.color.rgb = RGBColor.from_string(TERRACOTA if n == 0 else TINTA)


def bibliografia(doc):
    em_referencias = False
    for p in doc.paragraphs:
        if (p.style.style_id, p.text) in {
            ("Heading1", "5. Conclusões"),
            ("Heading2", "Configurações dos modelos"),
        }:
            p.paragraph_format.page_break_before = True
        if p.style.style_id == "Heading1":
            em_referencias = p.text == "Referências"
        elif em_referencias and p.text.strip():
            fmt = p.paragraph_format
            fmt.alignment = WD_ALIGN_PARAGRAPH.LEFT
            fmt.left_indent = Cm(0.55)
            fmt.first_line_indent = Cm(-0.55)
            fmt.space_after = Pt(4)
            fmt.line_spacing = 1.08
            fmt.keep_together = True


def aplica(entrada, saida):
    doc = Document(entrada)
    estilo_do_texto(doc)
    capa_e_rodapes(doc)
    estilo_dos_quadros(doc)
    bibliografia(doc)
    doc.save(saida)


if __name__ == "__main__":
    aplica(*sys.argv[1:])
