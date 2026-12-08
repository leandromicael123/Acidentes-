"""Amostras e variáveis partilhadas entre o relatório e a avaliação temporal."""

from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

from metodos import conta_raio, dbscan, em_metros, vizinho
from preparacao import sem_acentos

NA_PASSADEIRA = [
    "Atravessando em passagem sinalizada",
    "Atravessando em passagem sinalizada com desrespeito da sinalização semafórica",
]
CARAC_PASSADEIRAS = ["Tipo", "Classe", "Vias", "Paragem", "Escola", "Ilheu", "Comercio"]
PRED_CONDUTORES = [
    "Idade_carro",
    "Mulher",
    "Idade_cond",
    "Cinto",
    "Passageiros",
    "Outro",
    "Natureza",
    "Fora",
    "Noite",
    "Limite",
]


def nomes_municipios(caop, concelhos):
    def normaliza(nomes):
        return sem_acentos(pd.Series(list(nomes), dtype=object)).str.replace(
            "[^a-z]", "", regex=True
        )

    nomes_caop = dict(zip(normaliza(caop.municipio), caop.municipio))
    concelhos = sorted(set(concelhos))
    alias = {"Freixo Espada À Cinta": "Freixo de Espada à Cinta"}
    return {
        nome: nomes_caop[chave]
        for nome, chave in zip(concelhos, normaliza(alias.get(c, c) for c in concelhos))
    }


def mapa_passadeiras(pasta, caop):
    def le(nome):
        return pd.read_csv(
            Path(pasta) / nome,
            keep_default_na=False,
            na_values=["NA"],
            dtype={"id": str},
        )

    originais = le("passadeiras.csv")
    marcadas = ~originais.crossing.isin(["unmarked", "informal", "no"]) & (
        originais.crossing_markings != "no"
    )
    trav = originais[marcadas].reset_index(drop=True)
    xy = em_metros(trav.lon, trav.lat)
    trav["X"], trav["Y"] = xy.T
    trav["g"] = dbscan(xy, eps=5, min_pts=1)
    trav["semaforo"] = trav.crossing.str.contains("traffic_signals", na=False) | (
        trav.crossing_signals == "yes"
    )
    trav = trav.sort_values(["g", "via_ordem"], kind="stable").reset_index(drop=True)
    pas = trav.drop_duplicates("g").copy().reset_index(drop=True)
    grupo = trav.groupby("g")
    pas["X"], pas["Y"] = pas.g.map(grupo.X.mean()), pas.g.map(grupo.Y.mean())
    pas["semaforo"] = pas.g.map(grupo.semaforo.any())
    ilheu_sim = trav.crossing_island.isin(["yes", "separate"]).groupby(trav.g).any()
    ilheu_nao = (trav.crossing_island == "no").groupby(trav.g).any()
    ilheu = np.select([ilheu_sim, ilheu_nao], ["Sim", "Não"], "Sem informação")
    pas["ilheu"] = pas.g.map(pd.Series(ilheu, index=ilheu_sim.index))

    pontos = gpd.GeoSeries(gpd.points_from_xy(pas.X, pas.Y), crs=3763).to_crs(caop.crs)
    i_ponto, i_mun = caop.sindex.query(pontos, predicate="intersects")
    primeiro = pd.Series(i_mun).groupby(i_ponto).min()
    pas["Municipio"] = None
    pas.loc[primeiro.index, "Municipio"] = caop.municipio.to_numpy()[
        primeiro.to_numpy()
    ]

    paragens, escolas, contorno = (
        le("paragens.csv"),
        le("escolas.csv"),
        le("escolas_contorno.csv"),
    )
    xy_par = em_metros(paragens.lon, paragens.lat)
    xy_esc = em_metros(contorno.lon, contorno.lat)
    atividade = le("atividade.csv")
    xy_at = em_metros(atividade.lon, atividade.lat)
    pas["n_com"] = conta_raio(xy_at, pas[["X", "Y"]].to_numpy(), 100)
    return originais, trav, pas, paragens, escolas, contorno, xy_par, xy_esc, atividade


