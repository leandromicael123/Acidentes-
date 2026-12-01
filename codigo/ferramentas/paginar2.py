# paginar2.py entrada.docx saida.docx
# Papel A4; código e resultados a 9 pt (o código no meio do texto, a 11 pt); numeração de páginas só na última secção (o corpo), a começar em 1, com o
# número centrado no rodapé; as secções anteriores (capa, índice e resumo) ficam sem número. Se o documento tiver uma só
# secção, numera tudo a partir de 1. Opções por variáveis de ambiente (PAGINAS_FRENTE, INDICE_NOVA_PAGINA): ver no fim.
import sys
from docx import Document
from docx.shared import Cm, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

d = Document(sys.argv[1])
for st in d.styles:
    if st.style_id in ("SourceCode", "VerbatimChar"):
        st.font.size = Pt(9)
# o código escrito no meio do texto (nomes de ficheiros, de funções e de blocos) fica a 11 pt, para não ficar muito
# mais pequeno do que o texto; os blocos de código e de resultados (estilo SourceCode) continuam a 9 pt
for par in d.element.body.iter(qn("w:p")):
    pPr = par.find(qn("w:pPr"))
    estilo = pPr.find(qn("w:pStyle")) if pPr is not None else None
    if estilo is not None and estilo.get(qn("w:val")) == "SourceCode":
        continue
    for run in par.iter(qn("w:r")):
        rPr = run.find(qn("w:rPr"))
        rs = rPr.find(qn("w:rStyle")) if rPr is not None else None
        if rs is not None and rs.get(qn("w:val")) == "VerbatimChar":
            for tag in ("w:sz", "w:szCs"):
                e = rPr.find(qn(tag))
                if e is None:
                    e = OxmlElement(tag); rPr.append(e)
                e.set(qn("w:val"), "22")
# as legendas das figuras e dos quadros não se partem entre duas páginas, e a figura fica na página da sua legenda
for st in d.styles:
    if st.style_id in ("ImageCaption", "TableCaption"):
        st.paragraph_format.keep_together = True
    if st.style_id == "CaptionedFigure":
        st.paragraph_format.keep_with_next = True
secs = d.sections
for s in secs:
    s.page_width = Cm(21); s.page_height = Cm(29.7)
    s.left_margin = s.right_margin = Cm(2.54); s.top_margin = s.bottom_margin = Cm(2.54)
corpo = secs[-1]
for s in secs:
    s.footer.is_linked_to_previous = False
    # limpa o rodapé
    for p in list(s.footer.paragraphs):
        for r in list(p.runs):
            r._r.getparent().remove(r._r)
# rodapé com o n.º de página só na secção do corpo
p = corpo.footer.paragraphs[0] if corpo.footer.paragraphs else corpo.footer.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run()
for t, txt in (("begin", None), (None, " PAGE "), ("end", None)):
    if t:
        e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), t); r._r.append(e)
    else:
        e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = txt; r._r.append(e)
# a numeração do corpo começa em 1
sectPr = corpo._sectPr
pg = sectPr.find(qn("w:pgNumType"))
if pg is None:
    pg = OxmlElement("w:pgNumType")
    # ordem dos elementos do sectPr exigida pelo Word: pgNumType vem depois de pgMar/paperSrc/pgBorders/lnNumType... e antes de cols
    cols = sectPr.find(qn("w:cols"))
    if cols is not None:
        cols.addprevious(pg)
    else:
        sectPr.append(pg)
pg.set(qn("w:start"), "1")
# Opcional (PAGINAS_FRENTE=romana): as páginas antes do corpo contam em numeração romana minúscula, para o índice mostrar
# «iii» no resumo em vez de um número árabe antes da página 1 do corpo. A 1.ª secção (capa e índice) fica sem número no
# rodapé; se houver secções entre ela e o corpo (por exemplo, o resumo numa secção própria), essas mostram o número
# romano no rodapé, para o leitor encontrar a página que o índice indica.
import os
def num_pagina(sec):
    """devolve o pgNumType do sectPr da secção, criando-o se não existir"""
    sp = sec._sectPr
    pgn = sp.find(qn("w:pgNumType"))
    if pgn is None:
        pgn = OxmlElement("w:pgNumType")
        cols0 = sp.find(qn("w:cols"))
        if cols0 is not None:
            cols0.addprevious(pgn)
        else:
            sp.append(pgn)
    return pgn
def numero_no_rodape(sec):
    """número de página centrado no rodapé da secção"""
    p = sec.footer.paragraphs[0] if sec.footer.paragraphs else sec.footer.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run()
    for t, txt in (("begin", None), (None, " PAGE "), ("end", None)):
        if t:
            e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), t); r._r.append(e)
        else:
            e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = txt; r._r.append(e)
if os.environ.get("PAGINAS_FRENTE") == "romana" and len(secs) > 1:
    for k, s in enumerate(secs[:-1]):
        pgn = num_pagina(s)
        pgn.set(qn("w:fmt"), "lowerRoman")
        if k == 0:
            pgn.set(qn("w:start"), "1")
        else:
            numero_no_rodape(s)
# Opcional (INDICE_NOVA_PAGINA=1): o índice começa numa página nova, para a capa ficar sozinha na 1.ª página e o índice
# não passar uma ou duas linhas para a página seguinte
if os.environ.get("INDICE_NOVA_PAGINA") == "1":
    for st in d.styles:
        if st.style_id == "TOCHeading":
            st.paragraph_format.page_break_before = True
# linhas do índice com 3 pt de espaço depois (o LibreOffice usa os estilos TOC 1 e TOC 2 ao refazer o índice)
from docx.enum.style import WD_STYLE_TYPE
for nome in ("TOC 1", "TOC 2"):
    try:
        st = d.styles[nome]
    except KeyError:
        st = d.styles.add_style(nome, WD_STYLE_TYPE.PARAGRAPH)
        st.base_style = d.styles["Normal"]
    st.paragraph_format.space_before = Pt(0)
    st.paragraph_format.space_after = Pt(3)
    st.paragraph_format.left_indent = Cm(0.5) if nome == "TOC 2" else Cm(0)
d.save(sys.argv[2])
print("secções:", len(secs), "| numeração a partir da secção", len(secs))
