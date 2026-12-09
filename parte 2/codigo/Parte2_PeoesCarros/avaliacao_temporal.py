"""Compara modelos nas duas perguntas, com validação em 2023 e teste em 2024."""

import argparse
import math
from pathlib import Path

import numpy as np
import pandas as pd
from catboost import CatBoostClassifier, CatBoostRegressor
from scipy.spatial import cKDTree
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import (
    HistGradientBoostingClassifier,
    HistGradientBoostingRegressor,
)
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, PoissonRegressor
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, SplineTransformer, StandardScaler
from threadpoolctl import threadpool_limits
from xgboost import XGBClassifier

from diagnosticos_modelos import diagnosticos_agregados, importancia_por_permutacao
from dados_modelos import (
    CARAC_PASSADEIRAS,
    PRED_CONDUTORES,
    agrega_atravessamentos,
    colisao_dois_condutores,
    condutores_previsao,
    passadeiras_previsao,
)
from metodos import binomial_negativa, under_sampling
from preparacao import carrega

VALIDACAO = 2023
TESTE = 2024
SEMENTE = 200
REFERENCIA_P1 = "Contagem 2013–2019"
REFERENCIA_P2 = "Logística com under-sampling"


def soma_top(pontuacao, valores, k):
    """Soma no top-k com peso fracionário igual para todos os empatados no corte."""
    return float(pesos_top(pontuacao, k) @ np.asarray(valores))


def pesos_top(pontuacao, k):
    pontuacao = np.asarray(pontuacao)
    corte = np.partition(pontuacao, len(pontuacao) - k)[-k]
    acima, empate = pontuacao > corte, pontuacao == corte
    pesos = acima.astype(float)
    pesos[empate] = (k - acima.sum()) / empate.sum()
    return pesos


def codifica(x, splines=()):
    numericas = (
        x.select_dtypes(include="number")
        .columns.difference(splines, sort=False)
        .tolist()
    )
    categorias = x.columns.difference([*numericas, *splines], sort=False).tolist()
    return ColumnTransformer(
        [
            (
                "numericas",
                make_pipeline(
                    SimpleImputer(strategy="median", add_indicator=True),
                    StandardScaler(),
                ),
                numericas,
            ),
            ("categorias", OneHotEncoder(handle_unknown="ignore"), categorias),
            (
                "splines",
                SplineTransformer(
                    n_knots=5, degree=3, knots="uniform", include_bias=False
                ),
                list(splines),
            ),
        ]
    )


def categoricas_catboost(x):
    forma = x.copy()
    colunas = list(forma.select_dtypes(exclude="number").columns)
    for coluna in colunas:
        forma[coluna] = (
            forma[coluna].astype("string").fillna("Sem informação").astype(str)
        )
    return forma, colunas


def categoricas_hist(x):
    forma = x.copy()
    for coluna in forma.select_dtypes(exclude="number"):
        forma[coluna] = forma[coluna].astype("category")
    return forma


class PainelPassadeiras:
    """Prepara atributos fixos e históricos anteriores a cada ano-alvo."""

    def __init__(self, dados, pasta_osm, por_local, limites=None):
        amostra = passadeiras_previsao(
            dados["acid"],
            dados["pe"],
            pasta_osm,
            com_gravidade=por_local,
            limites=limites,
        )
        self.pa, self.contagens, self.area = amostra[:3]
        self.graves = None
        if por_local:
            self.pa, self.contagens, self.graves = agrega_atravessamentos(
                self.pa, self.contagens, amostra[3]
            )
        colunas = [*CARAC_PASSADEIRAS[:-1], "Concelho", "n_com", "d_par", "d_esc"]
        self.mapa = self.pa[colunas].copy()
        if por_local:
            self.mapa["Passadeiras"] = self.pa.Passadeiras
        arvore = cKDTree(self.pa[["X", "Y"]].to_numpy())
        vizinhos = arvore.sparse_distance_matrix(
            arvore, 150, output_type="coo_matrix"
        ).tocsr()
        vizinhos.data[:] = 1
        vizinhos.setdiag(0)
        vizinhos.eliminate_zeros()
        self.vizinhos = vizinhos

    def preditores(self, ano):
        anteriores = self.contagens.loc[:, self.contagens.columns < ano]
        recente = anteriores.iloc[:, -3:].mean(axis=1)
        return self.mapa.assign(
            Atrop_ultimo=anteriores.iloc[:, -1],
            Atrop_3=recente,
            Atrop_historico=anteriores.mean(axis=1),
            Vizinhos=self.vizinhos.getnnz(axis=1),
            Atrop_vizinhos=self.vizinhos @ recente.to_numpy(),
        ).reset_index(drop=True)


