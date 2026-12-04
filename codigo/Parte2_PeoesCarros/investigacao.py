"""Diagnóstico por local e comparação dos condutores da mesma colisão."""

import textwrap

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import SplineTransformer

from dados_modelos import grupos_atravessamento
from estilo_graficos import AZUL_ISCTE, GRELHA, RISCO, TEXTO
from metodos import eixo, em_metros, fi

ESCALOES_DIFERENCA = ["1–4", "5–9", "10–14", "15 ou mais"]
ID = "Id.Acidente"
SEMENTE = 200


def concentracao_municipal(mapa, acidentes, ligados, nomes):
    """Inventário e acidentes são contados pelo concelho dos registos ligados."""
    georef = acidentes.Concelho.map(nomes).value_counts()
    total = mapa.groupby("Municipio").agg(Passadeiras=("g", "size"))
    resumo = ligados.groupby("Municipio").agg(
        Atribuidos=(ID, "size"),
        Graves=("Grave_peao", "sum"),
        Em_2023=("Ano", lambda v: (v == 2023).sum()),
        Em_2024=("Ano", lambda v: (v == 2024).sum()),
    )
    total["Georreferenciados"] = georef.reindex(total.index, fill_value=0)
    total = total.join(resumo).fillna(0).astype(int)
    total["Por_100_passadeiras"] = 100 * total.Atribuidos / total.Passadeiras
    total["Quota_recente"] = (total.Em_2023 + total.Em_2024) / (
        total.Em_2023 + total.Em_2024
    ).sum()
    return total.sort_values(["Atribuidos", "Graves"], ascending=False).reset_index()


def ligacao_no_concelho(mapa, ligados, nomes):
    """Retém as ligações à travessia cujo concelho coincide com o do registo policial."""
    base = ligados.drop(columns=["Municipio"], errors="ignore").merge(
        mapa[["g", "Local", "Municipio"]],
        left_on="pas_junto",
        right_on="g",
        validate="m:1",
    )
    return base[base.Concelho.map(nomes).eq(base.Municipio)].copy()


def diagnostico_locais(
    mapa, acidentes, ligados, ids_graves, nomes, palavras_rua, *, raio=20
):
    """Resume ocorrências por local sem publicar pontos individuais de acidentes."""
    mapa = mapa.copy()
    mapa["Local"] = grupos_atravessamento(mapa, raio=raio)
    base = ligacao_no_concelho(mapa, ligados, nomes)
    base["Grave_peao"] = base[ID].isin(ids_graves)
    assert base[ID].is_unique
    resumo = concentracao_municipal(mapa, acidentes, base, nomes)
    recente = base[base.Ano >= 2023].copy()
    recente["Grave_15m"] = recente.Grave_peao & recente.d_pas.le(15)
    recente["Ponto_m"] = list(zip(recente.X.round(), recente.Y.round()))

    ruas_por_local = mapa.groupby("Local").via_nome.agg(
        lambda s: tuple(sorted(set(nome for nome in s if nome)))
    )
    indice_ruas = {
        nome: palavras
        for nome, palavras in zip(
            mapa.via_nome.unique(), palavras_rua(mapa.via_nome.unique())
        )
    }
    nomes_policia = palavras_rua(recente.Rua_policia)
    recente["Rua_identificavel"] = [
        bool(a) and any(indice_ruas[n] for n in ruas_por_local[g])
        for a, g in zip(nomes_policia, recente.Local)
    ]
    recente["Rua_concordante"] = [
        bool(a)
        and any(
            b and (a <= b or b <= a) for b in map(indice_ruas.get, ruas_por_local[g])
        )
        for a, g in zip(nomes_policia, recente.Local)
    ]

    locais = recente.groupby("Local").agg(
        Em_2023=("Ano", lambda v: (v == 2023).sum()),
        Em_2024=("Ano", lambda v: (v == 2024).sum()),
        Recentes=(ID, "size"),
        Graves=("Grave_peao", "sum"),
        Graves_15m=("Grave_15m", "sum"),
        Pontos=("Ponto_m", "nunique"),
        Ate_15m=("d_pas", lambda v: v.le(15).sum()),
        Rua_concordante=("Rua_concordante", "sum"),
        Rua_identificavel=("Rua_identificavel", "sum"),
    )
    locais["Historicos"] = (
        base[base.Ano < 2023]
        .groupby("Local")
        .size()
        .reindex(locais.index, fill_value=0)
    )
    locais["Recorrente"] = (
        locais.Em_2023.gt(0) & locais.Em_2024.gt(0) & locais.Recentes.ge(3)
    )
    locais["Evidencia_local"] = (
        locais.Pontos.ge(3)
        & locais.Ate_15m.ge(2)
        & locais.Rua_concordante.ge(2)
        & locais.Rua_concordante.mul(2).ge(locais.Recentes)
    )

    por_passadeira = (
        recente.groupby(["Local", "g"]).size().rename("Atribuidos").reset_index()
    )
    ancora = por_passadeira.sort_values(
        ["Atribuidos", "g"], ascending=[False, True]
    ).drop_duplicates("Local")
    pontos = (
        mapa.set_index("g")
        .loc[
            ancora.g, ["Municipio", "via_nome", "X", "Y", "id", "Tipo", "Vias", "Ilheu"]
        ]
        .copy()
    )
    pontos.index = ancora.Local
    pontos["Outras_ruas"] = [
        ", ".join(n for n in ruas_por_local[g] if n != nome)
        for g, nome in zip(pontos.index, pontos.via_nome)
    ]
    pontos["Passadeiras_grupo"] = mapa.groupby("Local").size()
    locais = locais.join(pontos)
    prioridade = (
        locais[locais.Recorrente & locais.Evidencia_local]
        .sort_values(
            ["Graves", "Recentes", "Rua_concordante", "Em_2024", "Local"],
            ascending=[False, False, False, False, True],
        )
        .copy()
    )
    return resumo, locais, prioridade, mapa


