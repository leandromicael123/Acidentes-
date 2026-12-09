"""Mantém o código visível no notebook sincronizado com o Quarto.

Uso: python sincroniza_notebook.py [--verificar]
A opção de verificação não modifica ficheiros.
"""
import argparse
import ast
from pathlib import Path

import nbformat

from relatorio import BLOCO, EXPRESSAO, opcoes

PASTA = Path(__file__).resolve().parent
QUARTO = PASTA / "Parte2_PeoesCarros.qmd"
NOTEBOOK = PASTA / "Analise_Peoes_Carros.ipynb"


def carregar_blocos():
    """Lê os blocos na ordem original e verifica a sintaxe Python."""
    fonte = QUARTO.read_text(encoding="utf-8")
    blocos = {}
    fim_anterior = 0

    def validar_expressoes(texto):
        for expressao in EXPRESSAO.finditer(texto):
            ast.parse(expressao.group(1).strip(), mode="eval")

    for bloco in BLOCO.finditer(fonte):
        validar_expressoes(fonte[fim_anterior:bloco.start()])
        opcoes_bloco, codigo = opcoes(bloco.group(1))
        nome = opcoes_bloco["label"]
        if nome in blocos:
            raise ValueError(f"Nome de bloco repetido: {nome}")
        ast.parse(codigo, filename=nome)
        blocos[nome] = codigo
        fim_anterior = bloco.end()
    validar_expressoes(fonte[fim_anterior:])
    return blocos


def sincronizar(verificar=False):
    """Compara células por ordem e por conteúdo, sem executar a análise."""
    blocos = carregar_blocos()
    notebook = nbformat.read(NOTEBOOK, as_version=4)
    nbformat.validate(notebook)
    nomes = []
    alterados = []
    for celula in notebook.cells:
        if celula.cell_type != "code":
            continue
        cabecalho, _, codigo = celula.source.partition("\n")
        if not cabecalho.startswith("%%analise "):
            ast.parse(celula.source)
            continue
        nome = cabecalho.removeprefix("%%analise ").strip()
        nomes.append(nome)
        esperado = blocos[nome]
        if codigo.strip() != esperado.strip():
            alterados.append(nome)
            celula.source = f"%%analise {nome}\n{esperado}\n"
            celula.outputs = []
            celula.execution_count = None
    if nomes != list(blocos):
        raise ValueError("A ordem ou os nomes dos blocos não coincidem.")
    if verificar and alterados:
        raise ValueError(f"Células dessincronizadas: {alterados}")
    if not verificar and alterados:
        nbformat.write(notebook, NOTEBOOK)
    print(f"{len(nomes)} blocos verificados; {len(alterados)} atualizados.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verificar", action="store_true")
    args = parser.parse_args()
    sincronizar(args.verificar)


if __name__ == "__main__":
    main()
