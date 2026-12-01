"""Sensibilidade espacial da atribuição a passadeiras e verificação cartográfica."""

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from metodos import em_metros

DISTANCIAS_LIGACAO = (10, 20, 50, 100, 1000)
RAIOS_POPULACAO = (10, 20, 50, 100, 500, 1000)


def compara_distancias(acidentes, peoes, inventario, mapa, nomes, ruas, palavras_rua):
    """Mantém os concelhos e o inventário fixos e usa oito deslocações de controlo."""
    casos = acidentes[acidentes.Ano.isin([2023, 2024])].copy()
    peao_na_passadeira = peoes[
        peoes.Accao_g.eq("Na passadeira") & peoes.Ano.isin([2023, 2024])
    ]
    declarado = casos["Id.Acidente"].isin(peao_na_passadeira["Id.Acidente"])
    xy = casos[["X", "Y"]].to_numpy()
    angulos = np.deg2rad(np.arange(0, 360, 45))
    vetores = 150 * np.column_stack([np.cos(angulos), np.sin(angulos)])
    arvore = cKDTree(inventario[["X", "Y"]].to_numpy())
    dist_controle, _ = arvore.query(xy[None, :, :] + vetores[:, None, :])

    ids_mapa = mapa.set_index("g")
    mesmo_concelho = casos.Concelho.map(nomes).eq(casos.pas.map(ids_mapa.Municipio))
    casos["Local"] = casos.pas.map(ids_mapa.Local)
    nomes_real = palavras_rua(casos["Id.Acidente"].map(ruas))
    nomes_mapa = palavras_rua(casos.pas.map(ids_mapa.via_nome))
    comparavel = np.asarray([bool(a and b) for a, b in zip(nomes_real, nomes_mapa)])
    coincide = np.asarray(
        [bool(a and b and (a <= b or b <= a)) for a, b in zip(nomes_real, nomes_mapa)]
    )
    linhas, ligacoes = [], []
    for r in DISTANCIAS_LIGACAO:
        perto = casos.d_pas.le(r)
        ligados = perto & mesmo_concelho
        comparados = ligados & comparavel
        proximidade_deslocada = 100 * (dist_controle <= r).mean(axis=1)
        linhas.append(
            {
                "Limiar (m)": r,
                "Acidentes no universo": len(casos),
                "Próximos": int(perto.sum()),
                "Próximos (%)": 100 * perto.mean(),
                "Pontos deslocados (%)": proximidade_deslocada.mean(),
                "Deslocados mín. (%)": proximidade_deslocada.min(),
                "Deslocados máx. (%)": proximidade_deslocada.max(),
                "Registados na passadeira": int(declarado.sum()),
                "Na passadeira, próximos (%)": 100 * perto[declarado].mean(),
                "Mesmo concelho": int(ligados.sum()),
                "Com duas ruas identificáveis": int(comparados.sum()),
                "Rua concordante (%)": (
                    100 * coincide[comparados].mean() if comparados.any() else np.nan
                ),
            }
        )
        ligacoes.append(casos.loc[ligados].groupby("Local").size().rename(r))
    contagens_locais = pd.concat(ligacoes, axis=1).fillna(0).astype(int)
    return pd.DataFrame(linhas).set_index("Limiar (m)"), contagens_locais


def resume_raios(taxas):
    """Expõe a instabilidade dos denominadores, mesmo quando o valor da taxa é calculável."""
    linhas = []
    for raio, t in taxas.groupby("Raio (m)"):
        v = t[t.Evidência.eq("Verificado")]
        linhas.append(
            {
                "Raio (m)": raio,
                "Grupos": len(t),
                "Sem residentes estimados": int(t["Residentes em 2021"].le(0).sum()),
                "Com menos de 10 residentes": int(t["Residentes em 2021"].lt(10).sum()),
                "Residentes (mediana)": t["Residentes em 2021"].median(),
                "Casos do grupo dentro do raio": int(v["Casos do grupo no raio"].sum()),
                "Casos de todos os grupos verificados": int(v["Casos no grupo"].sum()),
            }
        )
    return pd.DataFrame(linhas)


