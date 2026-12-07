"""Contagens de atropelamentos e taxas com denominadores de população residente."""

import geopandas as gpd
import numpy as np
import pandas as pd
import unicodedata
from scipy.stats import chi2
from shapely import box

from metodos import eixo, fi

ANOS_COM_REGISTOS = (*range(2013, 2020), 2023, 2024)
PERIODOS = {
    "2013–2019": tuple(range(2013, 2020)),
    "2023–2024": (2023, 2024),
    "Total observado": ANOS_COM_REGISTOS,
}
ESCALA = 100_000
LADO_CELULA = 100
CRS_GRELHA = 3035


def pessoas_ano(populacao, municipios, chave="Municipio"):
    """Cada ano contribui com a média das estimativas a 31 de dezembro adjacentes."""
    p = populacao.pivot(index=chave, columns="Ano", values="Residentes")
    anos_necessarios = sorted(
        set(ANOS_COM_REGISTOS) | {a - 1 for a in ANOS_COM_REGISTOS}
    )
    p = p.reindex(index=municipios, columns=anos_necessarios)
    if p.isna().any().any() or p.le(0).any().any():
        raise ValueError(
            "Faltam estimativas de população positivas para os concelhos e anos analisados."
        )
    return pd.DataFrame(
        {ano: (p[ano - 1] + p[ano]) / 2 for ano in ANOS_COM_REGISTOS}, index=p.index
    )


def com_taxas(quadro):
    """Taxas por pessoa-anos e referência comum ao universo apresentado."""
    quadro = quadro.copy()
    n, py = quadro.Atropelamentos, quadro["Pessoa-anos"]
    global_ = ESCALA * n.sum() / py.sum()
    quadro["Taxa"] = ESCALA * n / py
    quadro["Taxa global"] = global_
    quadro["IC inferior"] = (
        ESCALA * chi2.ppf(0.025, 2 * n.clip(lower=1)) / (2 * py) * n.gt(0)
    )
    quadro["IC superior"] = ESCALA * chi2.ppf(0.975, 2 * (n + 1)) / (2 * py)
    quadro["Esperados"] = py * global_ / ESCALA
    quadro["Observado / esperado"] = n / quadro.Esperados
    quadro["Ordem por contagem"] = n.rank(ascending=False, method="min").astype(int)
    quadro["Ordem por taxa"] = quadro.Taxa.rank(ascending=False, method="min").astype(
        int
    )
    return quadro


def chaves_geograficas(valores):
    sem_acentos = (
        valores.fillna("")
        .str.replace(r"\([^)]*\)", "", regex=True)
        .map(
            lambda s: "".join(
                c
                for c in unicodedata.normalize("NFD", s.lower())
                if not unicodedata.combining(c)
            )
        )
    )
    return sem_acentos.str.replace("[^a-z]", "", regex=True)