def arredores_locais(
    prioridade,
    travessias,
    acidentes,
    paragens,
    escolas,
    contorno,
    atividade,
    raio=100,
    *,
    ids_graves=(),
):
    """Resume a envolvente e agrega acidentes em células de 25 m relativas ao ponto público."""
    conjuntos = {
        "passadeiras": travessias[["X", "Y"]].to_numpy(),
        "paragens": em_metros(paragens.lon, paragens.lat),
        "escolas": em_metros(contorno.lon, contorno.lat),
        "atividade": em_metros(atividade.lon, atividade.lat),
        "acidentes": acidentes[["X", "Y"]].to_numpy(),
    }
    arvores = {nome: cKDTree(xy) for nome, xy in conjuntos.items()}
    escola_nome = escolas.set_index("id").nome.to_dict()
    mapas, linhas = {}, []
    for local, ponto in prioridade.iterrows():
        origem = ponto[["X", "Y"]].to_numpy(dtype=float)
        perto = {
            nome: arvore.query_ball_point(origem, raio)
            for nome, arvore in arvores.items()
        }
        par = paragens.iloc[perto["paragens"]]
        tipos_paragem = par.tipo.isin(
            ["bus_stop", "platform", "tram_stop", "halt", "station"]
        )
        nomes_par = sorted(set(par.loc[tipos_paragem & par.nome.ne(""), "nome"]))
        escola_dist, escola_i = arvores["escolas"].query(origem)
        escola = escola_nome.get(contorno.iloc[escola_i].id, "")
        acidentes_perto = acidentes.iloc[perto["acidentes"]]
        outras = travessias.iloc[perto["passadeiras"]].Local.ne(local).sum()
        coord = {
            nome: conjuntos[nome][indices] - origem
            for nome, indices in perto.items()
            if nome != "acidentes"
        }
        coord["grupo"] = (
            travessias.iloc[perto["passadeiras"]].Local.eq(local).to_numpy()
        )
        grelha = 25 * np.rint(
            (conjuntos["acidentes"][perto["acidentes"]] - origem) / 25
        )
        celulas = pd.DataFrame(grelha, columns=["X", "Y"])
        celulas["Grave"] = acidentes_perto[ID].isin(ids_graves).to_numpy()
        celulas["Afastado"] = acidentes_perto.d_pas.gt(20).to_numpy()
        coord["acidentes"] = celulas.value_counts().rename("Casos").reset_index()
        mapas[local] = coord
        linhas.append(
            {
                "Local": local,
                "Nós_paragem_100m": len(par),
                "Nomes_paragens": ", ".join(nomes_par),
                "Escola_dist_m": escola_dist,
                "Escola": escola,
                "Outras_passadeiras_100m": outras,
                "Atividade_100m": len(perto["atividade"]),
                "Acidentes_100m": len(acidentes_perto),
                "Acidentes_sem_passadeira_100m": int(
                    acidentes_perto.d_pas.gt(20).sum()
                ),
            }
        )
    return pd.DataFrame(linhas).set_index("Local"), mapas