def caracteristicas_passadeiras(pas, xy_par, xy_esc):
    """Codifica os atributos do mapa, preservando as categorias do relatório."""
    pas = pas.copy()
    principal = ["trunk", "trunk_link", "primary", "primary_link", "motorway_link"]
    local = ["residential", "living_street", "unclassified", "road", "service"]
    pas["Classe"] = pd.Categorical(
        np.select(
            [
                pas.via_classe.isin(principal),
                pas.via_classe.isin(["secondary", "secondary_link"]),
                pas.via_classe.isin(["tertiary", "tertiary_link"]),
                pas.via_classe.isin(local),
            ],
            ["Principal", "Secundária", "Terciária", "Local"],
            "Sem via de automóveis",
        ),
        categories=[
            "Local",
            "Terciária",
            "Secundária",
            "Principal",
            "Sem via de automóveis",
        ],
    )
    vias = pd.to_numeric(pas.via_lanes, errors="coerce")
    pas["Vias"] = pd.Categorical(
        np.select(
            [vias.isna(), vias >= 3, vias == 2],
            ["Sem informação", "3 ou mais", "2"],
            "1",
        ),
        categories=["1", "2", "3 ou mais", "Sem informação"],
    )
    pas["Tipo"] = pd.Categorical(
        np.select(
            [pas.semaforo, pas.crossing.isin(["", "unknown"])],
            ["Com semáforo", "Sem informação"],
            "Sem semáforo",
        ),
        categories=["Sem semáforo", "Com semáforo", "Sem informação"],
    )
    xy_pas = pas[["X", "Y"]].to_numpy()
    pas["d_par"], pas["d_esc"] = vizinho(xy_par, xy_pas)[0], vizinho(xy_esc, xy_pas)[0]
    pas["Paragem"] = sim_nao(pas.d_par <= 30)
    pas["Escola"] = sim_nao(pas.d_esc <= 100)
    pas["Ilheu"] = pd.Categorical(
        pas.ilheu, categories=["Não", "Sim", "Sem informação"]
    )
    pas["Concelho"] = pd.Categorical(pas.Municipio)
    pas["Comercio"] = pd.cut(
        pas.n_com,
        [-1, 0, 4, 19, np.inf],
        labels=["Nenhum", "1 a 4", "5 a 19", "20 ou mais"],
    )
    return pas


def sim_nao(condicao):
    return pd.Categorical(np.where(condicao, "Sim", "Não"), categories=["Não", "Sim"])


def colisao_dois_condutores(acid, cond, pe):
    ids = acid["Id.Acidente"]
    n = cond["Id.Acidente"].value_counts()
    return ids[
        acid.Natureza.str.startswith("Colisão", na=False)
        & ids.isin(n.index[n == 2])
        & ~ids.isin(pe["Id.Acidente"])
    ]


