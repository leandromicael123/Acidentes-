"""Extratos anuais OSM, ligação retrospetiva e densidade em rede."""

import argparse
from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd
from pyproj import Transformer
from scipy.spatial import cKDTree
from shapely import LineString, STRtree, points

CRS_METROS = 3763
PROJECAO = Transformer.from_crs(4326, CRS_METROS, always_xy=True)
JANELAS = {
    "Lisboa": (-9.213, 38.689, -9.074, 38.793),
    "Porto": (-8.686, 41.128, -8.557, 41.187),
}
VIAS = {
    "motorway",
    "trunk",
    "primary",
    "secondary",
    "tertiary",
    "unclassified",
    "residential",
    "living_street",
    "service",
    "road",
    "motorway_link",
    "trunk_link",
    "primary_link",
    "secondary_link",
    "tertiary_link",
}


def metros(lon, lat):
    return np.column_stack(PROJECAO.transform(np.asarray(lon), np.asarray(lat)))


def extrai_pbf(pbf, ano, pasta, *, vias=False):
    """Escreve apenas cartografia pública. A data do PBF fica no catálogo de origem."""
    import osmium

    pbf = Path(pbf)
    with osmium.io.Reader(str(pbf)) as reader:
        data = reader.header().get("osmosis_replication_timestamp", "")
    filtro = osmium.filter.TagFilter(("highway", "crossing"))
    proc = osmium.FileProcessor(str(pbf), osmium.osm.NODE).with_filter(filtro)
    cruza = [
        (n.id, n.location.lon, n.location.lat)
        for n in proc
        if n.tags.get("crossing") not in {"unmarked", "informal", "no"}
        and n.tags.get("crossing:markings") != "no"
    ]
    t = pd.DataFrame(cruza, columns=["id", "lon", "lat"])
    assert len(t) and t.id.is_unique, pbf.name
    t.to_parquet(pasta / f"travessias_{ano}.parquet", index=False)
    print(ano, data, len(t), flush=True)
    if vias:
        # Conservar IDs de nós mantém a topologia em passagens desniveladas.
        linhas = []
        proc = (
            osmium.FileProcessor(str(pbf))
            .with_locations("flex_mem")
            .with_filter(osmium.filter.KeyFilter("highway"))
        )
        for w in proc:
            if not w.is_way() or w.tags.get("highway") not in VIAS or len(w.nodes) < 2:
                continue
            n = [(v.ref, v.lon, v.lat) for v in w.nodes if v.location.valid()]
            if len(n) < 2:
                continue
            nome = w.tags.get("name", "")
            for cidade, (a, b, c, d) in JANELAS.items():
                if not any(a <= x <= c and b <= y <= d for _, x, y in n):
                    continue
                for (u, x1, y1), (v, x2, y2) in zip(n, n[1:]):
                    if (a <= x1 <= c and b <= y1 <= d) or (
                        a <= x2 <= c and b <= y2 <= d
                    ):
                        linhas.append((cidade, u, v, x1, y1, x2, y2, nome))
        r = pd.DataFrame(
            linhas, columns=["Cidade", "U", "V", "lon0", "lat0", "lon1", "lat1", "Via"]
        )
        r.to_parquet(pasta / "vias_2024.parquet", index=False)
        print(
            "Segmentos na rede de 2024", r.Cidade.value_counts().to_dict(), flush=True
        )
    return data


def testa_anos(ac, pasta):
    """Compara os mesmos pontos na cartografia de cada ano e na cartografia vigente."""
    tab = []
    for ano, a in ac.groupby("Ano", sort=True):
        arq = pasta / f"travessias_{ano}.parquet"
        if not arq.exists():
            continue
        cruz = pd.read_parquet(arq)
        pontos = a[["X", "Y"]].to_numpy()
        dist = cKDTree(metros(cruz.lon, cruz.lat)).query(pontos)[0]
        atual = a.d_pas.to_numpy()
        tab.append(
            (
                ano,
                len(a),
                len(cruz),
                int((dist <= 20).sum()),
                int((atual <= 20).sum()),
                int(((dist <= 20) != (atual <= 20)).sum()),
            )
        )
    return pd.DataFrame(
        tab,
        columns=[
            "Ano",
            "Acidentes",
            "Nós históricos",
            "Histórico até 20 m",
            "Atual até 20 m",
            "Alteram ligação",
        ],
    )


