"""Reconciliação das linhas e dos escalões etários nos ficheiros ANSR.

Em 2010–2019, «Nomeoutrosfactores» pode desdobrar uma observação em várias
linhas. A identidade usada aqui conserva TODOS os restantes campos da fonte,
incluindo as contagens etárias. Não se deduplica a projeção de preditores.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd


PREFIXO_IDADE = "Condutor_Gr.Etario"
ESCALOES = (
    "<=5", "6-9", "10-14", "15-17", "18-20", "21-24", "25-29",
    "30-34", "35-39", "40-44", "45-49", "50-54", "55-59", "60-64",
    "65-69", "70-74", ">=75", "Não_Def.",
)
COLUNA_60_64 = f"{PREFIXO_IDADE}(60-64)"
FATOR_MULTIVALOR = "Nomeoutrosfactores"


@dataclass
class AuditoriaCondutores:
    """Tabela reconciliada e evidência da transformação, sem alterar a fonte."""

    tabela: pd.DataFrame
    resumo: dict
    lesoes: pd.DataFrame
    correspondencias: pd.DataFrame


def reconcilia_condutores(tabela, ano):
    """Consolida os fatores repetidos e identifica a lacuna estrutural 60–64.

    O escalão ausente é inferido apenas quando todos os outros indicadores,
    incluindo «Não definido», valem zero e 60–64 é a única coluna em falta.
    Trata-se de reconstrução por exclusão, não de uma idade observada. A coluna
    «Idade_60_64_inferida» permite repetir os ajustes tratando estes casos como
    idade desconhecida. Os campos etários são contagens: uma linha com soma
    superior a um é expandida no número de condutores indicado na fonte.
    """
    x = tabela.copy()
    chaves = [c for c in x.columns if c != FATOR_MULTIVALOR]
    repetida = x.duplicated(chaves, keep="first")
    # Nos ficheiros recentes a chave inclui o identificador do veículo.
    grupo = x.groupby(chaves, dropna=False, sort=False).ngroup()
    linhas = pd.Series(range(2 if ano != 2023 else 3,
                             len(x) + (2 if ano != 2023 else 3)), index=x.index)
    primeira = linhas.groupby(grupo).transform("min")
    correspondencias = pd.DataFrame({
        "ano": ano,
        "linha_excel": linhas[repetida],
        "linha_excel_conservada": primeira[repetida],
        "motivo": "Mesmo registo; outros fatores desdobrados",
    }).reset_index(drop=True)
    lesoes = (
        pd.DataFrame({
            "lesao": x["Lesões_a_30_dias"].fillna("Sem informação"),
            "repetida": repetida,
        })
        .groupby("lesao", dropna=False)
        .agg(linhas_antes=("repetida", "size"),
             linhas_repetidas=("repetida", "sum"))
        .reset_index()
    )
    lesoes.insert(0, "ano", ano)
    lesoes["linhas_depois"] = lesoes.linhas_antes - lesoes.linhas_repetidas
    lesoes["percentagem_repetida"] = (
        100 * lesoes.linhas_repetidas / lesoes.linhas_antes
    )
    if FATOR_MULTIVALOR in x and repetida.any():
        varios = grupo.isin(grupo.loc[repetida])
        fatores = x.loc[varios].groupby(grupo[varios])[FATOR_MULTIVALOR].agg(
            lambda s: " | ".join(sorted(set(s.dropna().astype(str))))
        )
        x.loc[varios, FATOR_MULTIVALOR] = grupo[varios].map(fatores)
    x = x.loc[~repetida].copy()
    x["Linha_fonte"] = linhas.loc[x.index]
    esperadas = {f"{PREFIXO_IDADE}({e})" for e in ESCALOES}
    existentes = {c for c in tabela if c.startswith(PREFIXO_IDADE + "(")}
    faltam = esperadas - existentes
    if faltam and faltam != {COLUNA_60_64}:
        raise ValueError(f"Esquema etário inesperado em {ano}: {sorted(faltam)}")
    indicadores = x[sorted(existentes)].apply(pd.to_numeric, errors="raise")
    if indicadores.isna().any().any() or (indicadores < 0).any().any():
        raise ValueError(f"Indicadores etários inválidos em {ano}")
    if not np.equal(indicadores, np.floor(indicadores)).all().all():
        raise ValueError(f"Contagens etárias não inteiras em {ano}")
    definidos = indicadores[[c for c in indicadores if "Não_Def" not in c]]
    soma_original = definidos.sum(axis=1)
    nomes = np.array([c.split("(", 1)[1].rstrip(")") for c in definidos])
    x["Grupo_etario_original"] = np.where(
        soma_original.eq(1), nomes[definidos.to_numpy().argmax(axis=1)],
        np.where(soma_original.eq(0), "sem grupo", "vários"),
    )
    inferida = indicadores.sum(axis=1).eq(0) & bool(faltam)
    if faltam:
        x[COLUNA_60_64] = inferida.astype(int)
    x["Idade_60_64_inferida"] = inferida
    x["Origem_idade"] = inferida.map({
        True: "60–64 por exclusão; coluna ausente na fonte",
        False: "Indicadores presentes na fonte",
    })
    resumo = {
        "ano": ano,
        "linhas_antes": len(tabela),
        "repetidas_todos_campos": int(tabela.duplicated().sum()),
        "linhas_repetidas_outros_fatores": int(repetida.sum()),
        "linhas_depois_consolidacao": len(x),
        "coluna_60_64_presente_na_fonte": not bool(faltam),
        "idade_60_64_inferida": int(inferida.sum()),
        "indicadores_etarios_agregados_ou_multiplos": int(
            indicadores.sum(axis=1).gt(1).sum()
        ),
    }
    colunas = [f"{PREFIXO_IDADE}({e})" for e in ESCALOES]
    contagens = x[colunas].to_numpy(dtype=int)
    pessoa_linha, escalao = np.nonzero(contagens)
    repeticoes = contagens[pessoa_linha, escalao]
    pessoa_linha = np.repeat(pessoa_linha, repeticoes)
    escalao = np.repeat(escalao, repeticoes)
    # Um registo sem qualquer contagem nos ficheiros recentes continua presente,
    # com idade desconhecida; não se presume que pertença aos 60–64.
    sem_contagem = np.flatnonzero(contagens.sum(axis=1) == 0)
    pessoa_linha = np.concatenate([pessoa_linha, sem_contagem])
    escalao = np.concatenate([escalao, np.full(len(sem_contagem), -1)])
    ordem = np.argsort(pessoa_linha, kind="stable")
    pessoa_linha, escalao = pessoa_linha[ordem], escalao[ordem]
    pessoas = x.iloc[pessoa_linha].reset_index(drop=True)
    unitarias = np.zeros((len(pessoas), len(colunas)), dtype=int)
    conhecidas = escalao >= 0
    unitarias[np.flatnonzero(conhecidas), escalao[conhecidas]] = 1
    pessoas[colunas] = unitarias
    pessoas["Pessoas_na_linha_fonte"] = np.maximum(
        contagens.sum(axis=1), 1
    )[pessoa_linha]
    pessoas["Pessoa_na_linha"] = (
        pessoas.groupby("Linha_fonte", sort=False).cumcount() + 1
    )
    resumo["condutores_apos_expansao"] = len(pessoas)
    resumo["condutores_adicionais_contagens"] = len(pessoas) - len(x)
    return AuditoriaCondutores(pessoas, resumo, lesoes, correspondencias)
