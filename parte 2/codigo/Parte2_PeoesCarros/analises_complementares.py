"""Validação anual das taxas municipais e análise conjunta dos dois veículos."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.optimize import minimize
from scipy.stats import nbinom
from threadpoolctl import threadpool_limits

from populacao import ESCALA, pessoas_ano
from preparacao import carrega
from sensibilidade import (
    AJUSTE_CONDUTORES,
    ID,
    covariaveis_condutor,
    ligeiros_com_idade,
    pares_elegiveis,
)


RAIZ = Path(__file__).resolve().parents[2]
SAIDA = RAIZ / "outputs/validacao/complementos"


def taxas_municipais(raiz=RAIZ):
    """Estima a distribuição de taxas com 2023 e avalia as listas em 2024."""
    pasta = raiz / "outputs/analise/quadros"
    tabela = pd.read_csv(pasta / "57_concelhos.csv", dtype={"DTMN": str})
    tabela = tabela.set_index("DTMN", verify_integrity=True).sort_index()
    populacao = pd.read_csv(
        raiz / "dados/ine/populacao_municipal_ine.csv", dtype={"DTMN": str}
    )
    exposicao = pessoas_ano(populacao, tabela.index, chave="DTMN")
    if not np.allclose(exposicao[[2023, 2024]].sum(axis=1), tabela["Pessoa-anos"]):
        raise ValueError("Os denominadores anuais divergem dos publicados.")
    base = tabela[["Municipio", "Território", "Em 2023", "Em 2024"]].copy()
    for ano in (2023, 2024):
        base[f"pessoas_ano_{ano}"] = exposicao[ano]
        base[f"taxa_{ano}"] = ESCALA * base[f"Em {ano}"] / exposicao[ano]
    contagem = base["Em 2023"]
    exposta = exposicao[2023] / ESCALA

    def menos_log_verosimilhanca(parametros):
        forma, media = np.exp(parametros)
        prob = forma / (forma + media * exposta)
        return -nbinom.logpmf(contagem, forma, prob).sum()

    ajuste = minimize(
        menos_log_verosimilhanca,
        np.log([2, contagem.sum() / exposta.sum()]),
        method="Nelder-Mead",
        options={"xatol": 1e-8, "fatol": 1e-8},
    )
    if not ajuste.success:
        raise RuntimeError(ajuste.message)
    forma, media = np.exp(ajuste.x)
    base["taxa_eb_2023"] = (forma + contagem) / (forma / media + exposta)
    # O código INE resolve eventuais empates de forma determinística.
    listas = []
    for coluna in ["Em 2023", "taxa_2023", "taxa_eb_2023"]:
        ordem = base[coluna].rank(method="first", ascending=False).astype(int)
        base[f"ordem_{coluna}"] = ordem
        for k in (10, 20):
            top = base.loc[ordem.le(k)]
            soma = top["Em 2024"].sum()
            listas.append({
                "criterio_2023": coluna, "k": k, "acidentes_2024": soma,
                "pessoas_ano_2024": top.pessoas_ano_2024.sum(),
                "taxa_2024": ESCALA * soma / top.pessoas_ano_2024.sum(),
                "mediana_taxas_2024": top.taxa_2024.median(),
                "fracao_casos_2024": soma / base["Em 2024"].sum(),
            })
    parametros = pd.DataFrame([{
        "concelhos": len(base), "ano_ajuste": 2023, "ano_teste": 2024,
        "gamma_forma": forma, "gamma_taxa": forma / media,
        "media_taxas_por_100_mil": media, "log_verosimilhanca": -ajuste.fun,
    }])
    erros = []
    previsoes = {
        "Média nacional de 2023": contagem.sum() / exposta.sum(),
        "Taxa bruta de 2023": base.taxa_2023,
        "Taxa EB de 2023": base.taxa_eb_2023,
    }
    for criterio, previsto in previsoes.items():
        erro = (previsto - base.taxa_2024).abs()
        erros.append({
            "criterio": criterio, "ano_teste": 2024,
            "erro_absoluto_medio_taxa": erro.mean(),
            "erro_absoluto_medio_ponderado_populacao": np.average(
                erro, weights=base.pessoas_ano_2024
            ),
        })
    return base.reset_index(), pd.DataFrame(listas), parametros, pd.DataFrame(erros)


def condutores_ausentes(dados):
    """Conta por ano e gravidade os acidentes sem ficha de condutor ligada."""
    acid = dados["acid"]
    base = acid[["Ano", "Grave"]].assign(sem_condutor=~acid[ID].isin(dados["cond"][ID]))
    tabela = base.groupby(["Ano", "Grave"]).sem_condutor.agg(
        acidentes="size", sem_condutor="sum"
    )
    tabela["percentagem"] = 100 * tabela.sem_condutor / tabela.acidentes
    return tabela.reset_index()


def idades_dos_veiculos(dados):
    """Estima associações por década e o contraste com covariância por acidente."""
    ligeiros, limite = ligeiros_com_idade(dados["cond"])
    pares = covariaveis_condutor(pares_elegiveis(dados, ligeiros))
    por_acidente = pares.groupby(ID)
    if not por_acidente.size().eq(2).all():
        raise ValueError("A idade do outro veículo exige exatamente dois condutores.")
    pares["Proprio"] = pares.Idade_w / 10
    pares["Outro"] = por_acidente.Proprio.transform("sum") - pares.Proprio
    base = pares[["Proprio", "Outro", *AJUSTE_CONDUTORES]].astype(float)
    anos = pd.get_dummies(pares.Ano, prefix="ano", drop_first=True, dtype=float)
    resultados = []
    for nome, termos in [("Ajuste do ZIP", base), ("Com ano do acidente", base.join(anos))]:
        termos = sm.add_constant(termos)
        modelo = sm.GLM(pares.Grave.astype(int), termos, family=sm.families.Binomial())
        ajuste = modelo.fit(cov_type="cluster", cov_kwds={"groups": pares[ID]})
        if not ajuste.converged or np.linalg.matrix_rank(termos) != termos.shape[1]:
            raise RuntimeError(f"Ajuste sem convergência ou sem posto completo: {nome}")
        contrastes = {col: {col: 1} for col in termos.columns}
        contrastes["Proprio menos Outro"] = {"Proprio": 1, "Outro": -1}
        for rotulo, pesos in contrastes.items():
            vetor = [pesos.get(col, 0) for col in termos]
            teste = ajuste.t_test(vetor)
            beta = teste.effect.item()
            inferior, superior = teste.conf_int().ravel()
            resultados.append({
                "modelo": nome, "termo": rotulo, "colisoes": por_acidente.ngroups,
                "condutores": len(pares), "graves": int(pares.Grave.sum()),
                "limite_idade_anos": limite, "beta": beta,
                "erro_padrao": teste.sd.item(), "wald_z": teste.tvalue.item(),
                "valor_p": teste.pvalue.item(), "or": np.exp(beta),
                "ic95_inf": np.exp(inferior), "ic95_sup": np.exp(superior),
                "log_verosimilhanca": ajuste.llf, "convergiu": ajuste.converged,
            })
    return pd.DataFrame(resultados)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ansr", type=Path, required=True)
    args = parser.parse_args()
    SAIDA.mkdir(parents=True, exist_ok=True)
    municipios, listas, parametros, erros = taxas_municipais()
    with threadpool_limits(limits=4):
        dados = carrega(args.ansr)
        tabelas = {
            "taxas_municipais": municipios, "listas_municipais": listas,
            "ajuste_taxas": parametros, "erros_taxas": erros,
            "idades_dos_veiculos": idades_dos_veiculos(dados),
            "condutores_ausentes": condutores_ausentes(dados),
        }
    for nome, tabela in tabelas.items():
        tabela.to_csv(SAIDA / f"{nome}.csv", index=False)


if __name__ == "__main__":
    main()
