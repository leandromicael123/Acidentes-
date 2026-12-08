"""Logística condicional de pares 1:1 com redução de viés de Firth.

A verosimilhança condicional equivale à logística sem constante nas diferenças
caso menos controlo. Maximiza-se l(beta) + 0.5 log det I(beta), sem excluir
categorias desconhecidas. IC e testes de Wald são aproximações assintóticas.
"""
from types import SimpleNamespace

import numpy as np
import pandas as pd
from scipy.linalg import cho_factor, cho_solve
from scipy.optimize import minimize
from scipy.special import expit
from scipy.stats import chi2, norm


def diferencas(y, X, grupos):
    X = pd.DataFrame(X).astype(float)
    y = np.asarray(y, dtype=float)
    grupos = np.asarray(grupos)
    if not np.isfinite(X.to_numpy()).all() or not np.isin(y, [0, 1]).all():
        raise ValueError("Preditores ou desfechos inválidos.")
    if not (len(X) == len(y) == len(grupos)) or pd.isna(grupos).any():
        raise ValueError("Grupos inválidos.")
    ids = pd.Series(grupos)
    contagem = pd.DataFrame({"grupo": grupos, "y": y}).groupby("grupo").y.agg(["size", "sum"])
    if not (contagem["size"].eq(2) & contagem["sum"].eq(1)).all():
        raise ValueError("Firth implementado apenas para pares discordantes 1:1.")
    caso = X.iloc[y == 1].set_axis(ids[y == 1].to_numpy())
    controlo = X.iloc[y == 0].set_axis(ids[y == 0].to_numpy())
    return caso - controlo.reindex(caso.index)


def firth_objetivo(b, x):
    """Menos a log-verosimilhança penalizada e respetivo gradiente analítico."""
    a = x @ b
    p = expit(a)
    w = expit(a) * expit(-a)
    info = (x.T * w) @ x
    # Cholesky exige uma matriz de informação positiva definida.
    try:
        cf = cho_factor(info, lower=True, check_finite=False)
    except np.linalg.LinAlgError:
        return np.inf, np.zeros_like(b)
    logdet = 2 * np.log(np.diag(cf[0])).sum()
    h = w * np.einsum("ij,ji->i", x, cho_solve(cf, x.T, check_finite=False))
    score = x.T @ (expit(-a) + h * (0.5 - p))
    loss = np.logaddexp(0, -a).sum() - 0.5 * logdet
    return float(loss), -score


class ResultadoFirth:
    def __init__(self, d, beta, cov, score, llf, pll, metodo, mensagem, cond):
        self.params = pd.Series(beta, index=d.columns)
        self._cov = pd.DataFrame(cov, index=d.columns, columns=d.columns)
        self.bse = pd.Series(np.sqrt(np.diag(cov)), index=d.columns)
        self.tvalues = self.params / self.bse
        self.pvalues = pd.Series(2 * norm.sf(np.abs(self.tvalues)), index=d.columns)
        self.nobs = 2 * len(d)
        self.n_groups = len(d)
        self.df_resid = len(d) - len(beta)
        self.llf = llf  # verosimilhança NÃO penalizada avaliada na estimativa Firth
        self.penalized_llf = pll
        self.aic = np.nan  # AIC ordinário não é usado para comparar ajustes Firth
        self.cov_type = "Informação de Fisher; Wald aproximado"
        self.model = SimpleNamespace(formula=" + ".join(d.columns))
        self.pacd_score = score
        self.pacd_convergiu = True
        self.pacd_avisos = mensagem
        self.pacd_metodo = metodo
        self.pacd_condicao_info = cond

    def conf_int(self, alpha=0.05):
        z = norm.ppf(1 - alpha/2)
        return pd.concat([self.params-z*self.bse, self.params+z*self.bse], axis=1)

    def cov_params(self):
        return self._cov


