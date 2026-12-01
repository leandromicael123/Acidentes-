# ajusta_quadros.py entrada.docx saida.docx
# Larguras das colunas dos quadros que o pandoc deixa sem largura definida (w:tblW do tipo "auto"):
# o LibreOffice (PDF) usa colunas iguais e parte as palavras; aqui cada coluna recebe uma largura
# calculada a partir do texto: a palavra mais longa cabe sempre, os valores do corpo tentam caber numa
# linha e o cabeçalho fica no menor n.º de linhas (1, 2 ou 3) que caiba na largura da página.
# Os quadros com largura relativa (w:tblW "pct", os largos do pandoc) recebem larguras pelo mesmo critério, a ocupar a página toda.
# Tamanho de letra: 12 pt se o quadro couber; se não, 11 ou 10 pt (nunca menos, para a letra não ficar muito menor do que a do texto).
# Se a 12 pt algum texto do corpo tiver de partir em linhas e a 11 pt couber tudo numa linha, o quadro fica a 11 pt.
# As linhas dos quadros não se partem entre duas páginas (menos nos quadros com células de texto muito longo, como o das decisões).
# As linhas de título de grupo (só a primeira célula preenchida, a negrito) ocupam a largura toda do quadro. Um texto com espaços que
# não partem (U+00A0), como os nomes das ruas do Quadro da lista, conta como uma palavra e fica numa linha.
import re
import sys
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt

LARG_MAX = 9020   # largura do texto em twips (A4 com margens de 1 polegada)
EM_12 = 240       # 1 em a 12 pt, em twips
MARGEM = 290      # margens interiores da célula (2 x 108 twips) e folga
LARGURAS_FIXAS = {
    "Quadro A1": [2220, 6450],
    "Quadro B12": [1730, 1950, 1280, 720, 1050, 930, 950],
    "Quadro B18": [1210, 2950, 1320, 1250, 930, 930],
}

def largura(s, EM=EM_12):
    """largura aproximada de um texto, em twips, numa letra serifada (EM = largura de 1 em)"""
    em = 0.0
    for c in s:
        if c in "mwMW": em += 0.85
        elif c.isupper(): em += 0.7
        elif c.isdigit(): em += 0.55
        elif c == " ": em += 0.27
        elif c in ".,;:()'«»/-−%+_": em += 0.38
        else: em += 0.5
    return em * EM

def texto(celula):
    return " ".join(p.text for p in celula.paragraphs).strip()

def eh_rotulo(linha, ncol):
    """linha de título de grupo: a primeira célula tem texto, todo a negrito, e as outras estão vazias"""
    cels = linha.cells[:ncol]
    runs = [r for par in cels[0].paragraphs for r in par.runs if r.text.strip()]
    return ncol > 1 and bool(runs) and all(r.bold for r in runs) and all(texto(c) == "" for c in cels[1:])

d = Document(sys.argv[1])
n = 0
tamanhos = []
def keep_next(par):
    par.paragraph_format.keep_with_next = True   # pela API, para o elemento ficar no sítio certo do w:pPr
from docx.text.paragraph import Paragraph
for t in d.tables:
    # a legenda fica sempre com o início do quadro; um quadro curto (até 15 linhas e pouco texto) fica todo na mesma página
    prev = t._tbl.getprevious()
    if prev is not None and prev.tag == qn("w:p"):
        keep_next(Paragraph(prev, t._parent))
    n_carateres = sum(len(texto(c)) for linha in t.rows for c in linha.cells)
    curto = len(t.rows) <= 15 and n_carateres <= 1500
    for linha in (t.rows[:-1] if curto else t.rows[:2]):
        for cel in linha.cells:
            for par in cel.paragraphs:
                keep_next(par)
    # uma linha do quadro não se parte entre duas páginas, a não ser que o quadro tenha células com muito texto
    if max(len(texto(c)) for linha in t.rows for c in linha.cells) <= 300:
        for linha in t.rows:
            pr = linha._tr.get_or_add_trPr()
            if pr.find(qn("w:cantSplit")) is None:
                pr.insert(0, OxmlElement("w:cantSplit"))
    # a linha do cabeçalho repete-se se o quadro passar para outra página
    trPr = t.rows[0]._tr.get_or_add_trPr()
    if trPr.find(qn("w:tblHeader")) is None:
        trPr.append(OxmlElement("w:tblHeader"))