def taxas_nacionais(contagens, populacao, limites):
    """Usa todos os concelhos através do nome registado, sem depender das coordenadas."""
    anos = PERIODOS["2023–2024"]
    cadastro = populacao[populacao.Ano.eq(max(anos))][["DTMN", "Municipio"]].copy()
    cadastro["Território"] = cadastro.DTMN.map(limites.set_index("dtmn").distrito_ilha)
    distrito = cadastro.DTMN.str[:2]
    cadastro.loc[distrito.isin(["31", "32"]), "Território"] = "Madeira"
    cadastro.loc[distrito.between("41", "49"), "Território"] = "Açores"
    if cadastro["Território"].isna().any():
        raise ValueError("Há concelhos sem distrito ou região na tabela de população.")
    cadastro["m"] = chaves_geograficas(cadastro.Municipio)
    cadastro["d"] = chaves_geograficas(cadastro["Território"])

    base = contagens.copy()
    base["m"] = chaves_geograficas(base.Concelho).replace(
        {
            "praiadavitoria": "viladapraiadavitoria",
            "sobralmonteagraco": "sobraldemonteagraco",
            "freixoespadaacinta": "freixodeespadaacinta",
        }
    )
    base["d"] = chaves_geograficas(base.Distrito)
    ilha = base.d.str.startswith("ilha")
    madeira = base.d.str.contains("madeira|portosanto")
    base.loc[ilha & madeira, "d"] = "madeira"
    base.loc[ilha & ~madeira, "d"] = "acores"
    base = base.merge(
        cadastro[["m", "d", "DTMN"]], on=["m", "d"], how="left", validate="m:1"
    )

    # Um nome único no país identifica o concelho mesmo se o distrito tiver uma gralha.
    unicos = cadastro[~cadastro.m.duplicated(keep=False)].set_index("m").DTMN
    base["DTMN"] = base.DTMN.fillna(base.m.map(unicos))
    sem_concelho = base[base.DTMN.isna()]
    validos = base[base.DTMN.notna()]
    por_ano = validos.pivot_table(
        index="DTMN",
        columns="Ano",
        values="Atropelamentos",
        aggfunc="sum",
        fill_value=0,
    ).reindex(columns=anos, fill_value=0)
    por_ano.columns = [f"Em {ano}" for ano in anos]
    py = pessoas_ano(populacao, cadastro.DTMN, chave="DTMN")[list(anos)].sum(axis=1)
    municipios = cadastro.set_index("DTMN").drop(columns=["m", "d"]).join(por_ano)
    municipios["Em 2023"] = municipios["Em 2023"].fillna(0).astype(int)
    municipios["Em 2024"] = municipios["Em 2024"].fillna(0).astype(int)
    municipios["Atropelamentos"] = municipios["Em 2023"] + municipios["Em 2024"]
    municipios["Graves"] = (
        validos.groupby("DTMN").Graves.sum().reindex(municipios.index, fill_value=0)
    )
    municipios["Pessoa-anos"] = py.reindex(municipios.index)
    distritos = municipios.groupby("Território").agg(
        Concelhos=("Municipio", "size"),
        Atropelamentos=("Atropelamentos", "sum"),
        Graves=("Graves", "sum"),
        **{
            "Pessoa-anos": ("Pessoa-anos", "sum"),
            "Em 2023": ("Em 2023", "sum"),
            "Em 2024": ("Em 2024", "sum"),
        },
    )
    return (
        com_taxas(municipios).reset_index(),
        com_taxas(distritos).reset_index(),
        sem_concelho,
    )


def taxas_municipais(municipios, acidentes, nomes, populacao):
    """Usa acidentes ligados em cada concelho e todos os georreferenciados para verificação."""
    base = municipios.set_index("Municipio")
    py = pessoas_ano(populacao, base.index)
    georef = pd.crosstab(acidentes.Concelho.map(nomes), acidentes.Ano)
    georef = georef.reindex(index=base.index, columns=ANOS_COM_REGISTOS, fill_value=0)
    recente = base.Em_2023 + base.Em_2024
    por_periodo = {
        "2013–2019": base.Atribuidos - recente,
        "2023–2024": recente,
        "Total observado": base.Atribuidos,
    }
    blocos = []
    for nome, anos in PERIODOS.items():
        contagem, exposicao = por_periodo[nome], py[list(anos)].sum(axis=1)
        carga = georef[list(anos)].sum(axis=1)
        quadro = pd.DataFrame(
            {
                "Período": nome,
                "Atropelamentos": contagem,
                "Pessoa-anos": exposicao,
                "Residentes médios": exposicao / len(anos),
                "Georreferenciados": carga,
                "Taxa georreferenciados": ESCALA * carga / exposicao,
            }
        )
        blocos.append(com_taxas(quadro).reset_index())
    return pd.concat(blocos, ignore_index=True)


def peso_populacional(quadro, nomes_municipios):
    """Compara um conjunto de concelhos com os restantes, dentro da área de estudo."""
    selecionados = quadro[quadro.Municipio.isin(nomes_municipios)]
    a, n = selecionados.Atropelamentos.sum(), quadro.Atropelamentos.sum()
    py, total_py = selecionados["Pessoa-anos"].sum(), quadro["Pessoa-anos"].sum()
    taxa_grupo = ESCALA * a / py
    taxa_resto = ESCALA * (n - a) / (total_py - py)
    return {
        "Acidentes": int(a),
        "Esperados": selecionados.Esperados.sum(),
        "Quota acidentes": a / n,
        "Quota população": py / total_py,
        "Taxa do grupo": taxa_grupo,
        "Taxa restante": taxa_resto,
        "Taxa grupo / restante": taxa_grupo / taxa_resto,
    }


