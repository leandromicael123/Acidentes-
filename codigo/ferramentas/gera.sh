#!/bin/bash
# gera.sh pasta ficheiro.qmd  -> Word (relatorio.py da pasta do relatório, que corre o código em Python e chama o pandoc),
# paginação (A4, n.º de página a partir do corpo), larguras dos quadros, PDF com o índice atualizado (LibreOffice/UNO) e
# imagens das páginas em png/
#
# Exemplo, a partir da pasta principal:
# PAGINAS_FRENTE=romana INDICE_NOVA_PAGINA=1 ESTILO_RELATORIO=1 bash ferramentas/gera.sh Parte2_PeoesCarros Parte2_PeoesCarros.qmd
# Saídas na pasta do relatório: <nome>_final.pdf (PDF final), <nome>_final_indice.docx (Word com o índice preenchido) e,
# se o relatório gravar <nome>_quadros.json, <nome>_quadros.xlsx (quadros em Excel, com números e uma folha de índice).
# Requisitos: Python 3 com os packages do requirements.txt, pandoc e LibreOffice, cujo módulo
# uno tem de estar disponível no Python que corre docx_para_pdf.py (por omissão python3; noutro caso, indicar outro com
# PYUNO=/caminho/do/python); pdftoppm (poppler), opcional, para as imagens das páginas.
# Opções do paginar2.py (variáveis de ambiente): PAGINAS_FRENTE=romana conta em numeração romana as páginas antes do
# corpo; a capa e o índice ficam sem número no rodapé, e o resumo, numa secção própria, mostra o número romano.
# INDICE_NOVA_PAGINA=1 começa o índice numa página nova, com a capa sozinha na 1.ª página.
# ESTILO_RELATORIO=1 aplica a tipografia, os títulos e os quadros do relatório do Grupo 20.
set -eo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$1"
case "${LC_ALL:-${LANG:-}}" in *[Uu][Tt][Ff]-8*|*[Uu][Tt][Ff]8*) ;; *) export LC_ALL=C.UTF-8 LANG=C.UTF-8 ;; esac
base="${2%.qmd}"
python3 relatorio.py "$2" 2>&1 | tail -6
python3 "$DIR/paginar2.py" "$base.docx" "${base}_pag.docx"
python3 "$DIR/ajusta_quadros.py" "${base}_pag.docx" "${base}_final.docx"
if [ "${ESTILO_RELATORIO:-0}" = 1 ]; then
    python3 "$DIR/estilo_relatorio.py" "${base}_final.docx" "${base}_final.docx"
fi
rm -f "${base}_pag.docx"
T=""; if command -v timeout > /dev/null; then T="timeout 300"; fi
$T "${PYUNO:-python3}" "$DIR/docx_para_pdf.py" "${base}_final.docx" "${base}_final.pdf" "${base}_final_indice.docx"
python3 "$DIR/ordena_ppr.py" "${base}_final_indice.docx"
if [ -f "${base}_quadros.json" ]; then python3 "$DIR/quadros_excel.py" "${base}_quadros.json" "${base}_quadros.xlsx"; fi
if command -v pdftoppm > /dev/null; then rm -rf png && mkdir png && pdftoppm -r 70 -png "${base}_final.pdf" png/p > /dev/null 2>&1; fi
python3 - "${base}_final.pdf" <<'EOF' || true
import sys, re
from pypdf import PdfReader
r = PdfReader(sys.argv[1]); print("páginas:", len(r.pages))
for i, p in enumerate(r.pages):
    t = p.extract_text() or ""
    for h in re.findall(r"^\s*((?:\d+\.|Anexo|Referências|Resumo)[^\n]{0,60})$", t, re.M):
        if not re.match(r"^\d+\.\d", h) and len(h) < 70: print(f"  p.{i+1}: {h.strip()}")
EOF
