"""Consulta apenas nós públicos do OpenStreetMap e guarda o resultado da verificação."""

import argparse
import csv
import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

API = "https://api.openstreetmap.org/api/0.6"
CORTES = ("2023-12-31", "2024-12-31")
COLUNAS = [
    "id",
    "Consulta",
    "Resposta",
    "lat_atual",
    "lon_atual",
    "versao",
    "data_versao",
    "highway",
    "railway",
    "crossing",
    "crossing_markings",
    "crossing_signals",
]


def consulta(caminho):
    pedido = Request(
        f"{API}/{caminho}",
        headers={"User-Agent": "PACD-ISCTE/1.0 (auditoria académica de travessias)"},
    )
    for tentativa in range(3):
        try:
            with urlopen(pedido, timeout=20) as resposta:
                return json.load(resposta)["elements"]
        except HTTPError as erro:
            if erro.code in (404, 410):
                return None
            if erro.code not in (429, 500, 502, 503, 504) or tentativa == 2:
                raise
            espera = erro.headers.get("Retry-After", "")
            time.sleep(
                min(int(espera), 30) if espera.isdecimal() else 2 ** (tentativa + 1)
            )
        except URLError:
            if tentativa == 2:
                raise
            time.sleep(2 ** (tentativa + 1))


def lote(ids):
    elementos = consulta("nodes.json?nodes=" + ",".join(ids))
    if elementos is None:
        if len(ids) == 1:
            return {ids[0]: None}
        metade = len(ids) // 2
        return lote(ids[:metade]) | lote(ids[metade:])
    return {str(n["id"]): n for n in elementos}


def linha(id_no, no, data_consulta, falta="Sem nó visível"):
    d = {"id": id_no, "Consulta": data_consulta, "Resposta": falta}
    if no is None or not no.get("visible", True):
        return d
    tags = no.get("tags", {})
    return d | {
        "Resposta": "Visível",
        "lat_atual": no.get("lat"),
        "lon_atual": no.get("lon"),
        "versao": no.get("version"),
        "data_versao": no.get("timestamp"),
        "highway": tags.get("highway", ""),
        "railway": tags.get("railway", ""),
        "crossing": tags.get("crossing", ""),
        "crossing_markings": tags.get("crossing:markings", ""),
        "crossing_signals": tags.get("crossing:signals", ""),
    }


def historial(id_no, data_consulta):
    versoes = consulta(f"node/{id_no}/history.json")
    resposta = []
    for corte in CORTES:
        anteriores = [
            n for n in (versoes or []) if n.get("timestamp", "9999")[:10] <= corte
        ]
        no = max(anteriores, key=lambda n: n["version"]) if anteriores else None
        falta = "Sem versão pública até à data" if versoes else "Sem histórico público"
        resposta.append(
            linha(id_no, no, data_consulta, falta) | {"Data de referência": corte}
        )
    return resposta


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "ids", type=Path, help="Um identificador público de nó OSM por linha."
    )
    p.add_argument("saida", type=Path, help="CSV com a consulta.")
    p.add_argument(
        "--historico",
        action="store_true",
        help="Consulta as versões nos fins de 2023 e 2024.",
    )
    p.add_argument(
        "--data",
        default=date.today().isoformat(),
        help="Data da consulta, em formato ISO.",
    )
    args = p.parse_args()
    ids = list(
        dict.fromkeys(
            x.strip()
            for x in args.ids.read_text(encoding="utf-8-sig").splitlines()
            if x.strip()
        )
    )
    if not ids or not all(x.isascii() and x.isdecimal() for x in ids):
        raise ValueError(
            "A lista deve conter apenas identificadores numéricos de nós do OpenStreetMap."
        )
    colunas = COLUNAS
    if args.historico:
        with ThreadPoolExecutor(max_workers=2) as pool:
            resultados = [
                r for ls in pool.map(lambda x: historial(x, args.data), ids) for r in ls
            ]
        colunas = [*colunas, "Data de referência"]
    else:
        mapa = {}
        for i in range(0, len(ids), 70):
            mapa.update(lote(ids[i : i + 70]))
        resultados = [linha(x, mapa.get(x), args.data, "Sem nó devolvido") for x in ids]
    with args.saida.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=colunas)
        w.writeheader()
        w.writerows(resultados)
    print(
        f"{len(ids)} nós consultados na API pública. {len(resultados)} linhas guardadas."
    )


if __name__ == "__main__":
    main()