def figura_municipios(resumo, limites, cor):
    import matplotlib.pyplot as plt
    from matplotlib.colors import BoundaryNorm, ListedColormap

    fig, (ax_mapa, ax_barras) = plt.subplots(
        1, 2, figsize=(5.8, 3.3), gridspec_kw={"width_ratios": [1, 1.7]}
    )
    geo = limites.merge(resumo, left_on="municipio", right_on="Municipio", how="left")
    geo.plot(ax=ax_mapa, color=GRELHA, edgecolor="#FFFFFF", linewidth=0.23)
    area = geo[geo.Atribuidos.notna()]
    limites_cor = [0, 100, 300, 700, max(701, float(area.Atribuidos.max()) + 1)]
    cmap = ListedColormap(["#D8E1FC", "#A4B5F1", "#6077DD", cor])
    area.plot(
        column="Atribuidos",
        ax=ax_mapa,
        cmap=cmap,
        norm=BoundaryNorm(limites_cor, cmap.N),
        edgecolor="white",
        linewidth=0.25,
    )
    for regiao in area.nlargest(2, "Atribuidos").itertuples():
        ponto = regiao.geometry.representative_point()
        ax_mapa.annotate(
            regiao.Municipio,
            (ponto.x, ponto.y),
            xytext=(10, 1),
            textcoords="offset points",
            va="center",
            fontsize=7.5,
            color=TEXTO,
            arrowprops={"arrowstyle": "-", "color": "#717B75", "linewidth": 0.6},
        )
    ax_mapa.set_axis_off()
    ax_mapa.set_title("Área analisada", fontsize=9, loc="left", pad=2)

    ultimos = (
        resumo.assign(Recente=resumo.Em_2023 + resumo.Em_2024)
        .nlargest(6, "Recente")
        .iloc[::-1]
    )
    ax_barras.barh(
        ultimos.Municipio,
        ultimos.Em_2023,
        label="2023",
        color="#D8E1FC",
        edgecolor=cor,
        linewidth=0.5,
        hatch="//",
        height=0.57,
    )
    ax_barras.barh(
        ultimos.Municipio,
        ultimos.Em_2024,
        left=ultimos.Em_2023,
        label="2024",
        color=cor,
        height=0.57,
    )
    for i, n in enumerate(ultimos.Recente):
        ax_barras.annotate(
            str(n),
            (n, i),
            xytext=(4, 0),
            textcoords="offset points",
            va="center",
            fontsize=8,
        )
    ax_barras.set_xlim(0, 1.17 * ultimos.Recente.max())
    ax_barras.set_xlabel("Atropelamentos atribuídos", fontsize=9)
    ax_barras.tick_params(axis="both", labelsize=8, length=0)
    ax_barras.spines["left"].set_visible(False)
    ax_barras.grid(axis="x", color=GRELHA, linewidth=0.6)
    ax_barras.set_axisbelow(True)
    ax_barras.legend(
        loc="lower right", bbox_to_anchor=(1, 1), ncol=2, fontsize=8, borderaxespad=0
    )
    fig.subplots_adjust(left=0.02, right=0.99, bottom=0.17, top=0.89, wspace=0.55)
    return fig