def prever_atropelamentos(
    passadeiras,
    contagens,
    mapa,
    anos,
    ano,
    preditores_treino,
    contagens_treino,
    preditores_teste,
    contagens_teste,
    diagnosticos,
    apenas_sensibilidade,
):
    """Ajusta os modelos sem consultar as ocorrências futuras no treino.

    As contagens de teste servem apenas para os diagnósticos de avaliação.
    As referências históricas e Bayes empírico usam anos anteriores.
    """
    contagem = contagens.loc[:, anos < ano].sum(axis=1)
    modelo_binomial = binomial_negativa(
        "Passado ~ " + " + ".join([*CARAC_PASSADEIRAS, "Concelho"]),
        passadeiras.assign(Passado=contagem),
    )
    esperado = modelo_binomial.predict(passadeiras)
    peso = 1 / (1 + esperado / modelo_binomial.theta)
    previsoes = {
        "Acaso": np.zeros(len(passadeiras)),
        REFERENCIA_P1: contagens.loc[:, :2019].sum(axis=1),
        "Contagem acumulada": contagem,
        "Contagem: últimos 3 anos observados": preditores_teste.Atrop_3,
        "Bayes empírico": peso * esperado + (1 - peso) * contagem,
    }
    if not apenas_sensibilidade:
        # O log suaviza a relação entre o histórico e a previsão.
        treino_log, teste_log = preditores_treino.copy(), preditores_teste.copy()
        colunas_numericas = preditores_treino.select_dtypes(include="number").columns
        treino_log[colunas_numericas] = np.log1p(
            preditores_treino[colunas_numericas]
        )
        teste_log[colunas_numericas] = np.log1p(
            preditores_teste[colunas_numericas]
        )
        poisson = make_pipeline(
            codifica(treino_log), PoissonRegressor(alpha=0.01, max_iter=300)
        )
        previsoes["Poisson regularizada"] = poisson.fit(
            treino_log, contagens_treino
        ).predict(teste_log)
    sem_historico = list(mapa.columns)
    for nome, colunas in [
        ("HGB Poisson", list(preditores_treino)),
        ("HGB Poisson sem histórico", sem_historico),
    ]:
        hgb = HistGradientBoostingRegressor(
            loss="poisson",
            max_iter=200,
            learning_rate=0.05,
            max_leaf_nodes=15,
            min_samples_leaf=100,
            l2_regularization=10,
            early_stopping=False,
            random_state=SEMENTE,
        )
        hgb.fit(categoricas_hist(preditores_treino[colunas]), contagens_treino)
        teste_hist = categoricas_hist(preditores_teste[colunas])
        previsoes[nome] = hgb.predict(teste_hist)
        if (
            diagnosticos is not None
            and ano == TESTE
            and nome == "HGB Poisson sem histórico"
        ):
            diagnosticos["importancia_locais"] = importancia_por_permutacao(
                teste_hist, contagens_teste > 0, hgb.predict, nome, SEMENTE
            )
    if not apenas_sensibilidade:
        treino_cat, colunas_categoricas = categoricas_catboost(preditores_treino)
        teste_cat, _ = categoricas_catboost(preditores_teste)
        cat = CatBoostRegressor(
            loss_function="Poisson",
            iterations=360,
            learning_rate=0.06,
            depth=5,
            l2_leaf_reg=10,
            random_seed=SEMENTE,
            thread_count=4,
            cat_features=colunas_categoricas,
            allow_writing_files=False,
            verbose=False,
        )
        previsoes["CatBoost Poisson"] = cat.fit(treino_cat, contagens_treino).predict(
            teste_cat, prediction_type="Exponent"
        )
    return previsoes


