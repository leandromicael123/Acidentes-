"""Diagnóstico da identificabilidade na logística condicional de pares 1:1."""
import argparse
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.optimize import linprog, minimize
from scipy.special import expit
from scipy.stats import norm
from threadpoolctl import threadpool_limits

from dados_modelos import nomes_municipios
from preparacao import carrega
from sensibilidade import (
    AJUSTE_CONDUTORES, covariaveis_condutor, discordantes,
    ligeiros_com_idade, pares_elegiveis,
)

ID = "Id.Acidente"


def diagnostica(nome, base, termos, resumo, colunas, resultados, dependencias):
    """Usa a mesma verosimilhança condicional, sem constante nem penalização."""
    assert base.groupby(ID).size().eq(2).all()
    assert base.groupby(ID).Grave.sum().eq(1).all()
    caso = base.loc[base.Grave].set_index(ID)[termos].astype(float)
    controlo = base.loc[~base.Grave].set_index(ID)[termos].astype(float)
    assert caso.index.is_unique and controlo.index.is_unique
    d = (caso - controlo.reindex(caso.index)).to_numpy()
    assert len(d) and np.isfinite(d).all()
    n, p = d.shape
    escala = np.linalg.norm(d, axis=0)
    ativos = escala > 0
    z = d[:, ativos] / escala[ativos]
    _, s, vt = np.linalg.svd(z, full_matrices=False)
    tol = max(z.shape) * np.finfo(float).eps * s[0] if len(s) else 0
    posto = int((s > tol).sum())
    rank = posto == p
    cond = float(s[0] / s[-1]) if len(s) and s[-1] > tol else None
    for j, termo in enumerate(termos):
        colunas.append({
            "modelo": nome, "termo": termo, "pares": n,
            "diferenca_zero": int((d[:, j] == 0).sum()),
            "diferenca_positiva": int((d[:, j] > 0).sum()),
            "diferenca_negativa": int((d[:, j] < 0).sum()),
            "norma": float(escala[j]), "variancia": float(d[:, j].var()),
        })
    for linha in vt[posto:]:
        relacao = {t: float(v) for t, v in zip(np.array(termos)[ativos], linha) if abs(v)>1e-8}
        dependencias.append({"modelo": nome, "relacao_colunas_normalizadas": relacao})
    # Separação completa: existe uma direção com margem positiva em todos os pares.
    # Separação quase completa: margens não negativas, pelo menos uma positiva.
    k = z.shape[1]
    if k:
        lp1 = linprog(np.zeros(k), A_ub=-z, b_ub=-np.ones(n),
                      bounds=[(None, None)]*k, method="highs")
        lp2 = linprog(-z.sum(axis=0), A_ub=-z, b_ub=np.zeros(n),
                      bounds=[(-1, 1)]*k, method="highs")
        sep = "completa" if lp1.success else (
            "quase completa" if lp2.success and -lp2.fun > 1e-7 else
            "não detetada" if lp1.status == 2 and lp2.success else "indeterminada")
        direcao = lp1.x if lp1.success else lp2.x
        if sep in ("completa", "quase completa"):
            dependencias.append({"modelo": nome, "separacao": sep,
                "direcao_normalizada": dict(zip(np.array(termos)[ativos], map(float, direcao)))})
    else:
        sep = "não aplicável"
    row = {"modelo": nome, "pares": n, "parametros": p, "posto": posto,
           "condicao_colunas_normalizadas": cond, "separacao": sep,
           "colunas_sem_variacao": "|".join(np.array(termos)[~ativos]),
           "singulares_normalizados": json.dumps(s.tolist())}
    resumo.append(row)
    print(json.dumps(row, ensure_ascii=False), flush=True)
    if not rank or sep != "não detetada":
        return

    # Escalas RMS, não centradas: centrar alteraria a verosimilhança sem constante.
    escala = escala / np.sqrt(n)
    x = d / escala

    def loss(b):
        return float(np.logaddexp(0, -x @ b).sum())

    def grad(b):
        return -x.T @ expit(-x @ b)

    def hess(b):
        a = x @ b
        return (x.T * (expit(a)*expit(-a))) @ x

    for metodo, op in (
        ("BFGS", {"gtol": 1e-8, "maxiter": 2000}),
        ("L-BFGS-B", {"gtol": 1e-9, "ftol": 1e-15, "maxiter": 2000}),
        ("trust-exact", {"gtol": 1e-9, "maxiter": 1000}),
    ):
        kw = {"hess": hess} if metodo == "trust-exact" else {}
        r = minimize(loss, np.zeros(p), jac=grad, method=metodo, options=op, **kw)
        beta = r.x / escala
        a = d @ beta
        info = (d.T * (expit(a)*expit(-a))) @ d
        eig = np.linalg.eigvalsh(info)
        score = float(np.max(np.abs(d.T @ expit(-a))))
        ok = bool(eig[0] > max(eig[-1]*1e-12, 0) and score < 1e-4)
        se = np.sqrt(np.diag(np.linalg.inv(info))) if ok else np.full(p, np.nan)
        for termo, b, e in zip(termos, beta, se):
            resultados.append({
                "modelo": nome, "otimizador": metodo, "termo": termo,
                "sucesso_otimizador": bool(r.success), "mensagem": str(r.message),
                "logverosimilhanca": -r.fun, "max_score_absoluto": score,
                "hessiana_info_min": float(eig[0]), "hessiana_info_max": float(eig[-1]),
                "validacao_numerica": ok, "coeficiente": b, "erro_padrao": e,
                "OR": np.exp(b), "IC95_inf": np.exp(b-1.959963984540054*e),
                "IC95_sup": np.exp(b+1.959963984540054*e),
                "valor_p": 2*norm.sf(abs(b/e)),
            })
        print(nome, metodo, "ll", -r.fun, "score", score, "min info", eig[0],
              "OR idade", np.exp(beta[0]), "sucesso", r.success, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ansr", type=Path, required=True)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--saida", type=Path, required=True)
    args = parser.parse_args()
    raiz = Path(__file__).resolve().parents[2]
    args.saida.mkdir(parents=True, exist_ok=True)
    with threadpool_limits(limits=4):
        dados = carrega(args.ansr, args.cache)
        assert len(dados["cond"]) == 605188
        lig, _ = ligeiros_com_idade(dados["cond"])
        disc = discordantes(pares_elegiveis(dados, lig), "Idade_w")
        base = covariaveis_condutor(disc).assign(Idade10=disc.Idade_w / 10)
        assert base[ID].nunique() == 1885
        base["Infraccao"] = ~(base.Inf_comp.isin([
            "Não identificada", "Obstáculo imprevisto na faixa de rodagem",
            "Encandeamento", "Falha mecânica do veiculo",
            "Rebentamento de pneumático", "Queda de carga ou objecto"
        ]) | base.Inf_comp.isna())
        base["Mudanca"] = base.Accoes.str.lower().str.contains("mudança de direc", na=False)
        acid = dados["acid"]
        ca = gpd.read_file(raiz / "dados/cartografia_base/caop2025_municipios.gpkg")
        nomes = nomes_municipios(ca, acid.Concelho.unique())
        poder = pd.read_csv(raiz / "dados/ine/poder_compra_ine.csv")
        poder = poder[~poder.Concelho.duplicated(keep=False)].set_index("Concelho")["Índice"]
        indice = acid.set_index(ID).Concelho.map(nomes).map(poder)
        pc = base.assign(Indice=base[ID].map(indice)).dropna(subset=["Indice"]).copy()
        pc["Idade x índice"] = pc.Idade10 * ((pc.Indice - 100) / 25)
        print("Pares com índice:", pc[ID].nunique(), "Municípios/índices distintos:", pc.Indice.nunique(), flush=True)
        resumo, colunas, resultados, dependencias = [], [], [], []
        for nome, df, termos in [
            ("M1", base, ["Idade10"]),
            ("M2", base, ["Idade10", *AJUSTE_CONDUTORES]),
            ("M3", base, ["Idade10", *AJUSTE_CONDUTORES, "Infraccao", "Mudanca"]),
            ("M2 sem idade", base, AJUSTE_CONDUTORES),
            ("M2 subconjunto poder compra", pc, ["Idade10", *AJUSTE_CONDUTORES]),
            ("Interação poder compra", pc, ["Idade10", "Idade x índice", *AJUSTE_CONDUTORES]),
        ]:
            diagnostica(nome, df, termos, resumo, colunas, resultados, dependencias)
        pd.DataFrame(resumo).to_csv(args.saida/"resumo.csv", index=False)
        pd.DataFrame(colunas).to_csv(args.saida/"variabilidade_intrapar.csv", index=False)
        pd.DataFrame(resultados).to_csv(args.saida/"otimizadores.csv", index=False)
        (args.saida/"dependencias.json").write_text(json.dumps(dependencias, ensure_ascii=False, indent=2), encoding="utf-8")
        print("DEPENDÊNCIAS:", json.dumps(dependencias, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
