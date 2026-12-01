# ordena_ppr.py ficheiro.docx  -> põe os elementos de cada w:pPr pela ordem do esquema do Word (o LibreOffice, ao gravar,
# pode deixar o w:sectPr antes do w:pStyle num parágrafo de quebra de secção, e o Word queixa-se). Grava por cima.
import shutil
import sys
import tempfile
import zipfile
from lxml import etree

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
ORDEM = ["pStyle", "keepNext", "keepLines", "pageBreakBefore", "framePr", "widowControl", "numPr", "suppressLineNumbers", "pBdr", "shd",
         "tabs", "suppressAutoHyphens", "kinsoku", "wordWrap", "overflowPunct", "topLinePunct", "autoSpaceDE", "autoSpaceDN", "bidi",
         "adjustRightInd", "snapToGrid", "spacing", "ind", "contextualSpacing", "mirrorIndents", "suppressOverlap", "jc", "textDirection",
         "textAlignment", "textboxTightWrap", "outlineLvl", "divId", "cnfStyle", "rPr", "sectPr", "pPrChange"]
POS = {n: i for i, n in enumerate(ORDEM)}

ficheiro = sys.argv[1]
mudados = 0
tmp = tempfile.mktemp(suffix=".docx")
with zipfile.ZipFile(ficheiro) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
    for item in zin.infolist():
        dados = zin.read(item.filename)
        if item.filename in ("word/document.xml", "word/styles.xml") or item.filename.startswith(("word/footer", "word/header")):
            raiz = etree.fromstring(dados)
            for ppr in raiz.iter(f"{{{W}}}pPr"):
                filhos = list(ppr)
                chave = [POS.get(etree.QName(f).localname, len(ORDEM)) if etree.QName(f).namespace == W else len(ORDEM) for f in filhos]
                if chave != sorted(chave):
                    for f in filhos:
                        ppr.remove(f)
                    for _, f in sorted(zip(chave, filhos), key=lambda t: t[0]):
                        ppr.append(f)
                    mudados += 1
            dados = etree.tostring(raiz, xml_declaration=True, encoding="UTF-8", standalone=True)
        zout.writestr(item, dados)
shutil.move(tmp, ficheiro)
print("parágrafos reordenados:", mudados)