def avalia_passadeiras(
    dados,
    pasta_osm,
    *,
    por_local=False,
    diagnosticos=None,
    apenas_sensibilidade=False,
    limites=None,
):
    """Avalia os mesmos modelos usando os atributos do mapa recebido."""
    painel = PainelPassadeiras(dados, pasta_osm, por_local, limites)
    pa, contagens, area, graves = (
        painel.pa,
        painel.contagens,
        painel.area,
        painel.graves,
    )
    mapa, anos = painel.mapa, contagens.columns
    por_ano = {a: painel.preditores(a) for a in anos[anos >= 2016]}
    linhas = []
    anos_teste = (TESTE,) if apenas_sensibilidade else (VALIDACAO, TESTE)
    for ano in anos_teste:
        treino = [a for a in por_ano if a < ano]
        x = pd.concat([por_ano[a] for a in treino], ignore_index=True)
        y = np.concatenate([contagens[a] for a in treino])
        xt, yt = por_ano[ano], contagens[ano].to_numpy()
        previsoes = prever_atropelamentos(
            pa,
            contagens,
            mapa,
            anos,
            ano,
            x,
            y,
            xt,
            yt,
            diagnosticos,
            apenas_sensibilidade,
        )

        for nome, pred in previsoes.items():
            linha = {
                "Ano": ano,
                "Modelo": nome,
                "Concelhos": len(area),
                "Passadeiras": len(pa),
                "Atropelamentos": yt.sum(),
                "Com atropelamento": (yt > 0).sum(),
                **{f"Top {k}": soma_top(pred, yt, k) for k in (20, 50, 100)},
                "AP": average_precision_score(yt > 0, pred),
            }
            if por_local:
                linha["Locais"], linha["Passadeiras"] = len(pa), int(
                    pa.Passadeiras.sum()
                )
                linha["Atropelamentos graves"] = int(graves[ano].sum())
                linha.update(
                    {
                        f"Graves top {k}": soma_top(pred, graves[ano], k)
                        for k in (20, 50, 100)
                    }
                )
            linhas.append(linha)
    if apenas_sensibilidade:
        return pd.DataFrame(linhas), pa, yt, graves[TESTE].to_numpy(), previsoes
    resultados = pd.DataFrame(linhas)
    candidatos = resultados[
        (resultados.Ano == VALIDACAO) & (resultados.Modelo != "Acaso")
    ]
    if por_local:
        resultados, diferencas = compara_locais(
            pa, resultados, candidatos, previsoes, yt
        )
        if diagnosticos is not None:
            escolhido = diferencas.Modelo.iat[0]
            referencia = diferencas.Referência.iat[0]
            diagnosticos["locais"] = (
                yt,
                graves[TESTE].to_numpy(),
                pa.Concelho.to_numpy(),
                {nome: previsoes[nome] for nome in (escolhido, referencia)},
            )
        return resultados, diferencas
    escolhido = (
        candidatos.sort_values(["Top 100", "AP"], ascending=False).iloc[0].Modelo
    )
    resultados["Escolhido em 2023"] = resultados.Modelo.eq(escolhido)
    return resultados


