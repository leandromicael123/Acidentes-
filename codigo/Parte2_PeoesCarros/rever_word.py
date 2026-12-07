"""Repara os campos da versão editorial do relatório PACD 20 sem o regenerar.

Uso: python rever_word.py PACD_20_revisto.docx PACD_20_final.docx
"""

import argparse
import re
from copy import deepcopy
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZipFile

from lxml import etree

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
SPACE = "{http://www.w3.org/XML/1998/namespace}space"
ETIQUETAS = ("Figura", "Quadro")


def texto(paragrafo):
    return "".join(no.text or "" for no in paragrafo.iter(W + "t"))


def corrigir_indices(documento, estilos):
    """Liga os índices às sequências e conserva a apresentação ao atualizar."""
    for campo in documento.iter(W + "instrText"):
        for etiqueta in ETIQUETAS:
            antigo = rf'TOC \t "PACD legenda de {etiqueta.lower()},1" \h \z'
            if (campo.text or "").strip() == antigo:
                campo.text = rf' TOC \h \z \c "{etiqueta}" '

    modelo = estilos.find(f"{W}style[@{W}styleId='ndicedeilustraes1']")
    if modelo is None:
        raise ValueError("O Word de origem não contém o estilo editorial do índice de ilustrações.")
    if estilos.find(f"{W}style[@{W}styleId='TableofFigures']") is None:
        estilo = etree.SubElement(estilos, W + "style", {W + "type": "paragraph", W + "styleId": "TableofFigures"})
        for nome, valor in [("name", "table of figures"), ("basedOn", modelo.get(W + "styleId")), ("next", "Normal")]:
            etree.SubElement(estilo, W + nome, {W + "val": valor})


def registar_etiquetas(definicoes):
    """Disponibiliza as etiquetas no diálogo de inserção de legendas do Word."""
    legendas = definicoes.find(W + "captions")
    if legendas is None:
        legendas = etree.Element(W + "captions")
        seguintes = {"readModeInkLockDown", "smartTagType", "schemaLibrary", "shapeDefaults",
                     "doNotEmbedSmartTags", "decimalSymbol", "listSeparator"}
        posicao = next((i for i, no in enumerate(definicoes)
                        if etree.QName(no).localname in seguintes), len(definicoes))
        definicoes.insert(posicao, legendas)
    for etiqueta in ETIQUETAS:
        if legendas.find(f"{W}caption[@{W}name='{etiqueta}']") is None:
            posicao = "below" if etiqueta == "Figura" else "above"
            nova = etree.Element(W + "caption", {W + "name": etiqueta, W + "pos": posicao})
            legendas.insert(len(legendas.findall(W + "caption")), nova)


def corrigir_sequencias(documento):
    """Usa uma sequência por etiqueta, reiniciada em cada anexo."""
    alvos = {}
    iniciadas = set()
    for paragrafo in documento.iter(W + "p"):
        legenda = re.match(r"^(Figura|Quadro) ([AB]?)(\d+) - ", texto(paragrafo))
        if not legenda:
            continue
        etiqueta, anexo, _ = legenda.groups()
        for campo in paragrafo.iter(W + "instrText"):
            if not re.match(rf"^\s*SEQ {etiqueta}[AB]?\s", campo.text or ""):
                continue
            grupo = (etiqueta, anexo)
            reinicio = r" \r 1" if anexo and grupo not in iniciadas else ""
            iniciadas.add(grupo)
            campo.text = rf" SEQ {etiqueta}{reinicio} \* ARABIC "
            alvos[texto(paragrafo)] = paragrafo
    return alvos


def inserir_remissao(no, correspondencia, marcador, numero):
    """Substitui apenas o algarismo; as palavras e a formatação ficam no sítio."""
    run = no.getparent()
    if [filho.tag for filho in run if filho.tag != W + "rPr"] != [W + "t"]:
        raise ValueError("A remissão ocupa um segmento com conteúdo adicional.")
    inicio, fim = correspondencia.span(1)
    sufixo = no.text[fim:]
    no.text = no.text[:inicio]
    no.set(SPACE, "preserve")
    cursor = run
    for tipo, conteudo in [
        ("fldChar", "begin"), ("instrText", rf" REF {marcador} \h "),
        ("fldChar", "separate"), ("t", numero), ("fldChar", "end"), ("t", sufixo),
    ]:
        novo = deepcopy(run)
        novo.remove(novo.find(W + "t"))
        filho = etree.SubElement(novo, W + tipo)
        if tipo == "fldChar":
            filho.set(W + "fldCharType", conteudo)
        else:
            filho.text = conteudo
            filho.set(SPACE, "preserve")
        cursor.addnext(novo)
        cursor = novo


def corrigir_quadro_b1(alvos):
    b1 = next(p for s, p in alvos.items() if s.startswith("Quadro B1 - Proporção de valores omissos"))
    tabela = b1.getnext()
    if tabela is None or tabela.tag != W + "tbl":
        raise ValueError("A legenda do Quadro B1 não precede a tabela esperada.")
    remissoes = [
        (r"Categoria própria nos pares \(Quadro (5)\)",
         "Razões de chances de lesão grave ou mortal nas regressões logísticas condicionais"),
        (r"Categoria de informação em falta nos modelos \(Quadro (3)\)",
         "Atropelamentos por característica da passadeira"),
    ]
    for expressao, descricao in remissoes:
        titulo, alvo = next((s, p) for s, p in alvos.items() if s.startswith("Quadro ") and " - " + descricao in s)
        numero = titulo.split()[1]
        marcador = next(b.get(W + "name") for b in alvo.iter(W + "bookmarkStart")
                        if b.get(W + "name", "").startswith("CNum"))
        for no in list(tabela.iter(W + "t")):
            correspondencia = re.search(expressao, no.text or "")
            if correspondencia:
                inserir_remissao(no, correspondencia, marcador, numero)


def rever(origem, destino):
    if origem.resolve() == destino.resolve():
        raise ValueError("Indique um ficheiro de destino diferente do original.")
    with ZipFile(origem) as entrada:
        partes = {nome: etree.fromstring(entrada.read(nome))
                  for nome in ("word/document.xml", "word/styles.xml", "word/settings.xml")}
        documento = partes["word/document.xml"]
        corrigir_indices(documento, partes["word/styles.xml"])
        registar_etiquetas(partes["word/settings.xml"])
        corrigir_quadro_b1(corrigir_sequencias(documento))
        for no in documento.iter(W + "t"):
            if no.text and "Ambas aprendem com ocorrências anteriores." in no.text:
                no.text = no.text.replace("Ambas aprendem com ocorrências anteriores.",
                                          "Ambas foram ajustadas com dados de anos anteriores.")
        with NamedTemporaryFile(dir=destino.parent, delete=False) as temporario:
            caminho = Path(temporario.name)
        try:
            with ZipFile(caminho, "w") as saida:
                for item in entrada.infolist():
                    if item.filename in partes:
                        dados = etree.tostring(partes[item.filename], encoding="UTF-8", xml_declaration=True, standalone=True)
                    else:
                        dados = entrada.read(item)
                    saida.writestr(item, dados)
                saida.comment = entrada.comment
            caminho.replace(destino)
        finally:
            caminho.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("origem", type=Path)
    parser.add_argument("destino", type=Path)
    args = parser.parse_args()
    rever(args.origem, args.destino)