def figura_locais(prioridade, pontos, vias, rua_curta, cor, destaque):
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.patches import Circle

    fig, eixos = plt.subplots(2, 2, figsize=(5.8, 4.75))
    cores = {
        "Outras passadeiras": "#808782",
        "Paragens": cor,
        "Escolas": "#746D9D",
        "Atividade": "#8A6A39",
    }
    for pos, (ax, (local, row)) in enumerate(
        zip(eixos.ravel(), prioridade.iterrows()), 1
    ):
        perto = pontos[local]
        ax.set(xlim=(-108, 108), ylim=(-108, 108), aspect="equal")
        ax.axis("off")
        ax.add_patch(
            Circle(
                (0, 0),
                100,
                facecolor="#F8F6F0",
                edgecolor="#A4A29A",
                linestyle="--",
                linewidth=0.7,
            )
        )
        segmentos = vias[vias.local.eq(local)]
        for via in segmentos.itertuples():
            x, y = np.asarray(via.geometry.coords).T - np.array([[row.X], [row.Y]])
            peonal = via.tipo in {"footway", "pedestrian", "path", "steps", "cycleway"}
            ax.plot(
                x,
                y,
                color="#D8D5CA" if peonal else "#BDB5A6",
                lw=0.52 if peonal else 1.45,
                zorder=1.5,
            )
        xy_grupo = perto["passadeiras"][perto["grupo"]]
        xy_outros = perto["passadeiras"][~perto["grupo"]]
        ax.scatter(
            *perto["atividade"].T,
            marker="+",
            s=13,
            color=cores["Atividade"],
            alpha=0.8,
            linewidths=0.65,
        )
        ax.scatter(
            *perto["escolas"].T, s=7, color=cores["Escolas"], alpha=0.7, linewidths=0
        )
        ax.scatter(
            *xy_outros.T,
            s=18,
            facecolors="none",
            edgecolors=cores["Outras passadeiras"],
            linewidths=0.85,
        )
        ax.scatter(
            *perto["paragens"].T,
            s=18,
            marker="s",
            color=cores["Paragens"],
            edgecolors="white",
            linewidths=0.4,
        )
        ax.scatter(
            *xy_grupo.T,
            s=29,
            marker="D",
            color=destaque,
            edgecolors="white",
            linewidths=0.55,
            zorder=5,
        )
        ax.scatter(
            0,
            0,
            s=61,
            marker="D",
            facecolors="none",
            edgecolors=destaque,
            linewidths=0.75,
            zorder=6,
        )
        celulas = perto["acidentes"]
        for grave, marcador, cor_caso in [
            (False, "o", AZUL_ISCTE),
            (True, "^", RISCO),
        ]:
            for afastado in (False, True):
                casos = celulas[celulas.Grave.eq(grave) & celulas.Afastado.eq(afastado)]
                lado = -5 if afastado else 5
                altura = 5 if grave else -5
                ax.scatter(
                    casos.X + lado,
                    casos.Y + altura,
                    s=13 + 11 * casos.Casos,
                    marker=marcador,
                    facecolor="white" if afastado else cor_caso,
                    edgecolor=cor_caso,
                    linewidth=0.75,
                    alpha=0.93,
                    zorder=7,
                )
        ax.set_title(
            "\n".join(
                textwrap.wrap(f"{pos}. {rua_curta(row.via_nome, row.Municipio)}", 31)
            ),
            loc="left",
            fontsize=8,
            pad=3,
        )
        ax.annotate("N ↑", (92, 82), ha="right", color="#4C514E", fontsize=8)
        ax.plot([-100, -50], [-96, -96], color="#4C514E", lw=1)
        ax.text(-75, -93, "50 m", ha="center", va="bottom", color="#4C514E", fontsize=7)
        nomes = (
            segmentos.loc[segmentos.rua.ne("") & segmentos.rua.ne(row.via_nome), "rua"]
            .value_counts()
            .index[:1]
        )
        if len(nomes):
            ax.text(
                0,
                -107,
                nomes[0],
                ha="center",
                va="top",
                color="#4C514E",
                fontsize=7,
                clip_on=False,
            )
    for ax in eixos.ravel()[len(prioridade) :]:
        ax.axis("off")
    legenda = [
        ("Grupo prioritário", "D", destaque),
        ("Outras passadeiras", "o", cores["Outras passadeiras"]),
        ("Paragens", "s", cor),
        ("Contorno de escola", ".", cores["Escolas"]),
        ("Comércio e serviços", "+", cores["Atividade"]),
    ]
    marcadores = [
        Line2D(
            [0],
            [0],
            marker=m,
            color=c,
            label=nome,
            linestyle="none",
            markersize=5,
            markerfacecolor=(c if nome != "Outras passadeiras" else "none"),
        )
        for nome, m, c in legenda
    ]
    marcadores += [
        Line2D(
            [0],
            [0],
            marker="o",
            color=AZUL_ISCTE,
            linestyle="none",
            label="Acidente sem caso grave",
            markersize=4,
        ),
        Line2D(
            [0],
            [0],
            marker="^",
            color=RISCO,
            linestyle="none",
            label="Com caso grave",
            markersize=4,
        ),
        Line2D(
            [0],
            [0],
            marker="o",
            color=AZUL_ISCTE,
            markerfacecolor="white",
            linestyle="none",
            label="Acidente a mais de 20 m",
            markersize=4,
        ),
    ]
    fig.legend(
        handles=marcadores,
        loc="lower center",
        ncol=3,
        fontsize=7.4,
        columnspacing=1.0,
        handletextpad=0.28,
    )
    fig.subplots_adjust(
        left=0.09, right=0.96, bottom=0.145, top=0.92, wspace=0.3, hspace=0.37
    )
    return fig