def condutores_previsao(acid, cond, ids_col):
    """Coorte da secção 4.6 com a idade bruta e atributos adicionais disponíveis após a colisão."""
    c2 = (
        cond[cond["Id.Acidente"].isin(ids_col)]
        .sort_values("Id.Acidente", kind="stable")
        .reset_index(drop=True)
    )
    ids = c2["Id.Acidente"].to_numpy()
    assert np.array_equal(ids[::2], ids[1::2])
    idade = (c2.Ano - c2.Ano_matricula).where(c2.Ano_matricula.between(1900, c2.Ano))
    c2["Outro"] = c2.Categoria.to_numpy().reshape(-1, 2)[:, ::-1].ravel()
    c2["Idade_outro"] = idade.to_numpy().reshape(-1, 2)[:, ::-1].ravel()
    d = c2[
        (c2.Categoria == "Automóvel ligeiro")
        & c2.Lesao.notna()
        & (c2.Accoes.str.lower() != "parado ou estacionado")
        & idade.notna()
    ].reset_index(drop=True)
    a = acid.set_index("Id.Acidente").loc[d["Id.Acidente"]].reset_index()
    ge, nat, vel = d.Grupo_etario, a.Natureza, a.Velocidade_geral
    base = pd.DataFrame(
        {
            "Id.Acidente": d["Id.Acidente"],
            "Ano": d.Ano,
            "Grave": np.where(d.Lesao.isin(["Morto", "Ferido grave"]), "Sim", "Não"),
            "Idade_carro": d.Ano - d.Ano_matricula,
            "Mulher": np.where(d.Sexo.isna(), None, d.Sexo == "Feminino"),
            "Idade_cond": np.select(
                [
                    ge.isin(["15-17", "18-20", "21-24"]),
                    ge.isin(["65-69", "70-74", ">=75"]),
                    ge.isin(["sem grupo", "vários", "<=5", "6-9", "10-14"]),
                ],
                ["Até 24", "65 ou mais", None],
                "25 a 64",
            ),
            "Cinto": np.select(
                [
                    d.Acessorios.isna(),
                    d.Acessorios == "Cinto de segurança",
                    d.Acessorios == "Sem uso de cinto/capacete",
                ],
                [None, "Com cinto", "Sem cinto"],
                "Isento ou capacete",
            ),
            "Passageiros": np.where(
                d.Tipo_veiculo.isna(), None, d.Tipo_veiculo == "Passageiros"
            ),
            "Outro": np.select(
                [
                    d.Outro == "Automóvel ligeiro",
                    d.Outro == "Automóvel pesado",
                    d.Outro.str.contains(
                        "Motociclo|Ciclomotor|Velocípede|Quadriciclo|Triciclo", na=False
                    ),
                ],
                ["Ligeiro", "Pesado", "Duas rodas ou quadriciclo"],
                "Outro",
            ),
            "Natureza": np.select(
                [
                    nat == "Colisão frontal",
                    nat.str.contains("lateral", na=False),
                    nat.str.contains("traseira", na=False),
                ],
                ["Frontal", "Lateral", "Traseira"],
                "Outra",
            ),
            "Fora": np.where(
                a.Localizações.isna(), None, a.Localizações == "Fora das localidades"
            ),
            "Noite": np.where(
                a.Luminosidade.isna(),
                None,
                a.Luminosidade.isin(["Noite, sem iluminação", "Noite, com iluminação"]),
            ),
            "Limite": np.select(
                [vel.isna(), vel <= 50, vel <= 90],
                [None, "Até 50", "60 a 90"],
                "Mais de 90",
            ),
        }
    ).dropna()
    for nome in ["Mulher", "Passageiros", "Fora", "Noite"]:
        base[nome] = base[nome].astype(bool)
    categorias = {
        "Grave": ["Não", "Sim"],
        "Idade_cond": ["25 a 64", "Até 24", "65 ou mais"],
        "Cinto": ["Com cinto", "Sem cinto", "Isento ou capacete"],
        "Outro": ["Ligeiro", "Pesado", "Duas rodas ou quadriciclo", "Outro"],
        "Natureza": ["Traseira", "Lateral", "Frontal", "Outra"],
        "Limite": ["Até 50", "60 a 90", "Mais de 90"],
    }
    for nome, niveis in categorias.items():
        base[nome] = pd.Categorical(base[nome], categories=niveis)
    base["Idade_outro"] = d.Idade_outro.where(d.Outro == "Automóvel ligeiro")
    base["Limite_exato"] = vel
    hora = a.Data.dt.hour
    base["Hora_seno"] = np.sin(2 * np.pi * hora / 24)
    base["Hora_cosseno"] = np.cos(2 * np.pi * hora / 24)
    base["Atmosfera"] = a.Factores_Atmosféricos.fillna("Sem informação")
    return base.reset_index(drop=True)


def grupos_atravessamento(passadeiras, raio=20):
    """Identificador estável de cada conjunto de passadeiras próximas no mesmo concelho."""
    grupos = pd.Series(index=passadeiras.index, dtype="int64")
    for _, locais in passadeiras.groupby("Municipio", sort=False, observed=True):
        etiquetas = dbscan(locais[["X", "Y"]].to_numpy(), eps=raio, min_pts=1)
        grupos.loc[locais.index] = locais.g.groupby(etiquetas).transform("min")
    return grupos.astype(int)


