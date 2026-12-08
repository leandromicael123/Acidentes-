"""Testes de sensibilidade das passadeiras e dos pares de condutores."""

import numpy as np
import pandas as pd
from scipy.stats import chi2

from dados_modelos import CARAC_PASSADEIRAS, NA_PASSADEIRA, colisao_dois_condutores
from metodos import clogit, em_metros, logistica, nome_termo, vizinho, wald_firth

ID = "Id.Acidente"
AJUSTE_CONDUTORES = [
    "Mulher",
    "Jovem",
    "Idoso",
    "Sem_cinto",
    "Passageiros",
    "Sexo_desc",
    "Idade_desc",
    "Cinto_desc",
    "Tipo_desc",
]


def amostra_passadeiras(acidentes, peoes, passadeiras, nomes):
    """Aplica o filtro de cobertura descritivo e atribui cada acidente uma vez."""
    pontos = peoes.loc[peoes.Ano.ge(2013), [ID, "Accao", "Lesao"]].merge(
        acidentes[[ID, "Ponto", "lat", "lon", "Concelho"]],
        on=ID,
        validate="m:1",
    )
    pontos = pontos.loc[pontos.Ponto].copy()
    dist, indice = vizinho(
        passadeiras[["X", "Y"]].to_numpy(), em_metros(pontos.lon, pontos.lat)
    )
    pontos["Perto"] = dist <= 20
    pontos["g"] = passadeiras.g.to_numpy()[indice]
    qualidade = pontos.loc[pontos.Accao.isin(NA_PASSADEIRA)].groupby("Concelho").Perto
    cobertura = qualidade.agg(["size", "mean"])
    area = cobertura.index[cobertura["size"].ge(50) & cobertura["mean"].ge(0.7)]
    mapa = passadeiras.loc[passadeiras.Municipio.isin([nomes[c] for c in area])].copy()
    perto = pontos.loc[pontos.Perto & pontos.Concelho.isin(area)].drop_duplicates(ID)
    mapa["n_atrop"] = mapa.g.map(perto.g.value_counts()).fillna(0).astype(int)
    return mapa.reset_index(drop=True)


def ligeiros_com_idade(condutores):
    """Calcula a idade observada e a idade limitada na mesma população de ligeiros."""
    ligeiros = condutores.loc[condutores.Categoria.eq("Automóvel ligeiro")].copy()
    matricula = ligeiros.Ano_matricula
    ligeiros["Valido"] = matricula.ge(1900) & matricula.le(ligeiros.Ano)
    ligeiros["Idade_carro"] = (ligeiros.Ano - matricula).where(ligeiros.Valido)
    quartis = ligeiros.Idade_carro.quantile([0.25, 0.75])
    limite = float(quartis[0.75] + 1.5 * (quartis[0.75] - quartis[0.25]))
    ligeiros["Idade_w"] = ligeiros.Idade_carro.clip(upper=limite)
    return ligeiros, limite


def pares_elegiveis(dados, ligeiros):
    """Seleciona colisões com dois ligeiros, sem peões e com desfecho conhecido."""
    ids = colisao_dois_condutores(dados["acid"], dados["cond"], dados["pe"])
    candidatos = ligeiros.loc[ligeiros[ID].isin(ids)].copy()
    dois = candidatos.groupby(ID)[ID].transform("size").eq(2)
    pares = candidatos.loc[dois].copy()
    pares["Parado"] = pares.Accoes.str.lower().eq("parado ou estacionado")
    elegivel = pares.Valido & pares.Lesao.notna() & ~pares.Parado
    pares = pares.loc[elegivel.groupby(pares[ID]).transform("all")].copy()
    pares["Grave"] = pares.Lesao.isin(["Morto", "Ferido grave"])
    return pares.sort_values([ID, "Grave"], ascending=[True, False], kind="stable")


def discordantes(pares, coluna_idade):
    """Conserva pares com um lesado grave e idades distintas na escala indicada."""
    tamanho = pares.groupby(ID)
    ids = tamanho.Grave.sum().eq(1) & tamanho[coluna_idade].nunique().gt(1)
    return pares.loc[pares[ID].isin(ids.index[ids])].copy()


def covariaveis_condutor(pares):
    """Codifica os atributos do condutor com as categorias usadas no ajuste."""
    idade = pares.Grupo_etario
    cinto = "Cinto de segurança"
    sem_cinto = "Sem uso de cinto/capacete"
    return pares.assign(
        Mulher=pares.Sexo.eq("Feminino"),
        Jovem=idade.isin(["15-17", "18-20", "21-24"]),
        Idoso=idade.isin(["65-69", "70-74", ">=75"]),
        Sem_cinto=pares.Acessorios.eq(sem_cinto),
        Passageiros=pares.Tipo_veiculo.eq("Passageiros"),
        Sexo_desc=pares.Sexo.isna(),
        Idade_desc=idade.isin(["sem grupo", "vários"]),
        Cinto_desc=~pares.Acessorios.isin([cinto, sem_cinto]),
        Tipo_desc=pares.Tipo_veiculo.isna(),
    )


