"""Ligação entre peão e veículo e sensibilidade à exclusão de colisões sem vítimas."""

import numpy as np
import pandas as pd
import patsy
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy.special import expit

from dados_modelos import NA_PASSADEIRA

ID = "Id.Acidente"
GRAVES = ("Morto", "Ferido grave")
LESOES = (*GRAVES, "Ferido leve", "Ferido ligeiro", "Ileso")
IDADES = ["0 a 4", "5 a 9", "10 a 19", "20 ou mais"]


def grupo_idade(s):
    jovem = ("<=5", "6-9", "10-14")
    idoso = ("65-69", "70-74", ">=75")
    grupo = pd.Series("15 a 64", index=s.index)
    grupo.loc[s.isin(jovem)] = "0 a 14"
    grupo.loc[s.isin(idoso)] = "65 ou mais"
    grupo.loc[
        s.isna() | s.isin(["sem grupo", "vários", "Não definido", "Não Def."])
    ] = "Desconhecido"
    return grupo


def liga_veiculo(acid, cond, pe, contagem_2024=None):
    """Conserva os boletins de atropelamento de peões com um só registo de veículo."""
    reg = acid[
        acid.Natureza.str.contains(r"^Atropelamento.*pe", case=False, na=False)
    ].copy()
    peoes = pe[pe[ID].isin(reg[ID]) & pe.Lesao.isin(LESOES)].copy()
    unico = cond.loc[
        ~cond[ID].duplicated(keep=False),
        [ID, "Categoria", "Tipo_veiculo", "Ano_matricula"],
    ]
    invalidos = []
    auditoria_2024 = None
    if contagem_2024 is not None:
        ids = pd.Index(reg.loc[reg.Ano.eq(2024), ID]).intersection(unico[ID])
        oficiais = contagem_2024.reindex(ids)
        auditoria_2024 = (
            len(ids),
            int(oficiais.notna().sum()),
            int(oficiais.eq(1).sum()),
        )
        invalidos = oficiais.index[oficiais.notna() & oficiais.ne(1)]
    base = peoes.merge(
        unico[~unico[ID].isin(invalidos)], on=ID, how="inner", validate="m:1"
    )
    base = base.merge(
        reg[
            [
                ID,
                "Distrito",
                "Concelho",
                "Luminosidade",
                "Factores_Atmosféricos",
                "Velocidade_geral",
                "Localizações",
            ]
        ],
        on=ID,
        how="left",
        validate="m:1",
    )
    ligeiros = base[base.Categoria.eq("Automóvel ligeiro")].copy()
    idade = ligeiros.Ano - ligeiros.Ano_matricula
    ligeiros["Idade"] = idade.where(ligeiros.Ano_matricula.ge(1900) & idade.ge(0))
    leve = ligeiros[ligeiros.Tipo_veiculo.eq("Passageiros")].copy()
    etapas = [
        ("Peões com desfecho registado", peoes),
        ("Um veículo registado no boletim", base),
        ("Automóvel ligeiro", ligeiros),
        ("Ligeiro de passageiros", leve),
        ("Ligeiro de passageiros com matrícula válida", leve[leve.Idade.notna()]),
    ]
    fluxo = pd.DataFrame(
        [
            (nome, len(tab), tab[ID].nunique(), int(tab.Lesao.isin(GRAVES).sum()))
            for nome, tab in etapas
        ],
        columns=["Seleção", "Peões", "Acidentes", "Graves"],
    )
    return ligeiros, fluxo, auditoria_2024


def base_modelo(dados):
    d = dados[dados.Idade.notna()].copy()
    d["Grave"] = d.Lesao.isin(GRAVES).astype(int)
    d["Idade10"] = d.Idade / 10
    d["Faixa_carro"] = pd.cut(d.Idade, [-1, 4, 9, 19, np.inf], labels=IDADES)
    d["Idade_peao"] = grupo_idade(d.Grupo_etario)
    d["Sexo_peao"] = d.Sexo.where(
        d.Sexo.isin(["Feminino", "Masculino"]), "Desconhecido"
    )
    d["Na_passadeira"] = np.where(
        d.Accao.isna(),
        "Desconhecido",
        np.where(d.Accao.isin(NA_PASSADEIRA), "Sim", "Não"),
    )
    d["Luz"] = d.Luminosidade.fillna("Desconhecida")
    d["Tempo"] = np.where(
        d["Factores_Atmosféricos"].isna(),
        "Desconhecido",
        np.where(
            d["Factores_Atmosféricos"].str.contains("chuva|chuv", case=False, na=False),
            "Chuva",
            "Restantes",
        ),
    )
    d["Limite"] = (
        pd.cut(
            d.Velocidade_geral,
            [0, 50, 90, np.inf],
            labels=["Até 50", "51 a 90", "Mais de 90"],
        )
        .astype(object)
        .fillna("Desconhecido")
    )
    d["Meio"] = d["Localizações"].fillna("Desconhecido")
    return d


AJUSTE = "C(Ano) + C(Distrito) + C(Idade_peao) + C(Sexo_peao) + C(Na_passadeira) + C(Luz) + C(Tempo) + C(Limite) + C(Meio)"