def locais_para_comparar(prioridades, locais_recentes, municipios):
    """Inclui as prioridades verificadas e uma referência nos restantes concelhos."""
    verificados = prioridades.assign(Evidência="Verificado")
    restantes = locais_recentes[
        ~locais_recentes.Municipio.isin(prioridades.Municipio)
    ].copy()
    ordem = [
        "Recorrente",
        "Evidencia_local",
        "Graves",
        "Recentes",
        "Rua_concordante",
        "Via identificada",
        "Local",
    ]
    restantes["Via identificada"] = restantes.via_nome.ne("")
    referencias = restantes.sort_values(
        ordem, ascending=[False] * (len(ordem) - 1) + [True]
    )
    referencias = referencias.drop_duplicates("Municipio").assign(
        Evidência="Exploratório"
    )
    locais = pd.concat([verificados, referencias])
    if set(locais.Municipio) != set(municipios):
        raise ValueError(
            "A análise da envolvente precisa de um ponto de referência em cada concelho."
        )
    return locais


def taxas_envolventes(locais, ligados, limites, celulas, raios=(500, 1000)):
    """Mesmo raio e limite municipal para o numerador e o denominador de cada envolvente."""
    grelha = gpd.GeoDataFrame(
        celulas,
        geometry=box(
            celulas.E, celulas.N, celulas.E + LADO_CELULA, celulas.N + LADO_CELULA
        ),
        crs=CRS_GRELHA,
    )
    centros = gpd.GeoDataFrame(
        locais, geometry=gpd.points_from_xy(locais.X, locais.Y), crs=3763
    ).to_crs(CRS_GRELHA)
    limites = limites.to_crs(CRS_GRELHA).set_index("municipio").geometry
    recentes = ligados[ligados.Ano.isin(PERIODOS["2023–2024"])].copy()
    pontos = gpd.GeoDataFrame(
        recentes, geometry=gpd.points_from_xy(recentes.X, recentes.Y), crs=3763
    ).to_crs(CRS_GRELHA)
    linhas = []
    for local, centro in centros.iterrows():
        for raio in raios:
            zona = centro.geometry.buffer(raio, quad_segs=32).intersection(
                limites.loc[centro.Municipio]
            )
            cel = grelha.iloc[grelha.sindex.query(zona, predicate="intersects")]
            fracao = cel.geometry.intersection(zona).area / LADO_CELULA**2
            residentes = float((cel.Residentes * fracao).sum())
            dentro = pontos.iloc[pontos.sindex.query(zona, predicate="intersects")]
            dentro = dentro[dentro.Municipio.eq(centro.Municipio)]
            n = len(dentro)
            n_grupo = int(dentro.Local.eq(local).sum())
            pessoa_anos = len(PERIODOS["2023–2024"]) * residentes
            linhas.append(
                {
                    "Local": local,
                    "Via": centro.via_nome or "Via sem nome no mapa",
                    "Município": centro.Municipio,
                    "Evidência": centro.Evidência,
                    "Raio (m)": raio,
                    "Casos no grupo": centro.Recentes,
                    "Graves no grupo": centro.Graves,
                    "Casos do grupo no raio": n_grupo,
                    "Casos na envolvente": n,
                    "Residentes em 2021": residentes,
                    "Taxa": ESCALA * n / pessoa_anos if pessoa_anos > 0 else np.nan,
                    "Taxa do grupo": (
                        ESCALA * n_grupo / pessoa_anos if pessoa_anos > 0 else np.nan
                    ),
                }
            )
    return pd.DataFrame(linhas)