def orienta_pares(condutores):
    """Um registo por colisão, com o carro mais velho primeiro e os empates por ordem original."""
    base = condutores.sort_values(
        [ID, "Idade_carro"], ascending=[True, False], kind="stable"
    )
    velho, novo = base.iloc[::2].reset_index(drop=True), base.iloc[1::2].reset_index(
        drop=True
    )
    if not velho[ID].equals(novo[ID]) or not velho[ID].is_unique:
        raise ValueError("A comparação exige dois condutores por colisão.")
    return velho, novo


def descreve_pares(condutores):
    velho, novo = orienta_pares(condutores)
    return pd.DataFrame(
        {
            "Ano": velho.Ano,
            "Diferença": velho.Idade_carro - novo.Idade_carro,
            "Grave_antigo": velho.Grave,
            "Grave_recente": novo.Grave,
            "Morte_antigo": velho.Lesao.eq("Morto"),
            "Morte_recente": novo.Lesao.eq("Morto"),
            "Ambos_passageiros": velho.Tipo_veiculo.eq("Passageiros")
            & novo.Tipo_veiculo.eq("Passageiros"),
            "Ambos_cinto": velho.Acessorios.eq("Cinto de segurança")
            & novo.Acessorios.eq("Cinto de segurança"),
            "Contraste_extremo": velho.Idade_carro.ge(20) & novo.Idade_carro.le(4),
        },
        index=velho.index,
    ).set_axis(velho[ID], axis="index")


def risco_em_pares(pares, *, morte=False):
    """IC percentil por colisão para a diferença absoluta, em pontos percentuais."""
    nomes = (
        ("Morte_antigo", "Morte_recente")
        if morte
        else ("Grave_antigo", "Grave_recente")
    )
    velho, novo = (pares[n].to_numpy(dtype=bool) for n in nomes)
    n = len(pares)
    if n == 0:
        return dict.fromkeys(
            [
                "Pares",
                "Nenhum",
                "Só antigo",
                "Só recente",
                "Ambos",
                "Antigo (%)",
                "Recente (%)",
                "Diferença (p.p.)",
                "IC inf.",
                "IC sup.",
            ],
            np.nan,
        ) | {"Pares": 0}
    comuns = np.asarray(
        [sum(~velho & ~novo), sum(velho & ~novo), sum(~velho & novo), sum(velho & novo)]
    )
    rng = np.random.default_rng(SEMENTE)
    simulacao = rng.multinomial(n, comuns / n, size=20000)
    intervalo = np.quantile(
        100 * (simulacao[:, 1] - simulacao[:, 2]) / n, [0.025, 0.975]
    )
    return {
        "Pares": n,
        "Nenhum": int(comuns[0]),
        "Só antigo": int(comuns[1]),
        "Só recente": int(comuns[2]),
        "Ambos": int(comuns[3]),
        "Antigo (%)": 100 * velho.mean(),
        "Recente (%)": 100 * novo.mean(),
        "Diferença (p.p.)": 100 * (comuns[1] - comuns[2]) / n,
        "IC inf.": float(intervalo[0]),
        "IC sup.": float(intervalo[1]),
    }