def agrega_atravessamentos(passadeiras, contagens, graves):
    """Usa uma visita por grupo e preserva todas as contagens de acidentes."""
    grupo = grupos_atravessamento(passadeiras)
    local = passadeiras.groupby(grupo, sort=True)
    mapa = local.agg(
        X=("X", "mean"),
        Y=("Y", "mean"),
        Concelho=("Concelho", "first"),
        n_com=("n_com", "max"),
        d_par=("d_par", "min"),
        d_esc=("d_esc", "min"),
        Passadeiras=("g", "size"),
    )
    for coluna in ["Classe", "Vias", "Ilheu", "Tipo", "Paragem", "Escola"]:
        ordem = {
            "Classe": [
                "Sem via de automóveis",
                "Local",
                "Terciária",
                "Secundária",
                "Principal",
            ],
            "Vias": ["Sem informação", "1", "2", "3 ou mais"],
            "Ilheu": ["Sem informação", "Não", "Sim"],
            "Tipo": ["Sem informação", "Sem semáforo", "Com semáforo"],
            "Paragem": ["Não", "Sim"],
            "Escola": ["Não", "Sim"],
        }[coluna]
        codigos = passadeiras[coluna].cat.reorder_categories(ordem).cat.codes
        mapa[coluna] = pd.Categorical.from_codes(codigos.groupby(grupo).max(), ordem)
    mapa["Comercio"] = pd.cut(
        mapa.n_com,
        [-1, 0, 4, 19, np.inf],
        labels=["Nenhum", "1 a 4", "5 a 19", "20 ou mais"],
    )
    return (
        mapa,
        contagens.groupby(grupo).sum().reindex(mapa.index),
        graves.groupby(grupo).sum().reindex(mapa.index),
    )


def passadeiras_previsao(acid, pe, pasta, *, com_gravidade=False, limites=None):
    caminho_caop = (
        limites if limites is not None else Path(pasta) / "caop2025_municipios.gpkg"
    )
    caop = gpd.read_file(caminho_caop)
    nome_caop = nomes_municipios(caop, acid.Concelho.unique())
    _, _, pas, _, _, _, xy_par, xy_esc, _ = mapa_passadeiras(pasta, caop)
    colunas = ["Id.Acidente", "Ponto", "lat", "lon", "Concelho"]
    pp = pe.loc[pe.Ano >= 2013, ["Id.Acidente", "Accao", "Ano", "Lesao"]].merge(
        acid[colunas], on="Id.Acidente", validate="m:1"
    )
    pp = pp[pp.Ponto].copy()
    dist, indice = vizinho(pas[["X", "Y"]].to_numpy(), em_metros(pp.lon, pp.lat))
    pp["Perto"] = dist <= 20
    pp["g"] = pas.g.to_numpy()[indice]

    # Aplica a regra D11 aos anos disponíveis antes da validação e do teste.
    na_passadeira = pp[pp.Accao.isin(NA_PASSADEIRA) & (pp.Ano <= 2019)]
    qualidade = na_passadeira.groupby("Concelho").Perto.agg(["size", "mean"])
    area = qualidade[(qualidade["size"] >= 50) & (qualidade["mean"] >= 0.7)].index
    pa = pas[pas.Municipio.isin([nome_caop[c] for c in area])].reset_index(drop=True)
    ac = pp[pp.Perto & pp.Concelho.isin(area)].drop_duplicates("Id.Acidente")
    contagens = pd.crosstab(ac.g, ac.Ano).reindex(pa.g, fill_value=0)
    contagens = contagens.reindex(
        columns=[*range(2013, 2020), 2023, 2024], fill_value=0
    )
    mapa = caracteristicas_passadeiras(pa, xy_par, xy_esc)
    contagens = contagens.reset_index(drop=True)
    if not com_gravidade:
        return mapa, contagens, area
    ids_graves = pp.loc[pp.Lesao.isin(["Morto", "Ferido grave"]), "Id.Acidente"]
    ac_graves = ac[ac["Id.Acidente"].isin(ids_graves)]
    graves = pd.crosstab(ac_graves.g, ac_graves.Ano)
    graves = graves.reindex(
        index=pa.g, columns=contagens.columns, fill_value=0
    ).reset_index(drop=True)
    return mapa, contagens, area, graves