def figura_contagens_taxas(
    quadro, cor, cor_taxa, titulo_absoluto="Atropelamentos atribuídos"
):
    """Alinha os concelhos com as seis maiores contagens ou as seis maiores taxas."""
    maiores = quadro["Ordem por contagem"].le(6) | quadro["Ordem por taxa"].le(6)
    d = quadro[maiores].sort_values(["Atropelamentos", "Municipio"])
    pos = np.arange(len(d))
    import matplotlib.pyplot as plt

    fig, (ax_n, ax_t) = plt.subplots(
        1, 2, sharey=True, figsize=(5.8, 3.15), gridspec_kw={"wspace": 0.24}
    )
    ax_n.barh(pos, d.Atropelamentos, color=cor, height=0.52)
    for j, v in zip(pos, d.Atropelamentos):
        ax_n.annotate(
            fi(v),
            (v, j),
            xytext=(3, 0),
            textcoords="offset points",
            va="center",
            fontsize=7.5,
        )
    ref = d["Taxa global"].iloc[0]
    ax_t.axvline(ref, color="#77756F", linewidth=0.9, ls="--")
    erros = np.vstack([d.Taxa - d["IC inferior"], d["IC superior"] - d.Taxa])
    ax_t.errorbar(
        d.Taxa,
        pos,
        xerr=erros,
        fmt="o",
        color=cor_taxa,
        markersize=4.2,
        linewidth=1.0,
        capsize=2,
    )
    ax_n.set_title(titulo_absoluto, fontsize=9, loc="left")
    ax_t.set_title("Por 100 mil pessoa-anos", fontsize=9, loc="left")
    ax_n.set_xlim(0, 1.18 * d.Atropelamentos.max())
    ax_t.set_xlim(0, 1.07 * d["IC superior"].max())
    ax_n.set_yticks(pos, d.Municipio, fontsize=8)
    for ax in (ax_n, ax_t):
        ax.tick_params(axis="both", length=0, labelsize=8)
        ax.grid(axis="x", color="#E9E6E0", linewidth=0.62)
        ax.set_axisbelow(True)
        ax.spines["left"].set_visible(False)
        eixo(ax, "x", ax.get_xticks()[ax.get_xticks() <= ax.get_xlim()[1]])
    fig.subplots_adjust(left=0.228, right=0.99, top=0.89, bottom=0.12)
    return fig


def figura_concelhos_portugal(taxas, amostra, cor, destaque):
    """Compara os 308 concelhos na mesma escala e distingue a amostra espacial."""
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter

    fig, ax = plt.subplots(figsize=(5.8, 2.7), layout="constrained")
    dentro = taxas.Municipio.isin(amostra)
    for dados, c, rotulo, z, marcador in [
        (taxas[~dentro], "#8D9693", "Restantes concelhos", 2, "o"),
        (taxas[dentro], cor, "21 concelhos com passadeiras", 3, "D"),
    ]:
        ax.scatter(
            dados.Atropelamentos,
            dados.Taxa,
            color=c,
            marker=marcador,
            s=12,
            alpha=0.38 if z == 2 else 0.85,
            label=rotulo,
            zorder=z,
        )
    ax.axhline(
        taxas["Taxa global"].iat[0],
        color=destaque,
        ls="--",
        lw=0.8,
        label="Taxa nacional",
    )
    ax.set_xscale("symlog", linthresh=10)
    ax.set_xlim(-0.4, 1250)
    ax.set_ylim(-3, max(105, taxas.Taxa.max() + 10))
    ax.set_xticks([0, 10, 30, 100, 300, 1000])
    ax.xaxis.set_major_formatter(FuncFormatter(lambda n, _: fi(n)))
    ax.set(
        xlabel="Acidentes com peões em 2023–2024",
        ylabel="Taxa por 100 mil residentes/ano",
    )
    rotulos = {"Lisboa": (-6, -12), "Porto": (-12, 5), "São João da Madeira": (5, 5)}
    for nome, deslocamento in rotulos.items():
        linha = taxas[taxas.Municipio.eq(nome)].iloc[0]
        ax.annotate(
            nome,
            (linha.Atropelamentos, linha.Taxa),
            xytext=deslocamento,
            textcoords="offset points",
            ha="right" if deslocamento[0] < 0 else "left",
            fontsize=7.6,
            color=cor,
        )
    ax.legend(loc="upper left", fontsize=7)
    return fig