def avalia_pares(discordantes, covariaveis):
    """Dado um caso grave por colisão, compara a forma da idade em anos posteriores."""
    velho, novo = orienta_pares(discordantes)
    idades = velho.Idade_carro.to_numpy(), novo.Idade_carro.to_numpy()
    diferencas = velho[covariaveis].to_numpy(dtype=float) - novo[covariaveis].to_numpy(
        dtype=float
    )
    y, anos = velho.Grave.to_numpy(dtype=bool), velho.Ano.to_numpy()
    linhas, perdas = [], {}
    for ano in (2023, 2024):
        treino, teste = anos < ano, anos == ano
        idades_treino = np.concatenate([a[treino] for a in idades])
        q1, q3 = np.quantile(idades_treino, [0.25, 0.75])
        a, b = (np.minimum(v, q3 + 1.5 * (q3 - q1)) for v in idades)
        spline = SplineTransformer(
            n_knots=4, degree=3, knots="uniform", include_bias=False
        )
        spline.fit(np.concatenate([a[treino], b[treino]])[:, None])
        cortes = np.array([5, 10, 15, 20])
        termo_idade = {
            "Ajuste sem idade": np.empty((len(y), 0)),
            "Ajuste com idade linear": ((a - b) / 10)[:, None],
            "Ajuste com classes de idade": (
                (a[:, None] >= cortes).astype(int) - (b[:, None] >= cortes).astype(int)
            ),
            "Ajuste com spline de idade": spline.transform(a[:, None])
            - spline.transform(b[:, None]),
        }
        previsoes = {"Probabilidade igual": np.full(teste.sum(), 0.5)}
        for nome, idade in termo_idade.items():
            x = np.column_stack([diferencas, idade])
            modelo = LogisticRegression(C=10, fit_intercept=False, max_iter=500)
            previsoes[nome] = modelo.fit(x[treino], y[treino]).predict_proba(x[teste])[
                :, 1
            ]
        observados = y[teste]
        for nome, pred in previsoes.items():
            perdas[nome] = -np.log(np.where(observados, pred, 1 - pred).clip(1e-15, 1))
            acertos = np.where(pred == 0.5, 0.5, (pred > 0.5) == observados).mean()
            linhas.append((ano, nome, len(observados), perdas[nome].mean(), acertos))

    resultados = pd.DataFrame(
        linhas,
        columns=["Ano", "Modelo", "Pares", "Perda logarítmica", "Proporção correta"],
    )
    val = resultados[
        (resultados.Ano == 2023) & resultados.Modelo.str.startswith("Ajuste com")
    ]
    melhor = val.sort_values("Perda logarítmica").Modelo.iloc[0]
    dif = perdas[melhor] - perdas["Ajuste sem idade"]
    rng = np.random.default_rng(SEMENTE)
    intervalo = np.quantile(
        rng.choice(dif, (5000, len(dif))).mean(axis=1), [0.025, 0.975]
    )
    return resultados, melhor, (float(dif.mean()), *intervalo)


def figura_diferencas(por_idade, cor):
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(5.8, 2.5))
    pos = np.arange(len(por_idade))[::-1]
    p = por_idade["Diferença (p.p.)"]
    erro = [p - por_idade["IC inf."], por_idade["IC sup."] - p]
    ax.errorbar(
        p, pos, xerr=erro, fmt="o", color=cor, markersize=5, capsize=3, linewidth=1.3
    )
    ax.axvline(0, color="#868680", linestyle="--", linewidth=0.8)
    ax.set_yticks(
        pos,
        [
            f"{nome} anos  ({fi(n)})"
            for nome, n in zip(por_idade.index, por_idade.Pares)
        ],
    )
    ax.set_xlabel(
        "Excesso de lesão grave no carro mais antigo (pontos percentuais)", fontsize=8.5
    )
    ax.tick_params(axis="both", labelsize=8, length=0)
    ax.spines["left"].set_visible(False)
    ax.grid(axis="x", color=GRELHA, linewidth=0.6)
    ax.set_axisbelow(True)
    eixo(ax, "x", ax.get_xticks(), 1, fontsize=8)
    ax.set_ylim(-0.55, len(por_idade) - 0.45)
    fig.subplots_adjust(left=0.325, right=0.98, bottom=0.25, top=0.96)
    return fig