def cruza_locais(prioridades, ac, pasta, raio=100):
    linhas = []
    for ano in (2023, 2024):
        s = pd.read_parquet(pasta / f"travessias_{ano}.parquet")
        coords = metros(s.lon, s.lat)
        tree = cKDTree(coords)
        a = ac[ac.Ano.eq(ano)]
        pts = a[["X", "Y"]].to_numpy()
        for p in prioridades.itertuples():
            x = np.array([p.X, p.Y])
            dentro = np.linalg.norm(pts - x, axis=1) <= raio
            d, _ = tree.query(pts[dentro])
            linhas.append(
                (
                    p.via_nome,
                    ano,
                    len(tree.query_ball_point(x, raio)),
                    int(dentro.sum()),
                    int((d <= 20).sum()),
                    int(a.loc[dentro, "d_pas"].le(20).sum()),
                )
            )
    return pd.DataFrame(
        linhas,
        columns=[
            "Via",
            "Ano",
            "Travessias na envolvente",
            "Acidentes",
            "Perto no mapa anual",
            "Perto no mapa atual",
        ],
    )


def reconcilia_referencias(prioridades, envolvente, mapas_anuais, nos_historicos):
    """Distingue grupo atribuído, envolvente e história do nó de referência.

    Um nó atual sem versão histórica compatível não prova a ausência física
    da passadeira. Contagens num raio e contagens atribuídas ao grupo também
    têm denominadores diferentes. Os dois recortes ficam explícitos na saída.
    """
    linhas = []
    for local, ponto in prioridades.iterrows():
        env = envolvente.loc[local]
        historia = nos_historicos.loc[nos_historicos.Local.eq(local)]
        estados = historia.set_index("Data de referência")["Compatível"]
        anual = mapas_anuais.loc[mapas_anuais.Via.eq(ponto.via_nome)].set_index("Ano")
        if len(historia) != 2 or set(anual.index) != {2023, 2024}:
            raise ValueError(f"Histórico incompleto para {ponto.via_nome}")
        linha = {
            "local": int(local), "via": ponto.via_nome,
            "municipio": ponto.Municipio, "no_referencia": str(ponto.id),
            "acidentes_grupo_2023_2024": int(ponto.Recentes),
            "grupo_ate_15_m_mapa_atual": int(ponto.Ate_15m),
            "acidentes_envolvente_100_m": int(env.Acidentes_100m),
            "envolvente_a_mais_de_20_m_mapa_atual": int(
                env.Acidentes_sem_passadeira_100m
            ),
            "no_compativel_fim_2023": bool(estados.loc["2023-12-31"]),
            "no_compativel_fim_2024": bool(estados.loc["2024-12-31"]),
        }
        for ano in (2023, 2024):
            linha[f"nos_100_m_janeiro_{ano}"] = int(
                anual.loc[ano, "Travessias na envolvente"]
            )
            linha[f"acidentes_20_m_mapa_janeiro_{ano}"] = int(
                anual.loc[ano, "Perto no mapa anual"]
            )
        linha["validacao_necessaria"] = (
            "Confirmar a posição histórica da travessia antes de a associar aos acidentes"
            if not (linha["no_compativel_fim_2023"] and linha["no_compativel_fim_2024"])
            else "Confirmar configuração e posição à data de cada acidente"
        )
        linha["decisao_suportada"] = "Inspeção do local; obra ainda não determinada"
        linhas.append(linha)
    return pd.DataFrame(linhas)


def segmentos(rede, passo=35):
    """Subdivide os troços para que cada ponto de avaliação represente cerca de 35 m."""
    a = metros(rede.lon0, rede.lat0)
    b = metros(rede.lon1, rede.lat1)
    graph = nx.Graph()
    linhas, pos, comprimento, nomes, nos = [], [], [], [], []
    for i, (row, x, y) in enumerate(zip(rede.itertuples(), a, b)):
        d = np.linalg.norm(y - x)
        if d < 0.1:
            continue
        k = int(np.ceil(d / passo))
        prev = row.U
        for j in range(k):
            prox = (i, j, "limite") if j < k - 1 else row.V
            centro = (i, j, "centro")
            p, q = x + (y - x) * (j / k), x + (y - x) * ((j + 1) / k)
            graph.add_edge(prev, centro, weight=d / (2 * k))
            graph.add_edge(centro, prox, weight=d / (2 * k))
            linhas.append(LineString((p, q)))
            pos.append((p + q) / 2)
            nomes.append(row.Via)
            comprimento.append(d / k)
            nos.append(centro)
            prev = prox
    return (
        graph,
        np.array(linhas, dtype=object),
        np.array(pos),
        np.array(comprimento),
        np.array(nomes),
        nos,
    )