def ajusta(formula, d, nome):
    from exportacao_analise import regista_modelo

    modelo = smf.glm(formula, data=d, family=sm.families.Binomial())
    if nome in ("Apenas 2023–2024", "Apenas 2024"):
        from firth_peoes import ajusta_firth_peoes
        # A separação nos níveis raros torna inválida a inferência ML recente.
        # Mantêm-se todos os fatores e o agrupamento por acidente.
        try:
            res = ajusta_firth_peoes(modelo, d[ID])
        except RuntimeError:
            res = ajusta_firth_peoes(modelo, d[ID], "trust-exact")
        familia = "Logística por peão (Firth)"
    else:
        res = modelo.fit(cov_type="cluster", cov_kwds={"groups": d[ID]})
        familia = "Logística por peão"
    return regista_modelo(res, familia, especificacao=f"{nome}. {formula}")


def linha_or(nome, ajuste, termo, d):
    baixo, alto = np.exp(ajuste.conf_int().loc[termo])
    return (nome, len(d), int(d.Grave.sum()), np.exp(ajuste.params[termo]), baixo, alto)


def diferencia_riscos(res, d, baixa=5, alta=15):
    """Diferença marginal padronizada na amostra, com IC pelo método delta."""
    betas = res.params.to_numpy()
    cov = res.cov_params().to_numpy()
    margens = []
    for idade in (baixa, alta):
        x = patsy.build_design_matrices(
            [res.model.data.design_info],
            d.assign(Idade10=idade / 10),
            return_type="dataframe",
        )[0].to_numpy()
        p = expit(x @ betas)
        margens.append((p.mean(), np.mean(x * (p * (1 - p))[:, None], axis=0)))
    (p0, g0), (p1, g1) = margens
    g = g1 - g0
    dif = p1 - p0
    erro = np.sqrt(g @ cov @ g)
    from scipy.stats import norm
    from exportacao_analise import regista_teste

    regista_teste(
        "Wald da diferença padronizada",
        dif / erro,
        2 * norm.sf(abs(dif / erro)),
        familia="gravidade_peao",
        n=len(d),
        nulo=0,
        estimativa_pp=100 * dif,
        ic95_inf=100 * (dif - 1.96 * erro),
        ic95_sup=100 * (dif + 1.96 * erro),
    )
    return dict(
        idade_menor=baixa,
        idade_maior=alta,
        risco_menor=100 * p0,
        risco_maior=100 * p1,
        diferenca=100 * dif,
        inferior=100 * (dif - 1.96 * erro),
        superior=100 * (dif + 1.96 * erro),
    )


def testa_idade(ligeiros):
    leves = base_modelo(ligeiros[ligeiros.Tipo_veiculo.eq("Passageiros")])
    ajuste = ajusta(
        "Grave ~ Idade10 + " + AJUSTE, leves, "Ajustado, ligeiros de passageiros"
    )
    bruto = ajusta("Grave ~ Idade10", leves, "Sem ajuste")
    linhas = [
        linha_or("Sem ajuste", bruto, "Idade10", leves),
        linha_or("Ajustado, ligeiros de passageiros", ajuste, "Idade10", leves),
    ]
    for rotulo, d in (
        ("Apenas 2023–2024", leves[leves.Ano.ge(2023)]),
        ("Apenas 2024", leves[leves.Ano.eq(2024)]),
        ("Idade até 40 anos", leves[leves.Idade.le(40)]),
        ("Todos os tipos de ligeiro", base_modelo(ligeiros)),
    ):
        resultado = ajusta("Grave ~ Idade10 + " + AJUSTE, d, rotulo)
        linhas.append(linha_or(rotulo, resultado, "Idade10", d))
    tab = (
        leves.groupby("Faixa_carro", observed=True)
        .agg(Peões=("Grave", "size"), Graves=("Grave", "sum"))
        .reset_index()
    )
    tab["Graves (%)"] = 100 * tab.Graves.div(tab.Peões)
    return (
        tab,
        pd.DataFrame(
            linhas,
            columns=[
                "Análise",
                "Peões",
                "Graves",
                "OR por 10 anos",
                "IC inf.",
                "IC sup.",
            ],
        ),
        diferencia_riscos(ajuste, leves),
    )


def sensibilidade_sem_vitimas(risco, proporcoes=(0, 0.5, 1, 2, 4)):
    """Cenários aditivos de pares em que nenhum dos condutores tem lesão grave."""
    n = int(risco["Pares"])
    antigo = risco["Só antigo"] + risco["Ambos"]
    recente = risco["Só recente"] + risco["Ambos"]
    linhas = []
    for prop in proporcoes:
        m = round(prop * n)
        total = n + m
        linhas.append(
            (
                m,
                total,
                100 * antigo / total,
                100 * recente / total,
                100 * (antigo - recente) / total,
                antigo / recente,
                risco["Só antigo"] / risco["Só recente"],
            )
        )
    return pd.DataFrame(
        linhas,
        columns=[
            "Pares acrescentados",
            "Pares no cenário",
            "Antigo (%)",
            "Recente (%)",
            "Diferença (p.p.)",
            "Razão de riscos",
            "OR discordante bruto",
        ],
    )