def ajusta_firth(d, metodo="BFGS"):
    """Ajusta sem penalização de ridge; usa escala RMS apenas numericamente."""
    d = pd.DataFrame(d).astype(float)
    a = d.to_numpy()
    n, p = a.shape
    if n <= p or not np.isfinite(a).all():
        raise ValueError("Amostra insuficiente ou diferenças inválidas.")
    escala = np.sqrt(np.mean(a*a, axis=0))
    if (escala == 0).any():
        raise ValueError(f"Sem variabilidade intrapar: {d.columns[escala == 0].tolist()}")
    x = a / escala
    if np.linalg.matrix_rank(x) != p:
        raise ValueError(f"Modelo não identificável: {list(d.columns)}")
    opcoes = {"BFGS": {"gtol": 1e-8, "maxiter": 1000},
              "L-BFGS-B": {"gtol": 1e-9, "ftol": 1e-15, "maxiter": 2000}}
    r = minimize(firth_objetivo, np.zeros(p), args=(x,), jac=True,
                 method=metodo, options=opcoes[metodo])
    b = r.x
    loss, grad = firth_objetivo(b, x)
    score = float(np.max(np.abs(grad * escala)))
    score_escalado = float(np.max(np.abs(grad)))
    z = x @ b
    w = expit(z)*expit(-z)
    info = (x.T*w) @ x
    eig = np.linalg.eigvalsh(info)
    if (not np.isfinite(loss) or not np.isfinite(b).all()
        or score_escalado >= 1e-4 or score >= 1e-4
        or eig[0] <= eig[-1]*1e-12):
        raise RuntimeError(f"Firth inválido ({metodo}): {r.message}; "
                           f"score={score}, score_escalado={score_escalado}, info_min={eig[0]}")
    cov = np.linalg.solve(info, np.eye(p)) / np.outer(escala, escala)
    beta = b/escala
    # Corrige a constante do determinante induzida pela mudança de escala.
    pll = -loss + np.log(escala).sum()
    msg = "" if r.success else f"{metodo}: {r.message}; score e informação verificados"
    return ResultadoFirth(d, beta, cov, score, -float(np.logaddexp(0, -z).sum()),
                          float(pll), metodo, msg, float(eig[-1]/eig[0]))


def firth_pares(y, X, grupos):
    d = diferencas(y, X, grupos)
    try:
        return ajusta_firth(d, "BFGS")
    except RuntimeError:
        return ajusta_firth(d, "L-BFGS-B")


def wald_firth(resultado, termos):
    """Teste conjunto de Wald, sem comparar penalizações de dimensões diferentes."""
    b = resultado.params.loc[termos].to_numpy()
    cov = resultado.cov_params().loc[termos, termos].to_numpy()
    estat = float(b @ np.linalg.solve(cov, b))
    return estat, float(chi2.sf(estat, len(termos)))


def testes_sinteticos():
    # Separação completa com uma variável: p=(n+0.5)/(n+1), OR=2n+1.
    d = pd.DataFrame({"x": np.ones(30)})
    r = ajusta_firth(d)
    assert np.isclose(np.exp(r.params.x), 61, rtol=1e-5), r.params
    # Modelo sem separação: 18 casos e 12 controlos com diferenças +/-1.
    d = pd.DataFrame({"x": np.r_[np.ones(18), -np.ones(12)]})
    r = ajusta_firth(d)
    assert np.isclose(np.exp(r.params.x), 18.5/12.5, rtol=1e-5)
    # Gradiente analítico versus diferenças finitas.
    rng = np.random.default_rng(2026)
    x = rng.normal(size=(120, 4))
    b = rng.normal(size=4)/2
    _, g = firth_objetivo(b, x)
    num = np.array([(firth_objetivo(b+e*1e-5, x)[0]-firth_objetivo(b-e*1e-5, x)[0])/2e-5
                    for e in np.eye(4)])
    np.testing.assert_allclose(g, num, atol=1e-6, rtol=1e-6)
    # Separação quase completa, sem eliminar o preditor separador.
    d = pd.DataFrame({"idade": np.r_[np.ones(18), -np.ones(12), np.zeros(3)],
                      "omisso": np.r_[np.zeros(30), np.ones(3)]})
    r1, r2 = ajusta_firth(d), ajusta_firth(d, "L-BFGS-B")
    np.testing.assert_allclose(r1.params, r2.params, atol=1e-5, rtol=1e-5)
    assert np.isfinite(r1.bse).all()
    # Invariância à ordem das linhas, dos grupos e à mudança de escala.
    X = pd.DataFrame(np.vstack([d, np.zeros_like(d)]), columns=d.columns)
    y = np.r_[np.ones(len(d)), np.zeros(len(d))]
    grupos = np.tile(np.arange(len(d)), 2)
    ordem = rng.permutation(len(X))
    rp = firth_pares(y[ordem], X.iloc[ordem], grupos[ordem])
    np.testing.assert_allclose(rp.params, r1.params, atol=1e-5)
    X["idade"] *= 10
    rs = firth_pares(y, X, grupos)
    assert np.isclose(rs.params.idade*10, r1.params.idade, atol=1e-5)
    print("Firth: testes sintéticos de separação, gradiente, identificação e escala concluídos.")


if __name__ == "__main__":
    testes_sinteticos()
