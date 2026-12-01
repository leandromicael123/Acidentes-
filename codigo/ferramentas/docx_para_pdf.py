# docx_para_pdf.py entrada.docx saida.pdf [saida_atualizada.docx]
# Abre o Word no LibreOffice (sem interface), atualiza os índices (o índice do pandoc vem vazio) e todos os campos,
# exporta para PDF e, se pedido, grava também o Word com o índice preenchido. Corre com o python do LibreOffice.
import sys, os, subprocess, time, uno
from com.sun.star.beans import PropertyValue

def prop(nome, valor):
    p = PropertyValue(); p.Name = nome; p.Value = valor; return p

entrada = os.path.abspath(sys.argv[1]); saida_pdf = os.path.abspath(sys.argv[2])
saida_docx = os.path.abspath(sys.argv[3]) if len(sys.argv) > 3 else None
porta = 2002
proc = subprocess.Popen(["soffice", "--headless", "--invisible", "--nologo", "--norestore",
                         f"--accept=socket,host=localhost,port={porta};urp;StarOffice.ComponentContext"],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    local = uno.getComponentContext()
    resolver = local.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", local)
    ctx = None
    for _ in range(60):
        try:
            ctx = resolver.resolve(f"uno:socket,host=localhost,port={porta};urp;StarOffice.ComponentContext"); break
        except Exception:
            time.sleep(1)
    if ctx is None:
        raise SystemExit("LibreOffice não respondeu")
    desktop = ctx.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", ctx)
    doc = desktop.loadComponentFromURL(uno.systemPathToFileUrl(entrada), "_blank", 0, (prop("Hidden", True),))
    # atualiza os índices (duas vezes: a paginação pode mudar depois de o índice ganhar linhas) e os campos
    for _ in range(2):
        idx = doc.getDocumentIndexes()
        for i in range(idx.getCount()):
            idx.getByIndex(i).update()
        doc.getTextFields().refresh()
        doc.refresh()
    n_idx = doc.getDocumentIndexes().getCount()
    doc.storeToURL(uno.systemPathToFileUrl(saida_pdf), (prop("FilterName", "writer_pdf_Export"),))
    if saida_docx:
        doc.storeToURL(uno.systemPathToFileUrl(saida_docx), (prop("FilterName", "MS Word 2007 XML"),))
    doc.close(True)
    print("índices atualizados:", n_idx, "| PDF:", saida_pdf)
finally:
    try:
        desktop.terminate()
    except Exception:
        pass
    time.sleep(1)
    proc.terminate()
