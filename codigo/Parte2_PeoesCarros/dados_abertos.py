"""dados_abertos.py: descarrega os dados públicos usados no relatório (além do OpenStreetMap, que vem do osm_extrai.py)
e grava-os em dados/cartografia_base/. Corre-se uma vez, antes do relatório; os resultados podem mudar se as entidades
atualizarem os dados.
  1. Eurostat, road_eqs_carage: automóveis ligeiros de passageiros por idade, Portugal (pergunta 2)
  2. CAOP2025 (Direção-Geral do Território): limites dos 278 municípios do Continente, para saber em que concelho fica
     cada passadeira (pergunta 1). «Informação geográfica cedida pela Direção-Geral do Território», licença CC-BY 4.0

Uso, na pasta do relatório:   python dados_abertos.py   (ou python dados_abertos.py outra_pasta)
"""

import datetime
import itertools
import json
import os
import sys
import urllib.request

import geopandas as gpd
import pandas as pd

PASTA = sys.argv[1] if len(sys.argv) > 1 else "../../dados/cartografia_base"
URL_EU = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/road_eqs_carage?format=JSON&geo=PT&unit=NR&lang=EN"
URL_CAOP = "https://ogcapi.dgterritorio.gov.pt/collections/municipios/items?f=json&limit=100&offset="


def le_json(url):
    with urllib.request.urlopen(url, timeout=300) as resposta:
        return json.load(resposta)


os.makedirs(PASTA, exist_ok=True)

# 1. Eurostat (API de disseminação, formato JSON-stat): os valores vêm numa lista com a posição de cada combinação das
# dimensões, em que a última dimensão varia mais depressa
j = le_json(URL_EU)
categorias = [
    sorted(
        j["dimension"][d]["category"]["index"],
        key=j["dimension"][d]["category"]["index"].get,
    )
    for d in j["id"]
]
grelha = pd.DataFrame(list(itertools.product(*categorias)), columns=j["id"])
grelha["valor"] = (
    pd.Series({int(k): v for k, v in j["value"].items()})
    .reindex(range(len(grelha)))
    .to_numpy()
)
idades = categorias[j["id"].index("age")]
eu = (
    grelha.pivot(index="time", columns="age", values="valor")[idades]
    .reset_index()
    .sort_values("time")
)
eu.columns.name = None
eu[idades] = eu[idades].astype("Int64")
eu.to_csv(os.path.join(PASTA, "eurostat_road_eqs_carage_PT.csv"), index=False)
print(
    "Eurostat:",
    j["label"],
    "| atualizado:",
    j["updated"],
    "| anos:",
    eu.time.min(),
    "a",
    eu.time.max(),
)
print(eu.to_string(index=False))

# 2. CAOP2025, municípios (OGC API Features da DGT, em GeoJSON; o servidor devolve 100 de cada vez, por isso pede-se por
# páginas)
paginas = [
    gpd.GeoDataFrame.from_features(le_json(URL_CAOP + str(o))["features"], crs=4326)
    for o in (0, 100, 200)
]
caop = pd.concat(paginas, ignore_index=True)
assert len(caop) == 278 and not caop.dtmn.duplicated().any()
# contornos válidos, no sistema PT-TM06/ETRS89 e simplificados com uma tolerância de 5 m, para o ficheiro ficar pequeno
caop = gpd.GeoDataFrame(
    caop[["dtmn", "municipio", "distrito_ilha"]],
    geometry=caop.geometry.make_valid(),
    crs=4326,
).to_crs(3763)
caop["geometry"] = caop.geometry.simplify(5, preserve_topology=True)
caop.to_file(os.path.join(PASTA, "caop2025_municipios.gpkg"), driver="GPKG")
print("CAOP2025: municípios", len(caop), "| distritos", caop.distrito_ilha.nunique())

hoje = datetime.date.today().isoformat()
with open(os.path.join(PASTA, "fontes_dados_abertos.txt"), "w", encoding="utf-8") as f:
    f.write(f"Eurostat road_eqs_carage: {URL_EU} | descarregado a {hoje}\n")
    f.write(
        f"CAOP2025 municípios (DGT): {URL_CAOP.removesuffix('&offset=')} (três páginas) | descarregado a {hoje}\n"
    )