def compara_locais(mapa, resultados, candidatos, previsoes, atropelamentos):
    """Compara as listas fixadas com 2023, reamostrando blocos espaciais no teste."""
    ordem = candidatos.sort_values(
        ["Top 20", "Top 50", "AP"], ascending=False, kind="stable"
    )
    modelos = ordem.Modelo.str.contains("Poisson")
    melhor_modelo = ordem.loc[modelos, "Modelo"].iloc[0]
    referencia = ordem.loc[~modelos, "Modelo"].iloc[0]
    resultados["Escolhido em 2023"] = resultados.Modelo.eq(ordem.Modelo.iloc[0])
    resultados["Melhor regressão em 2023"] = resultados.Modelo.eq(melhor_modelo)
    resultados["Melhor referência em 2023"] = resultados.Modelo.eq(referencia)

    quadrículas = (mapa[["X", "Y"]].to_numpy() // 1000).astype(int)
    _, blocos = np.unique(quadrículas, axis=0, return_inverse=True)
    rng = np.random.default_rng(SEMENTE)
    linhas = []
    for k in (20, 50, 100):
        dif = pesos_top(previsoes[melhor_modelo], k) - pesos_top(
            previsoes[referencia], k
        )
        totais = np.bincount(blocos, weights=dif * atropelamentos)
        # A unidade de reamostragem é o bloco inteiro, incluindo os locais sem acidentes.
        amostras = rng.choice(totais, size=(3000, len(totais))).sum(axis=1)
        inferior, superior = np.quantile(amostras, [0.025, 0.975])
        linhas.append(
            (
                melhor_modelo,
                referencia,
                k,
                totais.sum(),
                inferior,
                superior,
                len(totais),
            )
        )
    return resultados, pd.DataFrame(
        linhas,
        columns=[
            "Modelo",
            "Referência",
            "Lugares",
            "Diferença",
            "IC 2,5%",
            "IC 97,5%",
            "Blocos",
        ],
    )


def probabilidades_condutores(treino, teste, diagnosticos=None):
    orig = PRED_CONDUTORES
    mais = ["Idade_outro", "Limite_exato", "Hora_seno", "Hora_cosseno", "Atmosfera"]
    y = treino.Grave.eq("Sim")
    ref = under_sampling(treino, "Grave", SEMENTE)
    previsoes = {"Prevalência do treino": np.full(len(teste), y.mean())}

    for nome, base, colunas, splines in [
        (REFERENCIA_P2, ref, orig, ()),
        ("Logística sem idade", treino, orig[1:], ()),
        ("Logística regularizada", treino, orig, ()),
        ("Logística com spline", treino, orig, ("Idade_carro",)),
        ("Logística com spline + contexto", treino, [*orig, *mais], ("Idade_carro",)),
    ]:
        x, xt = base[colunas], teste[colunas]
        modelo = make_pipeline(
            codifica(x, splines), LogisticRegression(C=1.0, max_iter=400)
        )
        modelo.fit(x, base.Grave.eq("Sim"))
        pred = modelo.predict_proba(xt)[:, 1]
        if nome == REFERENCIA_P2:
            # Corrige as odds pela alteração artificial da prevalência no under-sampling.
            prevalencia_amostra = base.Grave.eq("Sim").mean()
            fator = (y.mean() / (1 - y.mean())) / (
                prevalencia_amostra / (1 - prevalencia_amostra)
            )
            pred = fator * pred / (1 - pred + fator * pred)
        previsoes[nome] = pred

    for sufixo, colunas in [("", orig), (" + contexto", [*orig, *mais])]:
        x, xt = treino[colunas], teste[colunas]
        cat_x, cat_cols = categoricas_catboost(x)
        cat_xt, _ = categoricas_catboost(xt)
        cat = CatBoostClassifier(
            iterations=400,
            learning_rate=0.05,
            depth=5,
            l2_leaf_reg=10,
            random_seed=SEMENTE,
            thread_count=4,
            cat_features=cat_cols,
            allow_writing_files=False,
            verbose=False,
        )
        hgb = HistGradientBoostingClassifier(
            max_iter=160,
            learning_rate=0.05,
            max_leaf_nodes=15,
            min_samples_leaf=100,
            l2_regularization=10,
            early_stopping=False,
            random_state=SEMENTE,
        )
        xgb = make_pipeline(
            codifica(x),
            XGBClassifier(
                n_estimators=360,
                max_depth=4,
                learning_rate=0.05,
                min_child_weight=12,
                reg_lambda=10,
                subsample=0.85,
                tree_method="hist",
                n_jobs=4,
                random_state=SEMENTE,
            ),
        )
        for nome, modelo, a, b in [
            ("CatBoost", cat, cat_x, cat_xt),
            ("HGB", hgb, categoricas_hist(x), categoricas_hist(xt)),
            ("XGBoost", xgb, x, xt),
        ]:
            modelo.fit(a, y)
            previsoes[nome + sufixo] = modelo.predict_proba(b)[:, 1]
            if diagnosticos is not None and nome == "CatBoost" and sufixo:
                diagnosticos["importancia_condutores"] = importancia_por_permutacao(
                    b,
                    teste.Grave.eq("Sim"),
                    lambda x: modelo.predict_proba(x)[:, 1],
                    nome + sufixo,
                    SEMENTE,
                    grupos={"Hora": ["Hora_seno", "Hora_cosseno"]},
                )
    return previsoes


def compara_agrupado(y, ids, a, b):
    """IC empírico pareado da diferença em AP e AUC, reamostrando acidentes inteiros."""
    grupos = (
        pd.Series(np.arange(len(y)))
        .groupby(ids.to_numpy(), sort=False)
        .agg(list)
        .tolist()
    )
    # Cada acidente tem um ou dois condutores da coorte.
    indices = np.array([g if len(g) == 2 else [g[0], -1] for g in grupos])
    rng = np.random.default_rng(SEMENTE)
    difs = []
    for _ in range(1000):
        idx = indices[rng.integers(0, len(indices), size=len(indices))].ravel()
        idx = idx[idx >= 0]
        if np.unique(y[idx]).size == 2:
            difs.append(
                [
                    metrica(y[idx], a[idx]) - metrica(y[idx], b[idx])
                    for metrica in (average_precision_score, roc_auc_score)
                ]
            )
    return [
        (f"{nome}", metrica(y, a) - metrica(y, b), baixo, alto)
        for nome, metrica, (baixo, alto) in zip(
            ("AP", "ROC AUC"),
            (average_precision_score, roc_auc_score),
            np.quantile(difs, [0.025, 0.975], axis=0).T,
        )
    ]


def avalia_condutores(dados, *, diagnosticos=None, intervalos=True):
    acid, cond, pe = (dados[n] for n in ("acid", "cond", "pe"))
    d = condutores_previsao(acid, cond, colisao_dois_condutores(acid, cond, pe))
    linhas = []
    for ano in (VALIDACAO, TESTE):
        treino, teste = d[d.Ano < ano].copy(), d[d.Ano == ano].copy()
        assert not treino["Id.Acidente"].isin(teste["Id.Acidente"]).any()
        idades = cond.loc[
            (cond.Ano < ano)
            & (cond.Categoria == "Automóvel ligeiro")
            & cond.Ano_matricula.between(1900, cond.Ano)
        ]
        q1, q3 = (idades.Ano - idades.Ano_matricula).quantile([0.25, 0.75])
        for base in (treino, teste):
            base["Idade_carro"] = base.Idade_carro.clip(upper=q3 + 1.5 * (q3 - q1))
        previsoes = probabilidades_condutores(
            treino, teste, diagnosticos if ano == TESTE else None
        )
        y = teste.Grave.eq("Sim").to_numpy()
        k = math.ceil(0.05 * len(y))
        for nome, pred in previsoes.items():
            top = soma_top(pred, y, k)
            linhas.append(
                {
                    "Ano": ano,
                    "Modelo": nome,
                    "Condutores": len(y),
                    "Acidentes": teste["Id.Acidente"].nunique(),
                    "Graves": y.sum(),
                    "Prevalência": y.mean(),
                    "AP": average_precision_score(y, pred),
                    "ROC AUC": roc_auc_score(y, pred),
                    "Brier": brier_score_loss(y, pred),
                    "Precisão top 5%": top / k,
                    "Sensibilidade top 5%": top / y.sum(),
                    "Alertas": k,
                }
            )
        if ano == VALIDACAO:
            candidatos = [r for r in linhas if r["Modelo"] != "Prevalência do treino"]
            escolhido = max(candidatos, key=lambda r: r["AP"])["Modelo"]

    resultados = pd.DataFrame(linhas)
    resultados["Escolhido em 2023"] = resultados.Modelo.eq(escolhido)
    if diagnosticos is not None:
        diagnosticos["condutores"] = (
            y,
            teste.Idade_carro.to_numpy(),
            {nome: previsoes[nome] for nome in (escolhido, "Logística regularizada")},
        )
    comparacoes = []
    for a, b in [
        (escolhido, REFERENCIA_P2),
        (escolhido, "Logística regularizada"),
        ("Logística regularizada", "Logística sem idade"),
    ]:
        if intervalos and a != b:
            comparacoes.extend(
                (a, b, *linha)
                for linha in compara_agrupado(
                    y, teste["Id.Acidente"], previsoes[a], previsoes[b]
                )
            )
    return resultados, pd.DataFrame(
        comparacoes,
        columns=["Modelo", "Referência", "Métrica", "Diferença", "IC 2,5%", "IC 97,5%"],
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    codigo = Path(__file__).resolve().parent
    raiz = codigo.parents[1]
    parser.add_argument("--ansr", type=Path, default=codigo / "dados")
    parser.add_argument(
        "--publicos", type=Path, default=raiz / "dados/cartografia_base"
    )
    parser.add_argument(
        "--cache", type=Path, help="Caminho opcional do cache local da ANSR."
    )
    parser.add_argument("--saida", type=Path, default=raiz / "outputs")
    parser.add_argument("--pergunta", choices=("1", "2", "ambas"), default="ambas")
    parser.add_argument(
        "--por-local",
        action="store_true",
        help="Agrupa passadeiras a 20 m para avaliar uma visita por local.",
    )
    parser.add_argument(
        "--diagnosticos",
        action="store_true",
        help="Exporta diagnósticos agregados do teste de 2024 para as duas perguntas.",
    )
    args = parser.parse_args()
    if args.diagnosticos and (not args.por_local or args.pergunta != "ambas"):
        parser.error("--diagnosticos requer --por-local e --pergunta ambas")
    args.saida.mkdir(parents=True, exist_ok=True)
    with threadpool_limits(limits=4):
        dados = carrega(args.ansr, args.cache)
        diagnosticos = {} if args.diagnosticos else None
        if diagnosticos is not None:
            avalia_passadeiras(
                dados, args.publicos, por_local=True, diagnosticos=diagnosticos
            )
            avalia_condutores(dados, diagnosticos=diagnosticos, intervalos=False)
            for nome, quadro in diagnosticos_agregados(diagnosticos, pesos_top).items():
                quadro.to_csv(args.saida / f"{nome}.csv", index=False)
            return
        if args.pergunta in ("1", "ambas"):
            if args.por_local:
                p1, diferencas = avalia_passadeiras(
                    dados, args.publicos, por_local=True
                )
                p1.to_csv(args.saida / "locais_previsao.csv", index=False)
                diferencas.to_csv(args.saida / "locais_diferencas.csv", index=False)
                print(diferencas.round(4).to_string(index=False), flush=True)
            else:
                p1 = avalia_passadeiras(dados, args.publicos)
                p1.to_csv(args.saida / "passadeiras.csv", index=False)
            print(p1.round(4).to_string(index=False), flush=True)
        if args.pergunta in ("2", "ambas"):
            p2, ic = avalia_condutores(dados)
            p2.to_csv(args.saida / "condutores.csv", index=False)
            ic.to_csv(args.saida / "condutores_diferencas.csv", index=False)
            print(p2.round(4).to_string(index=False), flush=True)
            print(ic.round(4).to_string(index=False), flush=True)


if __name__ == "__main__":
    main()