def coeficientes(nome, resultado):
    """Exporta também a precisão e a estatística de Wald de cada coeficiente."""
    ic = np.asarray(resultado.conf_int())
    return pd.DataFrame(
        {
            "modelo": nome,
            "termo": [nome_termo(termo) for termo in resultado.params.index],
            "coeficiente": resultado.params.to_numpy(),
            "erro_padrao": resultado.bse.to_numpy(),
            "z_wald": resultado.tvalues.to_numpy(),
            "valor_p": resultado.pvalues.to_numpy(),
            "ic95_inf": ic[:, 0],
            "ic95_sup": ic[:, 1],
            "or": np.exp(resultado.params.to_numpy()),
            "or_ic95_inf": np.exp(ic[:, 0]),
            "or_ic95_sup": np.exp(ic[:, 1]),
        }
    )


def ajuste_passadeiras(mapa):
    """Compara ajustes logísticos aninhados nas mesmas passadeiras."""
    d = mapa.assign(Tem_atrop=mapa.n_atrop.gt(0).astype(int))
    completo = [*CARAC_PASSADEIRAS, "Concelho"]
    reduzido = [c for c in completo if c not in {"Vias", "Ilheu"}]
    ajustes = {
        nome: logistica("Tem_atrop ~ " + " + ".join(colunas), d)
        for nome, colunas in (("Completo", completo), ("Sem vias e ilhéu", reduzido))
    }
    a, b = ajustes.values()
    assert a.nobs == b.nobs == len(d)
    tabela = pd.concat(
        [coeficientes(n, m) for n, m in ajustes.items()], ignore_index=True
    )
    gl = int(a.df_model - b.df_model)
    lr = 2 * (a.llf - b.llf)
    met = pd.DataFrame(
        [
            {
                "modelo": n,
                "n": int(m.nobs),
                "com_acidente": int(d.Tem_atrop.sum()),
                "logverosimilhanca": m.llf,
                "aic": m.aic,
                "desvio": m.deviance,
                "gl_modelo": int(m.df_model),
                "convergiu": m.converged,
                "vias_omissas": int(d.Vias.eq("Sem informação").sum()),
                "ilheu_omisso": int(d.Ilheu.eq("Sem informação").sum()),
            }
            for n, m in ajustes.items()
        ]
    )
    teste = pd.DataFrame(
        [
            {
                "teste": "Razão de verosimilhanças",
                "hipotese_nula": "Coeficientes de vias e ilhéu iguais a zero",
                "estatistica": lr,
                "gl": gl,
                "valor_p": chi2.sf(lr, gl),
            }
        ]
    )
    return tabela, met, teste


def ajuste_tukey(pares, limite):
    """Compara as idades nas mesmas colisões e testa os empates reintroduzidos."""
    mesma_amostra = discordantes(pares, "Idade_w")
    sem_empates = discordantes(pares, "Idade_carro")
    cenarios = [
        ("Com Tukey", mesma_amostra, "Idade_w"),
        ("Sem Tukey, mesmos pares", mesma_amostra, "Idade_carro"),
        ("Sem Tukey, incluindo empates recuperados", sem_empates, "Idade_carro"),
    ]
    termos, met, testes = [], [], []
    for nome, base, coluna in cenarios:
        amostra = covariaveis_condutor(base).assign(Idade10=base[coluna] / 10)
        colunas = ["Idade10", *AJUSTE_CONDUTORES]
        y, grupos = amostra.Grave, amostra[ID]
        modelo = clogit(y, amostra[colunas], grupos)
        sem_idade = clogit(y, amostra[AJUSTE_CONDUTORES], grupos)
        wald, p_idade = wald_firth(modelo, ['Idade10'])
        termos.append(coeficientes(nome, modelo))
        met.append(
            {
                "modelo": nome,
                "pares": grupos.nunique(),
                "condutores": len(amostra),
                "limite_referencia_anos": limite,
                "veiculos_acima_do_limite": int(amostra.Idade_carro.gt(limite).sum()),
                "logverosimilhanca": modelo.llf,
                "logverosimilhanca_sem_idade": sem_idade.llf,
                "numero_coeficientes": len(colunas),
                "aic": modelo.aic,
                "estimador": "Firth",
                "logverosimilhanca_penalizada": modelo.penalized_llf,
            }
        )
        testes.append(
            {
                "modelo": nome,
                "teste": "Wald para a idade (Firth)",
                "hipotese_nula": "Coeficiente da idade igual a zero",
                "estatistica": wald,
                "gl": 1,
                "valor_p": p_idade,
            }
        )
    return pd.concat(termos, ignore_index=True), pd.DataFrame(met), pd.DataFrame(testes)
