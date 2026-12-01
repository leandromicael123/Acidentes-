# quadros_excel.py entrada.json saida.xlsx
# Faz o Excel com os quadros do relatório a partir do JSON que o relatório grava (um quadro por entrada: nome, título, casas
# decimais, colunas e linhas). Os valores escritos à portuguesa (2.502; 85,1; −0,94) e os números passam a números, com o
# mesmo n.º de casas decimais do relatório; o resto fica como texto. Letra Arial, título, cabeçalho a negrito, linha de
# cabeçalho fixa e uma folha «Índice» com a lista dos quadros.
import json
import re
import sys
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

NUMERO = re.compile(r"^[−-]?(\d{1,3}(\.\d{3})+|\d+)(,\d+)?$")
ARIAL = "Arial"


def converte(v, cabecalho, casas_quadro):
    """devolve (valor, casas decimais) para números; (texto, None) para o resto"""
    if v is None:
        return None, None
    if cabecalho == "DTMN":
        return str(v), None
    if isinstance(v, bool):
        return ("Sim" if v else "Não"), None
    if isinstance(v, (int, float)):
        if float(v).is_integer():
            return int(v), 0
        return float(v), casas_quadro
    s = str(v).strip()
    if not NUMERO.match(s) or re.search(r"(?i)\bano\b|período", cabecalho or ""):
        return v, None
    negativo = s[0] in "−-"
    s = s.lstrip("−-")
    casas = len(s.split(",")[1]) if "," in s else 0
    x = float(s.replace(".", "").replace(",", "."))
    x = -x if negativo else x
    return (int(x) if casas == 0 else x), casas


def formato(casas):
    return "#,##0" if casas == 0 else "#,##0." + "0" * casas


dados = json.load(open(sys.argv[1], encoding="utf-8"))
# o JSON é a lista dos quadros (relatório) ou um objeto com a lista em «quadros» e, se se quiser, o título do índice,
# as notas do índice e a linha da fonte de cada folha (outros documentos feitos com estas ferramentas)
if isinstance(dados, dict):
    quadros = dados["quadros"]
else:
    quadros, dados = dados, {}
TITULO = dados.get("titulo", "Quadros do relatório «Passadeiras com mais atropelamentos e carros mais velhos» (PACD 2026/27, Projeto, Parte 2, Grupo 20)")
FONTE = dados.get("fonte", "Fonte: relatório do Grupo 20 (PACD 2026/27, Projeto, Parte 2). Os valores numéricos saem do código em Python do anexo C.")
NOTAS = dados.get("notas", [
    "Cada quadro está numa folha com o mesmo nome. Os números estão guardados como números: no Excel em português "
    "aparecem com vírgula decimal e ponto nos milhares.",
    "Os valores com intervalo de confiança, como «2,66 (2,32 a 3,04)», ficam como texto, tal como no relatório.",
    "Os dados da ANSR não estão incluídos: só os resultados agregados que aparecem no relatório."])
saida = Workbook()
indice = saida.active
indice.title = "Índice"
fino = Side(style="thin", color="999999")
cab_fill = PatternFill("solid", fgColor="DCE6F1")
for q in quadros:
    nome, titulo, cab, corpo = q["nome"], q["titulo"], q["colunas"], q["linhas"]
    casas_q = q.get("casas", 1)
    casas_q = casas_q[0] if isinstance(casas_q, list) else casas_q
    ws = saida.create_sheet(nome)
    ws["A1"] = titulo
    ws["A1"].font = Font(name=ARIAL, size=11, bold=True)
    for j, c in enumerate(cab, start=1):
        cel = ws.cell(row=3, column=j, value=c)
        cel.font = Font(name=ARIAL, size=10, bold=True)
        cel.fill = cab_fill
        cel.alignment = Alignment(wrap_text=True, vertical="top")
        cel.border = Border(bottom=fino)
    larguras = [len(str(c or "")) for c in cab]
    for i, r in enumerate(corpo, start=4):
        for j, v in enumerate(r, start=1):
            x, casas = converte(v, cab[j - 1], casas_q)
            cel = ws.cell(row=i, column=j, value=x)
            cel.font = Font(name=ARIAL, size=10)
            if isinstance(x, str) and x.startswith("https://www.openstreetmap.org/"):
                cel.hyperlink = x
                cel.font = Font(name=ARIAL, size=10, color="0563C1", underline="single")
            if casas is not None:
                cel.number_format = formato(casas)
                cel.alignment = Alignment(horizontal="right", vertical="top")
            else:
                cel.alignment = Alignment(wrap_text=True, vertical="top")
            larguras[j - 1] = max(larguras[j - 1], len(str(v if v is not None else "")))
    ws.cell(row=len(corpo) + 5, column=1, value=FONTE).font = Font(name=ARIAL, size=9, italic=True)
    for j, l in enumerate(larguras, start=1):
        ws.column_dimensions[get_column_letter(j)].width = min(max(10, l * 0.95 + 2), 55)
    ws.freeze_panes = "A4"

indice["A1"] = TITULO
indice["A1"].font = Font(name=ARIAL, size=11, bold=True)
notas = NOTAS
for k, n in enumerate(notas, start=2):
    indice.cell(row=k, column=1, value=n).font = Font(name=ARIAL, size=10)
linha0 = len(notas) + 3
for j, c in enumerate(("Folha", "Título do quadro"), start=1):
    cel = indice.cell(row=linha0, column=j, value=c)
    cel.font = Font(name=ARIAL, size=10, bold=True)
    cel.fill = cab_fill
for k, q in enumerate(quadros, start=linha0 + 1):
    a = indice.cell(row=k, column=1, value=q["nome"])
    a.font = Font(name=ARIAL, size=10, color="0563C1", underline="single")
    a.hyperlink = f"#'{q['nome']}'!A1"
    b = indice.cell(row=k, column=2, value=q["titulo"])
    b.font = Font(name=ARIAL, size=10)
    b.alignment = Alignment(wrap_text=True, vertical="top")
indice.column_dimensions["A"].width = 14
indice.column_dimensions["B"].width = 110
saida.save(sys.argv[2])
print("folhas:", len(quadros), "| gravado:", sys.argv[2])
