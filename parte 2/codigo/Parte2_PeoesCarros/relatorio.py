"""relatorio.py: gera o relatório em Word a partir do Parte2_PeoesCarros.qmd (texto com blocos de código em Python).

Uso, na pasta do relatório:   python relatorio.py Parte2_PeoesCarros.qmd
Saídas em outputs/relatorios: Word, Markdown e JSON dos quadros. Figuras em outputs/graficos/png.

Faz o que o knitr faz num R Markdown. Corre os blocos ```{python} pela ordem em que aparecem, todos no mesmo ambiente,
e troca cada `{python} expressão` do texto pelo seu valor, calculado depois dos blocos que estão antes dela.
- Nos blocos com «#| anexo: tudo» (o que vem por omissão), nada aparece no corpo: o código e o que ele escreve vão para
  o anexo C. Como num notebook, as expressões soltas de um bloco escrevem o seu valor.
- Nos blocos com «#| anexo: codigo» (quadros e figuras), o que o bloco escreve fica no corpo e só o código vai para o anexo.
- Nos blocos com «#| anexo: nao», o que o bloco escreve fica no corpo e o código não vai para o anexo.
- Nos blocos com «#| anexo: corpo», o código e o que ele escreve ficam no corpo, no sítio onde o bloco corre (é o que
  faz o documento da análise exploratória).
O resumo escreve-se no fim, porque os números só existem depois dos cálculos, e passa para o sítio da marca
<!-- resumo-aqui -->. O anexo de código só é composto quando a fonte contém a marca <!-- anexo-c -->.
O Word sai do pandoc, com as mesmas opções que o R Markdown usa (índice com dois níveis).
"""

import ast
import contextlib
import io
import os
import re
import shutil
import subprocess
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

BLOCO = re.compile(r"^```\{python\}[ \t]*\n(.*?)^```[ \t]*$", re.S | re.M)
EXPRESSAO = re.compile(r"`\{python\}\s+([^`]+)`")
FONTES_NO_FIM = ["preparacao.py", "metodos.py", "dados_modelos.py"]


def mostra(valor):
    """Texto de um valor solto, como num notebook."""
    if isinstance(valor, str):
        return valor
    if isinstance(valor, (pd.DataFrame, pd.Series)):
        return valor.to_string()
    if isinstance(valor, dict):
        return (
            pd.Series(valor, dtype=object)
            .map(
                lambda v: (
                    f"{v:.7g}"
                    if isinstance(v, (float, np.floating))
                    else (v.item() if isinstance(v, (np.integer, np.bool_)) else v)
                )
            )
            .to_string()
        )
    if isinstance(valor, (float, np.floating)):
        return f"{valor:.7g}"
    if isinstance(valor, (np.integer, np.bool_)):
        return str(valor.item())
    return repr(valor)


def corre(codigo, nome, ns, soltos):
    """Corre o código de um bloco e devolve o que ele escreveu e os avisos."""
    from exportacao_analise import no_bloco

    arvore = ast.parse(codigo, filename=nome)
    saida = io.StringIO()
    with (
        no_bloco(ns.get("auditoria"), nome),
        contextlib.redirect_stdout(saida),
        warnings.catch_warnings(record=True) as avisos,
    ):
        warnings.simplefilter("always")
        for no in arvore.body:
            if soltos and isinstance(no, ast.Expr):
                valor = eval(compile(ast.Expression(no.value), nome, "eval"), ns)
                if valor is not None and not type(valor).__module__.startswith(
                    "matplotlib"
                ):
                    print(mostra(valor))
            else:
                exec(compile(ast.Module([no], []), nome, "exec"), ns)
    return saida.getvalue(), [
        f"{nome}: {a.category.__name__}: {a.message}" for a in avisos
    ]


def opcoes(codigo):
    """Opções do bloco nas primeiras linhas, «#| chave: valor»; devolve as opções e o código sem elas."""
    op, linhas = {}, codigo.split("\n")
    while linhas and linhas[0].startswith("#|"):
        chave, _, valor = linhas.pop(0)[2:].partition(":")
        op[chave.strip()] = valor.strip()
    return op, "\n".join(linhas).strip("\n")


def texto(segmento, ns):
    return EXPRESSAO.sub(lambda m: str(eval(m.group(1), ns)), segmento)


def anexo_saida(s):
    return "\n".join("## " + linha for linha in s.rstrip("\n").split("\n"))


