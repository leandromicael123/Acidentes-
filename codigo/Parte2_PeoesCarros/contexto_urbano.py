"""Cruzamentos de horários, meteorologia e ângulo solar com a rede de 2024."""

import datetime as dt
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from pyproj import Geod
from shapely import linestrings

from rede_historica import atribui_segmento, metros

LOCAIS = [
    ("Lisboa", "Avenida Dom João II", 38.76774, -9.09771),
    ("Lisboa", "Rua Morais Soares", 38.73340, -9.13322),
    ("Lisboa", "Estrada de Benfica", 38.75027, -9.19625),
    ("Lisboa", "Avenida das Forças Armadas", 38.74798, -9.15012),
    ("Porto", "Rua de Júlio Dinis", 41.15572, -8.62750),
    ("Porto", "Alameda Professor Hernâni Monteiro", 41.18288, -8.60038),
    ("Porto", "Rua do Amial", 41.17777, -8.61409),
]
FEEDS = [
    ("Porto", "STCP", "STCP_2024.zip", dt.date(2024, 10, 15)),
    ("Lisboa", "Carris", "Carris.zip", dt.date(2026, 12, 1)),
    (
        "Lisboa",
        "Carris Metropolitana",
        "Carris_Metropolitana.zip",
        dt.date(2026, 12, 1),
    ),
]


def gtfs(pasta):
    saida = []
    for cidade, operador, nome, dia in FEEDS:
        data = int(dia.strftime("%Y%m%d"))
        with ZipFile(pasta / nome) as z:

            def csv(nome, **kw):
                with z.open(nome + ".txt") as f:
                    return pd.read_csv(f, **kw)

            servicos = set()
            if "calendar.txt" in z.namelist():
                cal = csv("calendar", dtype={"service_id": str})
                coluna = (
                    "monday",
                    "tuesday",
                    "wednesday",
                    "thursday",
                    "friday",
                    "saturday",
                    "sunday",
                )[dia.weekday()]
                servicos.update(
                    cal.loc[
                        cal[coluna].eq(1)
                        & cal.start_date.le(data)
                        & cal.end_date.ge(data),
                        "service_id",
                    ]
                )
            if "calendar_dates.txt" in z.namelist():
                e = csv("calendar_dates", dtype={"service_id": str})
                servicos.update(
                    e.loc[e.date.eq(data) & e.exception_type.eq(1), "service_id"]
                )
                servicos.difference_update(
                    e.loc[e.date.eq(data) & e.exception_type.eq(2), "service_id"]
                )
            viagens = csv("trips", usecols=["service_id", "trip_id"], dtype=str)
            ids = set(viagens.loc[viagens.service_id.isin(servicos), "trip_id"])
            assert ids, (nome, dia)
            p = csv(
                "stops",
                usecols=["stop_id", "stop_lat", "stop_lon"],
                dtype={"stop_id": str},
            ).dropna()
            xy = metros(p.stop_lon, p.stop_lat)
            selecoes = {}
            for c, via, lat, lon in LOCAIS:
                if c != cidade:
                    continue
                ds = np.linalg.norm(xy - metros([lon], [lat]), axis=1)
                for r in (100, 250):
                    selecoes[via, r] = set(p.loc[ds <= r, "stop_id"])
            perto = set().union(*selecoes.values())
            linhas = []
            with z.open("stop_times.txt") as f:
                for bloco in pd.read_csv(
                    f, usecols=["stop_id", "trip_id"], dtype=str, chunksize=500_000
                ):
                    linhas.append(
                        bloco[bloco.stop_id.isin(perto) & bloco.trip_id.isin(ids)]
                    )
            passagens = pd.concat(linhas, ignore_index=True)
            for (via, r), stops in selecoes.items():
                ps = passagens[passagens.stop_id.isin(stops)]
                saida.append(
                    (
                        cidade,
                        via,
                        operador,
                        dia.isoformat(),
                        r,
                        ps.stop_id.nunique(),
                        ps.trip_id.nunique(),
                        len(ps),
                    )
                )
    return pd.DataFrame(
        saida,
        columns=[
            "Concelho",
            "Via",
            "Operador",
            "Data",
            "Raio (m)",
            "Paragens com serviço",
            "Viagens distintas",
            "Paragens programadas de veículos",
        ],
    )


def poder_compra(pasta):
    with (pasta / "ine-0008614.txt").open(encoding="utf-8-sig") as f:
        d = pd.DataFrame(json.load(f)[0]["Dados"]["2021"])
    d = d.loc[d.geocod.str.len().eq(7), ["geocod", "geodsg", "valor"]].copy()
    d["DTMN"] = d.geocod.str[-4:]
    d["Índice"] = pd.to_numeric(d.valor, errors="coerce")
    assert len(d) == 308 and d.DTMN.is_unique
    return d[["DTMN", "geodsg", "Índice"]].rename(columns={"geodsg": "Concelho"})


