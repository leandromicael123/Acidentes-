"""Logística binomial de Firth com inferência sandwich por acidente.

A correção de Jeffreys usa a informação da verosimilhança binomial de trabalho.
A covariância agrupa as contribuições do score ajustado por acidente e usa
a derivada do score penalizado (aproximação assintótica, não perfil de Firth).
A escala RMS é uma transformação linear, não altera o modelo.
"""
from types import SimpleNamespace

import numpy as np
import pandas as pd
from scipy.linalg import cho_factor, cho_solve
from scipy.optimize import linprog, minimize
from scipy.special import expit
from scipy.stats import norm

from firth_pares import firth_objetivo


def hessiana(b, x):
    """Derivada numérica central do gradiente analítico, na escala normalizada."""
    p = len(b)
    passos = 1e-5 * np.maximum(1., np.abs(b))
    h = np.column_stack([
        (firth_objetivo(b + e * passo, x)[1] -
         firth_objetivo(b - e * passo, x)[1]) / (2 * passo)
        for e, passo in zip(np.eye(p), passos)
    ])
    return (h + h.T) / 2


def matriz(modelo):
    a = np.asarray(modelo.exog, float)
    y = np.asarray(modelo.endog, float)
    if not np.isfinite(a).all() or not np.isin(y, [0., 1.]).all():
        raise ValueError("Dados binomiais inválidos.")
    escala = np.sqrt(np.mean(a*a, axis=0))
    if (escala == 0).any():
        raise ValueError("Colunas sem informação: " +
                         str(np.array(modelo.exog_names)[escala == 0].tolist()))
    z = a / escala
    if np.linalg.matrix_rank(z) != z.shape[1]:
        raise ValueError("Matriz de desenho sem posto completo.")
    return z * (2*y-1)[:, None], escala


def diagnostico(modelo):
    x, _ = matriz(modelo)
    n, p = x.shape
    xlp = x / np.sqrt(n)
    lp1 = linprog(np.zeros(p), A_ub=-xlp, b_ub=-np.ones(n),
                  bounds=[(None, None)]*p, method="highs")
    lp2 = linprog(-xlp.sum(axis=0), A_ub=-xlp, b_ub=np.zeros(n),
                  bounds=[(-1., 1.)]*p, method="highs")
    if lp1.success:
        tipo, direcao = "completa", lp1.x
    elif lp1.status == 2 and lp2.success:
        tipo = "quase completa" if -lp2.fun > 1e-7 else "não detetada"
        direcao = lp2.x if tipo != "não detetada" else np.zeros(p)
    else:
        raise RuntimeError(f"Diagnóstico de separação inconclusivo: {lp1.message}; {lp2.message}")
    return {"n": n, "parametros": p, "posto": int(np.linalg.matrix_rank(x)),
            "condicao": float(np.linalg.cond(x)), "separacao": tipo,
            "direcao_normalizada": {t: float(v) for t, v in
                zip(modelo.exog_names, direcao) if abs(v) > 1e-7}}


class ResultadoFirthPeoes:
    def __init__(self, modelo, beta, cov, score, llf, pll, metodo, cond, grupos):
        self.model = modelo
        self.params = pd.Series(beta, index=modelo.exog_names)
        self._cov = pd.DataFrame(cov, index=self.params.index, columns=self.params.index)
        self.bse = pd.Series(np.sqrt(np.diag(cov)), index=self.params.index)
        self.tvalues = self.params / self.bse
        self.pvalues = pd.Series(2 * norm.sf(np.abs(self.tvalues)), index=self.params.index)
        self.nobs = len(modelo.endog)
        self.n_groups = grupos
        self.df_resid = self.nobs - len(beta)
        self.llf = llf
        self.penalized_llf = pll
        self.aic = np.nan
        self.cov_type = "Firth; sandwich do score ajustado agrupado por acidente (Wald aproximado)"
        self.pacd_score = score
        self.pacd_convergiu = True
        self.pacd_avisos = ""
        self.pacd_metodo = metodo
        self.pacd_condicao_info = cond

    def cov_params(self):
        return self._cov

    def conf_int(self, alpha=.05):
        z = norm.ppf(1-alpha/2)
        return pd.concat([self.params-z*self.bse, self.params+z*self.bse], axis=1)