for t in d.tables:
    tblPr = t._tbl.tblPr
    tblW = tblPr.find(qn("w:tblW"))
    if tblW is None or tblW.get(qn("w:type")) not in ("auto", "pct"):
        continue
    era_pct = tblW.get(qn("w:type")) == "pct"
    ncol = len(t.columns)
    # Colunas de valores (até 20 carateres, ou até 25 com pelo menos 30% de algarismos): o valor inteiro numa linha.
    # Colunas de texto: podem partir em linhas, mas nunca a meio de uma palavra.
    # Tamanho de letra: o maior de 12, 11 e 10 pt em que isto cabe na largura da página.
    def medidas(EM):
        pal, corpo, cab, valor = [0.0] * ncol, [0.0] * ncol, [0.0] * ncol, [True] * ncol
        for i, linha in enumerate(t.rows):
            if i > 0 and eh_rotulo(linha, ncol):
                continue                                  # ocupa a largura toda (ver abaixo)
            for j, cel in enumerate(linha.cells[:ncol]):
                s_ = texto(cel)
                pal[j] = max(pal[j], 1.15 * max((largura(w, EM) for w in re.split(r"[ \t\n]+", s_) if w), default=0.0))   # o espaço que não parte (U+00A0) não separa palavras
                if i == 0:
                    cab[j] = largura(s_, EM)
                else:
                    corpo[j] = max(corpo[j], largura(s_, EM))
                    if s_ and (len(s_) > 25 or (len(s_) > 20 and sum(c.isdigit() for c in s_) < 0.3 * len(s_))):
                        valor[j] = False
        return pal, corpo, cab, valor
    for fs in (12, 11, 10):
        EM = EM_12 * fs / 12
        margem = MARGEM if fs == 12 else 2 * 50 + 60
        pal, corpo, cab, valor = medidas(EM)
        minima = [pal[j] + margem for j in range(ncol)]                                   # sem partir palavras
        base = [max(minima[j], corpo[j] + margem) if valor[j] else minima[j] for j in range(ncol)]
        if sum(base) <= LARG_MAX:
            if fs == 12 and sum(max(base[j], corpo[j] + margem) for j in range(ncol)) > LARG_MAX:
                # a 12 pt há texto que tem de partir em linhas: se a 11 pt couber tudo numa linha, o quadro fica a 11 pt
                m11 = 2 * 50 + 60
                pal11, corpo11, _, _ = medidas(EM_12 * 11 / 12)
                if sum(max(pal11[j], corpo11[j]) + m11 for j in range(ncol)) <= LARG_MAX:
                    continue
            break
    else:
        print("aviso: um quadro não cabe a 10 pt sem partir palavras:", texto(t.rows[0].cells[0])[:40])
    if fs < 12:
        for linha in t.rows:
            for cel in linha.cells:
                for par in cel.paragraphs:
                    for run in par.runs:
                        run.font.size = Pt(fs)
        mar = tblPr.find(qn("w:tblCellMar"))
        if mar is None:
            mar = OxmlElement("w:tblCellMar")
            depois = [tblPr.find(qn(x)) for x in ("w:tblLook", "w:tblCaption", "w:tblDescription")]   # ordem do esquema do Word
            depois = [e for e in depois if e is not None]
            if depois:
                depois[0].addprevious(mar)
            else:
                tblPr.append(mar)
        for lado in ("left", "right"):
            e = mar.find(qn("w:" + lado))
            if e is None:
                e = OxmlElement("w:" + lado); mar.append(e)
            e.set(qn("w:w"), "50"); e.set(qn("w:type"), "dxa")
    tamanhos.append(fs)
    completa = [corpo[j] + margem for j in range(ncol)]           # largura para o texto ficar numa linha
    # cabeçalho no menor n.º de linhas (1, 2 ou 3) que caiba
    for k in (1, 2, 3):
        larg = [max(base[j], cab[j] / k + margem) for j in range(ncol)]
        if sum(larg) <= LARG_MAX:
            break
    if sum(larg) > LARG_MAX:
        # primeiro corta o que é só do cabeçalho; depois o texto; os valores ficam inteiros enquanto couberem
        for limite in (base, minima):
            if sum(larg) <= LARG_MAX:
                break
            cortar = sum(larg) - LARG_MAX
            excesso = [max(0.0, larg[j] - limite[j]) for j in range(ncol)]
            if sum(excesso) >= cortar:
                larg = [larg[j] - excesso[j] * cortar / sum(excesso) for j in range(ncol)]
            else:
                larg = list(limite)
        if sum(larg) > LARG_MAX:
            larg = [m * LARG_MAX / sum(minima) for m in minima]
    else:
        # o espaço que sobra vai para as colunas de texto, até o texto caber numa linha
        sobra = LARG_MAX - sum(larg)
        falta = [max(0.0, completa[j] - larg[j]) for j in range(ncol)]
        if sum(falta) > 0:
            dar = min(sobra, sum(falta))
            larg = [larg[j] + falta[j] * dar / sum(falta) for j in range(ncol)]
    if era_pct and sum(larg) < LARG_MAX:
        larg = [x * LARG_MAX / sum(larg) for x in larg]
    legenda = t._tbl.getprevious()
    if legenda is not None and legenda.tag == qn("w:p"):
        nome = Paragraph(legenda, t._parent).text.partition(".")[0]
        fixas = LARGURAS_FIXAS.get(nome, ())
        if len(fixas) == ncol:
            larg = fixas
    larg = [int(round(x)) for x in larg]
    tblW.set(qn("w:type"), "dxa")
    tblW.set(qn("w:w"), str(sum(larg)))
    lay = tblPr.find(qn("w:tblLayout"))
    if lay is None:
        lay = OxmlElement("w:tblLayout")
        depois = [tblPr.find(qn(x)) for x in ("w:tblCellMar", "w:tblLook", "w:tblCaption", "w:tblDescription")]
        depois = [e for e in depois if e is not None]
        if depois:
            depois[0].addprevious(lay)
        else:
            tblPr.append(lay)
    lay.set(qn("w:type"), "fixed")
    for j, g in enumerate(t._tbl.tblGrid.findall(qn("w:gridCol"))):
        g.set(qn("w:w"), str(larg[j]))
    for linha in t.rows:
        for j, cel in enumerate(linha.cells[:ncol]):
            cel.width = larg[j] * 635
    # linhas de título de grupo: uma célula com a largura do quadro, que fica na mesma página que a linha seguinte
    for linha in t.rows[1:]:
        if eh_rotulo(linha, ncol):
            cel = linha.cells[0].merge(linha.cells[ncol - 1])
            for par in cel.paragraphs:
                keep_next(par)
    n += 1
d.save(sys.argv[2])
print("quadros ajustados:", n, "| letra (pt):", tamanhos)