def sol(ac, pasta):
    """Eixo bidirecional e sol de baixa altura, com sol aparente em hora local."""
    from pvlib.solarposition import get_solarposition

    rede = pd.read_parquet(pasta / "vias_2024.parquet")
    g = Geod(ellps="WGS84")
    tab = []
    for cidade, a in ac[ac.Ano.eq(2024)].groupby("Municipio"):
        r = rede[rede.Cidade.eq(cidade)]
        if r.empty:
            continue
        coords = np.stack((metros(r.lon0, r.lat0), metros(r.lon1, r.lat1)), axis=1)
        ix, troco, _ = atribui_segmento(linestrings(coords), a[["X", "Y"]].to_numpy())
        d = a.iloc[ix].copy().reset_index(drop=True)
        s = r.iloc[troco]
        d["Eixo"], _, _ = g.inv(s.lon0, s.lat0, s.lon1, s.lat1)
        d["Local"] = pd.to_datetime(
            d.Data, errors="coerce"
        ).dt.normalize() + pd.to_timedelta(d.Hora_min, unit="min")
        d["Local"] = d.Local.dt.tz_localize(
            "Europe/Lisbon", ambiguous="NaT", nonexistent="NaT"
        )
        d = d[d.Local.notna() & d.Hora_min.between(0, 1439)].copy()
        p = get_solarposition(
            pd.DatetimeIndex(d.Local),
            d.lat.to_numpy(),
            d.lon.to_numpy(),
            method="nrel_numpy",
        )
        elevacao = p.apparent_elevation.to_numpy()
        erro = np.abs((p.azimuth.to_numpy() - d.Eixo.to_numpy() + 90) % 180 - 90)
        d["Sol baixo"] = (elevacao > 0) & (elevacao <= 10)
        d["Sol alinhado"] = d["Sol baixo"] & (erro <= 20)
        d["Hora exata"] = (d.Hora_min // 60).astype(int)
        d["Janela"] = np.where(
            d["Hora exata"].eq(8),
            "08:00–08:59",
            np.where(d["Hora exata"].eq(18), "18:00–18:59", "Outras horas"),
        )
        a2 = (
            d.groupby("Janela")
            .agg(
                Acidentes=("Janela", "size"),
                Baixo=("Sol baixo", "sum"),
                Alinhado=("Sol alinhado", "sum"),
            )
            .reset_index()
        )
        a2.insert(0, "Concelho", cidade)
        tab.append(a2)
    return pd.concat(tab, ignore_index=True)


def analisa_chuva(ac, pasta):
    from exportacao_analise import regista_modelo

    tempo = pd.read_csv(pasta / "precipitacao_2024.csv", parse_dates=["Data"])
    dias = ac.loc[ac.Ano.eq(2024), ["Data", "Municipio"]].copy()
    dias["Data"] = pd.to_datetime(dias.Data, errors="coerce").dt.normalize()
    casos = dias.groupby(["Municipio", "Data"]).size().rename("Casos").reset_index()
    d = tempo.merge(casos, on=["Municipio", "Data"], how="left", validate="1:1")
    d["Casos"] = d.Casos.fillna(0)
    d["Mes"] = d.Data.dt.month
    d["Dia"] = d.Data.dt.weekday
    d["Chuva"] = (d.mm.ge(1)).astype(int)
    res = smf.glm(
        "Casos ~ Chuva + C(Municipio) + C(Mes) + C(Dia)",
        data=d,
        family=sm.families.Poisson(),
    ).fit(cov_type="HC0")
    regista_modelo(res, "Poisson por dia", medida="Razão de contagens")
    i, s = np.exp(res.conf_int().loc["Chuva"])
    observados = (
        d.groupby(["Municipio", "Chuva"])
        .agg(Dias=("Data", "size"), Acidentes=("Casos", "sum"))
        .reset_index()
    )
    return observados, dict(
        rr=np.exp(res.params.Chuva), inferior=i, superior=s, dias=len(d)
    )


def chuva_horaria(ac, pasta):
    tempo = pd.read_parquet(pasta / "precipitacao_horaria_2024.parquet")
    d = ac.loc[ac.Ano.eq(2024), ["Municipio", "Momento"]].copy()
    d["Momento"] = d.Momento.dt.tz_localize(
        "Europe/Lisbon", ambiguous="NaT", nonexistent="NaT"
    )
    d["Inicio"] = d.Momento.dt.tz_convert("UTC").dt.floor("h")
    n = d.groupby(["Municipio", "Inicio"]).size().rename("Casos").reset_index()
    h = tempo.merge(n, on=["Municipio", "Inicio"], how="left", validate="1:1").dropna(
        subset=["mm"]
    )
    h["Casos"] = h.Casos.fillna(0)
    local = h.Inicio.dt.tz_convert("Europe/Lisbon")
    h["Data"], h["Mes"], h["Dia"], h["Hora"] = (
        local.dt.date,
        local.dt.month,
        local.dt.weekday,
        local.dt.hour,
    )
    h["Chuva"] = (h.mm >= 0.1).astype(int)
    grupos = h.groupby(["Municipio", "Data"]).ngroup()
    modelo = smf.glm(
        "Casos ~ Chuva + C(Municipio) + C(Mes) + C(Dia) + C(Hora)",
        data=h,
        family=sm.families.Poisson(),
    )
    res = modelo.fit(cov_type="cluster", cov_kwds={"groups": grupos})
    from exportacao_analise import regista_modelo

    regista_modelo(res, "Poisson por hora", medida="Razão de contagens")
    a, b = np.exp(res.conf_int().loc["Chuva"])
    return dict(
        rr=np.exp(res.params.Chuva),
        inferior=a,
        superior=b,
        horas=len(h),
        horas_com_chuva=int(h.Chuva.sum()),
        casos=int(h.Casos.sum()),
        casos_com_chuva=int(h.loc[h.Chuva.eq(1), "Casos"].sum()),
    )


def demografia_fina(ac, pasta):
    """Compara concentração de casos e residentes pela composição etária local."""
    import geopandas as gpd

    bgri = gpd.read_parquet(pasta / "bgri2021_sintra.parquet").reset_index(drop=True)
    d = ac.loc[ac.Ano.ge(2023) & ac.Municipio.eq("Sintra"), ["X", "Y"]]
    d = gpd.GeoDataFrame(d, geometry=gpd.points_from_xy(d.X, d.Y), crs=3763)
    i, j = bgri.sindex.query(d.geometry, predicate="within")
    assert pd.Index(i).is_unique
    bgri["Casos"] = np.bincount(j, minlength=len(bgri))
    bgri["Parcela"] = 100 * bgri.Idosos.div(
        bgri.Residentes.where(bgri.Residentes.gt(0))
    )
    bgri["Grupo"] = pd.cut(
        bgri.Parcela,
        [-1, 15, 25, 100],
        labels=["Até 15%", "Mais de 15% até 25%", "Mais de 25%"],
    ).astype(object)
    bgri["Grupo"] = bgri.Grupo.fillna("Sem residentes")
    resumo = (
        bgri.groupby("Grupo")
        .agg(
            Residentes=("Residentes", "sum"),
            Idosos=("Idosos", "sum"),
            Acidentes=("Casos", "sum"),
            Subsecções=("Casos", "size"),
        )
        .reset_index()
    )
    resumo["Por 10 mil residentes"] = 10_000 * resumo.Acidentes.div(
        resumo.Residentes.where(resumo.Residentes.gt(0))
    )
    return resumo, dict(acidentes=len(d), atribuidos=len(i))


def contadores_lisboa(pasta):
    """Calcula a média por dia UTC completo e a distância ao contador mais próximo."""
    sentidos = ["SMO_FROMTO_TOTAL", "SMO_TOFROM_TOTAL"]
    colunas = ["DTM_UTC", "COD_SENSOR", "LOCAL", "LATITUDE", "LONGITUDE", *sentidos]
    d = pd.read_csv(pasta / "trafegoall.csv", usecols=colunas)
    d["Hora UTC"] = pd.to_datetime(d.DTM_UTC, utc=True)
    assert not d.duplicated(["COD_SENSOR", "Hora UTC"]).any()
    d = d[d["Hora UTC"].dt.year.eq(2023)].copy()
    d["Total"] = d[sentidos].sum(axis=1).where(d[sentidos].ge(0).all(axis=1))
    d["Dia UTC"] = d["Hora UTC"].dt.normalize()
    locais = d[["COD_SENSOR", "LOCAL", "LATITUDE", "LONGITUDE"]].drop_duplicates()
    assert locais.COD_SENSOR.is_unique
    completos = d.groupby(["COD_SENSOR", "Dia UTC"]).Total.agg(["count", "sum"])
    m = (
        completos.loc[completos["count"].eq(24)]
        .groupby("COD_SENSOR")["sum"]
        .agg(["size", "mean"])
    )
    locais = locais.merge(m, left_on="COD_SENSOR", right_index=True, validate="1:1")
    xy = metros(locais.LONGITUDE, locais.LATITUDE)
    linhas = []
    for cidade, via, lat, lon in LOCAIS:
        if cidade != "Lisboa":
            continue
        dist = np.linalg.norm(xy - metros([lon], [lat]), axis=1)
        i = dist.argmin()
        p = locais.iloc[i]
        linhas.append(
            (via, p.LOCAL, p.COD_SENSOR, int(round(dist[i])), p["size"], p["mean"])
        )
    return pd.DataFrame(
        linhas,
        columns=[
            "Via",
            "Contador mais próximo",
            "Código",
            "Distância (m)",
            "Dias completos em 2023",
            "Veículos por dia completo",
        ],
    )


def main():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fontes", type=Path)
    parser.add_argument("saida", type=Path)
    args = parser.parse_args()
    args.saida.mkdir(parents=True, exist_ok=True)
    for func, nome in (
        (gtfs, "servico_gtfs.csv"),
        (poder_compra, "poder_compra_ine.csv"),
    ):
        d = func(args.fontes)
        d.to_csv(args.saida / nome, index=False)
        print(
            d.to_string(index=False) if func is gtfs else f"{len(d)} municípios",
            flush=True,
        )


if __name__ == "__main__":
    main()