def atribui_segmento(linhas, xy, limiar=20):
    s = STRtree(linhas)
    ix, d = s.query_nearest(
        points(xy), max_distance=limiar, return_distance=True, all_matches=False
    )
    return ix[0], ix[1], d


def densidade_em_rede(graph, nos, comprimentos, conta, largura):
    """Núcleo triangular, normalizado para a carga total contar cada acidente uma vez."""
    indice = {n: i for i, n in enumerate(nos)}
    out = np.zeros(len(nos))
    for i in np.flatnonzero(conta):
        dist = nx.single_source_dijkstra_path_length(graph, nos[i], cutoff=largura)
        s = np.fromiter((indice[n] for n in dist if n in indice), dtype=int)
        k = np.array([1 - dist[nos[j]] / largura for j in s])
        out[s] += conta[i] * k / (k @ comprimentos[s])
    assert np.isclose(out @ comprimentos, conta.sum())
    return out * 1000


def moran_em_grelha(centros, comprimentos, contagem, grelha=200, repeticoes=999):
    """Nulo condicional à extensão da rede de cada célula de 200 m."""
    celulas, ids = np.unique(
        (centros // grelha).astype(int), axis=0, return_inverse=True
    )
    l = np.bincount(ids, weights=comprimentos)
    n = np.bincount(ids, weights=contagem)
    prob = l / l.sum()
    media = n.sum() * prob
    mapa = {tuple(c): i for i, c in enumerate(celulas)}
    pares = [
        (i, mapa[(x + dx, y + dy)])
        for i, (x, y) in enumerate(celulas)
        for dx, dy in [(1, 0), (0, 1)]
        if (x + dx, y + dy) in mapa
    ]
    i, j = np.asarray(pares).T

    def indice(v):
        z = (np.atleast_2d(v) - media) / np.sqrt(media)
        z -= z.mean(axis=1, keepdims=True)
        return (len(l) / len(i)) * (z[:, i] * z[:, j]).sum(axis=1) / (z * z).sum(axis=1)

    obs = indice(n)[0]
    sim = indice(
        np.random.default_rng(2024).multinomial(int(n.sum()), prob, size=repeticoes)
    )
    return obs, (1 + (sim >= obs).sum()) / (1 + repeticoes), len(celulas)


def avalia_rede(ac, pasta):
    rede = pd.read_parquet(pasta / "vias_2024.parquet")
    resultados, dados_figura = [], {}
    for cidade, dados in rede.groupby("Cidade", sort=False):
        graph, linhas, centro, dist, vias, ids = segmentos(dados)
        d = ac[ac.Ano.eq(2024) & ac.Municipio.eq(cidade)]
        _, seg, _ = atribui_segmento(linhas, d[["X", "Y"]].to_numpy())
        n = np.bincount(seg, minlength=len(linhas))
        assert n.sum() > 0
        i, p, k = moran_em_grelha(centro, dist, n)
        from exportacao_analise import regista_teste

        regista_teste(
            "I de Moran, simulação unilateral",
            i,
            p,
            familia="moran_cidades",
            contraste=cidade,
            n=k,
            replicas=999,
            hipotese_nula="Acidentes distribuídos em proporção ao comprimento da rede",
        )
        dens = {h: densidade_em_rede(graph, ids, dist, n, h) for h in (75, 150, 300)}
        resultados.append(
            (
                cidade,
                len(d),
                int(n.sum()),
                k,
                i,
                p,
                *(vias[np.argmax(dens[h])] or "Sem nome" for h in (75, 150, 300)),
            )
        )
        dados_figura[cidade] = linhas, dens[150]
    cols = [
        "Concelho",
        "Acidentes com ponto",
        "Projetados",
        "Células",
        "I de Moran",
        "p",
        "Pico a 75 m",
        "Pico a 150 m",
        "Pico a 300 m",
    ]
    return pd.DataFrame(resultados, columns=cols), dados_figura


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pbf", type=Path)
    parser.add_argument("ano", type=int)
    parser.add_argument("pasta", type=Path)
    parser.add_argument("--vias", action="store_true")
    a = parser.parse_args()
    a.pasta.mkdir(parents=True, exist_ok=True)
    extrai_pbf(a.pbf, a.ano, a.pasta, vias=a.vias)


if __name__ == "__main__":
    main()