def ajusta_firth_peoes(modelo, grupos, metodo="BFGS"):
    x, escala = matriz(modelo)
    n, p = x.shape
    grupos = np.asarray(grupos)
    if len(grupos) != n or pd.isna(grupos).any():
        raise ValueError("Grupos não alinhados com as linhas do modelo.")
    cod, unicos = pd.factorize(grupos)
    g = len(unicos)
    if n <= p or g <= p:
        raise ValueError("Número insuficiente de observações ou grupos.")
    if metodo == "BFGS":
        r = minimize(firth_objetivo, np.zeros(p), args=(x,), jac=True,
                     method=metodo, options={"gtol": 1e-8, "maxiter": 1000})
    elif metodo == "trust-exact":
        r = minimize(firth_objetivo, np.zeros(p), args=(x,), jac=True,
                     hess=hessiana, method=metodo,
                     options={"gtol": 1e-8, "maxiter": 500})
    else:
        raise ValueError(metodo)
    b = r.x
    perda, grad = firth_objetivo(b, x)
    score = float(np.max(np.abs(grad * escala)))
    score_norm = float(np.max(np.abs(grad)))
    if not np.isfinite(perda) or not np.isfinite(b).all() or max(score, score_norm) >= 1e-4:
        raise RuntimeError(f"Firth inválido: {metodo}, {r.message}, scores {score}, {score_norm}")
    eta = x @ b
    prob = expit(eta)
    w = expit(eta)*expit(-eta)
    info = (x.T*w) @ x
    eig = np.linalg.eigvalsh(info)
    bread = hessiana(b, x)
    eigb = np.linalg.eigvalsh(bread)
    if eig[0] <= eig[-1]*1e-12 or eigb[0] <= eigb[-1]*1e-12:
        raise RuntimeError("Informação ou Hessiana penalizada sem positividade numérica.")
    cf = cho_factor(info, lower=True)
    leverage = w * np.einsum("ij,ji->i", x, cho_solve(cf, x.T))
    scores = x * (expit(-eta) + leverage*(.5-prob))[:, None]
    np.testing.assert_allclose(scores.sum(axis=0), -grad, atol=1e-7, rtol=1e-6)
    sg = np.zeros((g, p))
    np.add.at(sg, cod, scores)
    sg -= sg.mean(axis=0)
    inv = np.linalg.solve(bread, np.eye(p))
    cov_norm = inv @ (sg.T @ sg) @ inv
    cov_norm *= (g/(g-1))*((n-1)/(n-p))
    cov = cov_norm / np.outer(escala, escala)
    cov = (cov+cov.T)/2
    if not np.isfinite(cov).all() or (np.diag(cov) <= 0).any():
        raise RuntimeError("Covariância agrupada inválida.")
    if np.linalg.eigvalsh(cov)[0] < -1e-9 * np.linalg.norm(cov, 2):
        raise RuntimeError("Covariância agrupada não semidefinida positiva.")
    out = ResultadoFirthPeoes(modelo, b/escala, cov, score,
        -float(np.logaddexp(0, -eta).sum()), -perda+np.log(escala).sum(),
        metodo, float(eig[-1]/eig[0]), g)
    if not r.success:
        out.pacd_avisos = f"{metodo}: {r.message}; score e Hessiana verificados"
    return out


def testa_sintetico():
    import statsmodels.api as sm
    # Categoria rara sem lesões graves; a estimativa ML não é finita.
    y = np.r_[np.ones(30), np.zeros(20), np.zeros(8)]
    x = pd.DataFrame({"Intercept": 1., "Raro": np.r_[np.zeros(50), np.ones(8)]})
    m = sm.GLM(y, x, family=sm.families.Binomial())
    grupos = np.arange(len(y)) // 2
    a = ajusta_firth_peoes(m, grupos)
    b = ajusta_firth_peoes(m, grupos, "trust-exact")
    assert diagnostico(m)["separacao"] == "quase completa"
    np.testing.assert_allclose(a.params, b.params, rtol=1e-5, atol=1e-5)
    np.testing.assert_allclose(a.bse, b.bse, rtol=1e-5, atol=1e-5)
    # Modelo saturado em dois grupos: odds de cada grupo com correção de 0,5.
    np.testing.assert_allclose(np.exp(a.params.Intercept), 30.5/20.5, rtol=1e-5)
    np.testing.assert_allclose(np.exp(a.params.sum()), .5/8.5, rtol=1e-5)
    assert np.isfinite(a.bse).all() and (a.bse > 0).all()
    # Invariância à ordem das linhas, mantendo os grupos.
    ordem = np.random.default_rng(2026).permutation(len(y))
    c = ajusta_firth_peoes(sm.GLM(y[ordem], x.iloc[ordem], family=sm.families.Binomial()), grupos[ordem])
    np.testing.assert_allclose(a.cov_params(), c.cov_params(), atol=1e-6, rtol=1e-5)
    print("Testes sintéticos Firth por peão: OK.", flush=True)


if __name__ == "__main__":
    testa_sintetico()