def corre_todos(qmd, ns):
    """Corre todos os blocos de outro .qmd no ambiente ns, sem mostrar o que escrevem (para documentos que usam os mesmos
    números, como o guia da apresentação). As figuras e o ficheiro dos quadros voltam a ser gravados na pasta, iguais.
    """
    with open(qmd, encoding="utf-8") as fonte:
        texto_qmd = fonte.read()
    for m in BLOCO.finditer(texto_qmd):
        op, codigo = opcoes(m.group(1))
        corre(codigo, op.get("label", "bloco"), ns, soltos=False)


def gera(qmd):
    pasta, ficheiro = os.path.split(os.path.abspath(qmd))
    fonte = Path(qmd).resolve().read_text(encoding="utf-8")
    raiz = Path(__file__).resolve().parents[2]
    saida = Path(os.environ.get("PACD_RESULTADOS", raiz / "outputs")).resolve()
    os.environ["PACD_RESULTADOS"] = str(saida)
    documentos = saida / "relatorios"
    documentos.mkdir(parents=True, exist_ok=True)
    os.chdir(documentos)
    sys.path.insert(
        0, pasta
    )  # o metodos.py e o preparacao.py estão na pasta do relatório
    base = os.path.splitext(ficheiro)[0]
    inclui_anexo = "<!-- anexo-c -->" in fonte
    pd.set_option(
        "display.width",
        130,
        "display.max_columns",
        40,
        "display.max_rows",
        120,
        "display.float_format",
        lambda v: f"{v:.7g}",
    )
    ns = {"__name__": "__relatorio__"}
    corpo, anexo, avisos, inicio = [], [], [], 0
    for m in BLOCO.finditer(fonte):
        corpo.append(texto(fonte[inicio : m.start()], ns))
        op, codigo = opcoes(m.group(1))
        nome, modo = op.get("label", f"bloco{len(anexo) + 1}"), op.get("anexo", "tudo")
        saida, av = corre(
            codigo,
            nome,
            ns,
            soltos=(modo == "corpo" or (inclui_anexo and modo == "tudo")),
        )
        avisos += av
        if modo == "corpo":
            corpo.append(
                f"\n```python\n{codigo}\n```\n"
                + (f"\n```\n{anexo_saida(saida)}\n```\n" if saida.strip() else "")
            )
        elif modo != "tudo":
            corpo.append(saida)
        if inclui_anexo and modo in ("tudo", "codigo"):
            titulo = f"\n\n**Bloco `{nome}`**\n\n```python\n{codigo}\n```\n"
            resultado = (
                f"\n```\n{anexo_saida(saida)}\n```\n"
                if modo == "tudo" and saida.strip()
                else ""
            )
            anexo.append(titulo + resultado)
        inicio = m.end()
    corpo.append(texto(fonte[inicio:], ns))
    md = "".join(corpo)
    # o resumo passa para o início
    i, j = md.find("<!-- resumo-inicio -->"), md.find("<!-- resumo-fim -->")
    if i >= 0 and j > i:
        resumo = md[i + len("<!-- resumo-inicio -->") : j]
        md = md[:i] + md[j + len("<!-- resumo-fim -->") :]
        md = md.replace("<!-- resumo-aqui -->", resumo, 1)
    if inclui_anexo:
        fontes = "".join(
            f"\n\n**{p}**\n\n```python\n{Path(pasta, p).read_text(encoding='utf-8').rstrip()}\n```\n"
            for p in FONTES_NO_FIM
        )
        md = md.replace("<!-- anexo-c -->", "".join(anexo) + fontes, 1)
    open(base + ".md", "w", encoding="utf-8").write(md)
    pandoc = shutil.which("pandoc") or os.path.join(
        os.environ.get("RSTUDIO_PANDOC", ""), "pandoc"
    )
    # índice, exceto se o cabeçalho YAML do .qmd tiver «toc: false» (como o guia da apresentação)
    yaml = re.match(r"---\n(.*?)\n---", fonte, re.S)
    indice = (
        []
        if yaml and re.search(r"^toc:\s*false\s*$", yaml.group(1), re.M)
        else ["--table-of-contents", "--toc-depth", "2"]
    )
    subprocess.run(
        [
            pandoc,
            base + ".md",
            "--to",
            "docx",
            "--from",
            "markdown+autolink_bare_uris+tex_math_single_backslash",
            "--output",
            base + ".docx",
            *indice,
            "--highlight-style",
            "tango",
            "--columns=150",
        ],
        check=True,
    )
    print("saída:", str(documentos / (base + ".docx")))
    print("N.º de avisos:", len(avisos))
    for a in sorted(set(avisos)):
        print("  ", a[:200])


if __name__ == "__main__":
    gera(sys.argv[1])