def classifica_grupos(taxas):
    v = taxas[taxas.Evidência.eq("Verificado")]
    a = v[v["Raio (m)"].eq(500)].set_index("Local").copy()
    b = v[v["Raio (m)"].eq(1000)].set_index("Local")
    a["Taxa do grupo a 1 km"] = b["Taxa do grupo"]
    a["Ordem por casos"] = (
        a.groupby("Município")["Casos no grupo"]
        .rank(ascending=False, method="min")
        .astype(int)
    )
    a["Ordem por taxa"] = (
        a.groupby("Município")["Taxa do grupo"]
        .rank(ascending=False, method="min")
        .astype(int)
    )
    topo = a.nlargest(5, "Taxa do grupo")
    cidades = a[
        a["Município"].isin(["Lisboa", "Porto"])
        & (a["Ordem por casos"].le(3) | a["Ordem por taxa"].le(3))
    ]
    return topo, cidades.sort_values(
        ["Município", "Ordem por casos", "Ordem por taxa", "Via"]
    )


def estado_osm(nos):
    nos = nos.copy()
    encontrados = nos["Resposta"].eq("Visível")
    novos_xy = em_metros(
        nos.loc[encontrados, "lon_atual"], nos.loc[encontrados, "lat_atual"]
    )
    nos.loc[encontrados, "Deslocação (m)"] = np.linalg.norm(
        novos_xy - nos.loc[encontrados, ["X", "Y"]].to_numpy(), axis=1
    )
    marcacao_negativa = nos["crossing"].isin(["unmarked", "informal", "no"]) | nos[
        "crossing_markings"
    ].eq("no")
    travessia = nos["railway"].fillna("").eq("") & (
        nos["highway"].eq("crossing")
        | nos["crossing"].isin(["zebra", "marked", "uncontrolled", "traffic_signals"])
    )
    nos["Compatível"] = (
        encontrados & travessia & ~marcacao_negativa & nos["Deslocação (m)"].le(5)
    )
    nos["Marcação explícita"] = nos["Compatível"] & (
        nos["crossing"].isin(["marked", "uncontrolled", "zebra"])
        | ~nos["crossing_markings"].fillna("").isin(["", "no", "unknown"])
    )
    nos["Com semáforo"] = nos["Compatível"] & (
        nos["crossing_signals"].eq("yes")
        | nos["crossing"].str.contains("traffic_signals", na=False)
    )
    return nos


def audita_nos_osm(locais, mapa, nos_original, nos_api):
    """Compara os nós originais com a consulta pública, mantendo a posição de referência."""
    grupos = mapa[mapa.Local.isin(locais.index)][["g", "Local"]]
    original = nos_original[nos_original.g.isin(grupos.g)][["id", "g", "X", "Y"]]
    nos = original.merge(grupos, on="g", validate="m:1").merge(
        nos_api, on="id", how="left", validate="m:1"
    )
    nos = estado_osm(nos)
    passagens = nos.groupby(["Local", "g"])[
        ["Compatível", "Marcação explícita", "Com semáforo"]
    ].any()
    resumo = passagens.groupby("Local").agg(
        Examinadas=("Compatível", "size"),
        Compatíveis=("Compatível", "sum"),
        Com_marcação=("Marcação explícita", "sum"),
        Com_semáforo=("Com semáforo", "sum"),
    )
    resumo["Nós anteriores"] = nos.groupby("Local").size()
    resumo["Nós consultados"] = nos.groupby("Local").Resposta.count()
    resumo["Referência compatível"] = locais.id.map(
        nos.drop_duplicates("id").set_index("id")["Compatível"]
    ).fillna(False)
    return resumo, nos.drop(columns=["X", "Y"])


def audita_historico_osm(locais, nos_original, historico):
    orig = locais.reset_index()[["Local", "id", "via_nome", "Municipio"]].merge(
        nos_original[["id", "X", "Y"]], on="id", validate="1:1"
    )
    dados = estado_osm(orig.merge(historico, on="id", validate="1:m"))
    return dados.drop(columns=["X", "Y"])
