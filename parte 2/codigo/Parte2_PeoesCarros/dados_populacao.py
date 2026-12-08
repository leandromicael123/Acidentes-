"""Prepara os dois ficheiros de população que acompanham o relatório."""

import argparse
import json
import math
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import geopandas as gpd
import numpy as np
import pandas as pd

from populacao import CRS_GRELHA, LADO_CELULA

API_INE = "https://www.ine.pt/ine/json_indicador/pindica.jsp"
SERIES = {"0008273": range(2012, 2020), "0012918": range(2022, 2025)}
CODIGOS_ILHAS = {"31", "32", *(str(c) for c in range(41, 50))}


def le_serie(indicador, anos):
    parametros = {
        "op": 2,
        "varcd": indicador,
        "lang": "PT",
        "Dim1": ",".join(f"S7A{a}" for a in anos),
        "Dim3": "T",
        "Dim4": "T",
    }
    pedido = Request(
        f"{API_INE}?{urlencode(parametros)}",
        headers={"User-Agent": "PACD/1.0 (estimativas de população do INE)"},
    )
    with urlopen(pedido, timeout=60) as resposta:
        return json.load(resposta)[0]


def extrato_municipal(series, limites):
    continente = limites.set_index("dtmn")["municipio"].to_dict()
    linhas = []
    for serie in series:
        codigo = serie["IndicadorCod"]
        anos = SERIES[codigo]
        if set(map(int, serie["Dados"])) != set(anos):
            raise ValueError(f"A série {codigo} não contém todos os anos esperados.")
        for ano in anos:
            for registo in serie["Dados"][str(ano)]:
                geocod = registo["geocod"]
                dtmn = geocod[-4:]
                alcanca = dtmn.isdecimal() and (
                    dtmn in continente or dtmn[:2] in CODIGOS_ILHAS
                )
                if (
                    len(geocod) == 7
                    and alcanca
                    and registo["dim_3"] == registo["dim_4"] == "T"
                ):
                    nome = continente.get(dtmn, registo["geodsg"])
                    linhas.append(
                        (
                            dtmn,
                            nome,
                            ano,
                            int(registo["valor"]),
                            codigo,
                            serie["DataUltimoAtualizacao"],
                        )
                    )
    tabela = pd.DataFrame(
        linhas,
        columns=["DTMN", "Municipio", "Ano", "Residentes", "Indicador", "Atualização"],
    )
    anos_esperados = {a for anos in SERIES.values() for a in anos}
    if (
        set(tabela.Ano) != anos_esperados
        or tabela.duplicated(["DTMN", "Ano"]).any()
        or not tabela.groupby("Ano").size().eq(len(continente) + 30).all()
        or not tabela.Residentes.gt(0).all()
    ):
        raise ValueError("A extração municipal tem lacunas ou duplicações.")
    return tabela.sort_values(["DTMN", "Ano"])


def extrato_grelha(raster, limites):
    """Conserva as células povoadas que cobrem os concelhos pedidos e a sua margem."""
    import rasterio
    from rasterio.windows import Window

    cidades = limites.to_crs(CRS_GRELHA)
    tabelas = []
    with rasterio.open(raster) as origem:
        if origem.crs.to_epsg() != CRS_GRELHA or origem.res != (
            LADO_CELULA,
            LADO_CELULA,
        ):
            raise ValueError("A grelha deve estar em EPSG:3035, com células de 100 m.")
        for contorno in cidades.geometry:
            janela = origem.window(*contorno.buffer(1200).bounds)
            c0, l0 = math.floor(janela.col_off), math.floor(janela.row_off)
            c1, l1 = math.ceil(janela.col_off + janela.width), math.ceil(
                janela.row_off + janela.height
            )
            residentes = origem.read(
                1, window=Window(c0, l0, c1 - c0, l1 - l0), masked=True
            ).filled(0)
            linhas, colunas = np.nonzero(residentes > 0)
            leste, norte = origem.transform * (colunas + c0, linhas + l0 + 1)
            tabelas.append(
                pd.DataFrame(
                    {
                        "E": leste.astype(int),
                        "N": norte.astype(int),
                        "Residentes": residentes[linhas, colunas],
                    }
                )
            )
    return (
        pd.concat(tabelas, ignore_index=True)
        .drop_duplicates(["E", "N"])
        .sort_values(["E", "N"])
    )


def main():
    ag = argparse.ArgumentParser(description=__doc__)
    ag.add_argument(
        "--limites",
        type=Path,
        required=True,
        help="GeoPackage dos municípios da CAOP2025.",
    )
    ag.add_argument(
        "--raster",
        type=Path,
        required=True,
        help="GeoTIFF da grelha do JRC/Eurostat, revisão 07/2026.",
    )
    ag.add_argument(
        "--concelhos",
        nargs="+",
        required=True,
        help="Códigos DTMN dos concelhos da análise espacial.",
    )
    ag.add_argument(
        "--saida", type=Path, default=Path(__file__).resolve().parents[2] / "dados/ine"
    )
    ag.add_argument(
        "--series-json",
        type=Path,
        nargs=2,
        help="Respostas guardadas da API do INE, com os anos usados.",
    )
    args = ag.parse_args()
    limites = gpd.read_file(args.limites)
    series = (
        [json.loads(p.read_bytes())[0] for p in args.series_json]
        if args.series_json
        else [le_serie(i, anos) for i, anos in SERIES.items()]
    )
    municipal = extrato_municipal(series, limites)
    limites_locais = limites[limites.dtmn.isin(args.concelhos)]
    if set(limites_locais.dtmn) != set(args.concelhos):
        raise ValueError("Há códigos de concelho que não constam da CAOP.")
    local = extrato_grelha(args.raster, limites_locais)
    args.saida.mkdir(parents=True, exist_ok=True)
    municipal.to_csv(args.saida / "populacao_municipal_ine.csv", index=False)
    local.to_csv(args.saida / "populacao_100m_jrc.csv", index=False)
    print(
        f"{len(municipal)} estimativas municipais e {len(local)} células censitárias."
    )


if __name__ == "__main__":
    main()
