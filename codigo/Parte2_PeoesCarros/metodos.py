"""metodos.py: funções usadas pelo relatório (Parte2_PeoesCarros.qmd): formatação dos números, quadros, figuras,
coordenadas, medidas de associação, modelos e agrupamento.

Os métodos são os das aulas, em Python: medidas de associação e de correlação, regressão logística (statsmodels), árvore
de classificação com as regras do package tree do R usado na aula 3 (deviance, mincut = 5, minsize = 10, mindev = 0,01),
under-sampling como o downSample() do caret, DBSCAN e vizinhos mais próximos (scikit-learn e scipy). O relatório também descreve a regressão binomial negativa, o Bayes
empírico, a regressão logística condicional e os erros-padrão agrupados (statsmodels).
"""

import json
import re
import warnings
from pathlib import Path
from shutil import copy2

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from pyproj import Transformer
from scipy import stats
from scipy.spatial import cKDTree
from statsmodels.discrete.conditional_models import ConditionalLogit

from exportacao_analise import regista_modelo, regista_teste

Z95 = stats.norm.ppf(0.975)


# ------------------------------------------------------------------------------------------------------------------
# números no texto: vírgula decimal, ponto nos milhares e sinal menos tipográfico
# ------------------------------------------------------------------------------------------------------------------
def f(x, d):
    x = float(x)
    if round(x, d) == 0:
        x = 0.0  # sem «−0,000» quando um valor negativo arredonda para zero
    s = f"{x:,.{d}f}".replace(",", "§").replace(".", ",").replace("§", ".")
    return s.replace("-", "−", 1) if s.startswith("-") else s


def fi(x):
    s = f"{int(round(float(x))):,d}".replace(",", ".")
    return s.replace("-", "−", 1) if s.startswith("-") else s


def fn(x):
    """Um número inteiro sem casas decimais; os outros com uma casa (por exemplo, uma média de empatados)."""
    return fi(x) if float(x).is_integer() else f(x, 1)


def pct(x):
    x = np.asarray(x, dtype=float)
    return 100 * np.nanmean(x)


def lista(x):
    x = [str(v) for v in x]
    return x[0] if len(x) == 1 else ", ".join(x[:-1]) + " e " + x[-1]


def ic_txt(e, a, b, d=2):
    return f"{f(e, d)}; IC 95%: {f(a, d)} a {f(b, d)}"


def artigo(rua):
    """Artigo do nome de uma rua («a Rua …», «o Largo …»)."""
    return (
        "o"
        if re.match(
            r"^(Largo|Bairro|Beco|Caminho|Campo|Cais|Passeio|Terreiro|Jardim|Parque|Pátio|Viaduto|Túnel|Acesso|Eixo)",
            rua,
        )
        else "a"
    )


def na_no(rua):
    return "numa rua sem nome no mapa" if rua == "" else f"n{artigo(rua)} {rua}"


# ------------------------------------------------------------------------------------------------------------------
# quadros e figuras (numerados pela ordem em que aparecem; os quadros vão também para o Excel)
# ------------------------------------------------------------------------------------------------------------------
class Quadros:
    def __init__(self):
        self.n = 0
        self.excel = []

    def quadro(
        self,
        df,
        titulo,
        align=None,
        numero=None,
        casas=1,
        dados_excel=None,
        *,
        so_excel=None,
    ):
        """Escreve o quadro em Markdown (pipe table do pandoc), com a legenda, e devolve o número. Os números inteiros
        saem com ponto nos milhares e os outros com «casas» casas decimais e vírgula; o texto fica como está.
        """
        if so_excel is None and numero is None:
            self.n += 1
            numero = self.n
        folha = so_excel if so_excel is not None else f"Quadro {numero}"
        leg = f"{folha}. {titulo}"
        dx = df if dados_excel is None else dados_excel
        self.excel.append(
            {
                "nome": folha,
                "titulo": leg,
                "casas": casas,
                "colunas": [str(c) for c in dx.columns],
                "linhas": [
                    [
                        (
                            None
                            if (isinstance(v, float) and np.isnan(v))
                            else (v.item() if hasattr(v, "item") else v)
                        )
                        for v in r
                    ]
                    for r in dx.itertuples(index=False)
                ],
            }
        )
        if so_excel is not None:
            return
        align = align or "l" * df.shape[1]

        def cel(v):
            if v is None or (isinstance(v, (float, np.floating)) and np.isnan(v)):
                return ""
            if isinstance(v, (bool, np.bool_)):
                return str(v)
            if isinstance(v, (int, np.integer)):
                return fi(v)
            if isinstance(v, (float, np.floating)):
                return f(v, casas)
            return str(v).replace("|", "\\|")

        # como o kable() do R: colunas com a largura do texto mais comprido e traços na mesma medida (o pandoc usa-os
        # para as larguras relativas das colunas)
        cab = [cel(c) for c in df.columns]
        corpo = [[cel(v) for v in r] for r in df.itertuples(index=False)]
        larg = [
            max([3, len(cab[j])] + [len(r[j]) for r in corpo]) for j in range(len(cab))
        ]
        pad = lambda t, j: (
            t.rjust(larg[j])
            if align[j] == "r"
            else (t.center(larg[j]) if align[j] == "c" else t.ljust(larg[j]))
        )
        tracos = {
            "l": lambda w: ":" + "-" * (w - 1),
            "r": lambda w: "-" * (w - 1) + ":",
            "c": lambda w: ":" + "-" * (w - 2) + ":",
        }
        linhas = [
            "|" + "|".join(pad(cab[j], j) for j in range(len(cab))) + "|",
            "|" + "|".join(tracos[align[j]](larg[j]) for j in range(len(cab))) + "|",
        ]
        linhas += [
            "|" + "|".join(pad(r[j], j) for j in range(len(cab))) + "|" for r in corpo
        ]
        print(f"Table: {leg}\n\n" + "\n".join(linhas) + "\n")
        return numero

    def grava_excel(self, ficheiro, titulo, notas, fonte):
        with open(ficheiro, "w", encoding="utf-8") as fh:
            json.dump(
                {
                    "titulo": titulo,
                    "notas": notas,
                    "fonte": fonte,
                    "quadros": self.excel,
                },
                fh,
                ensure_ascii=False,
            )


class Figuras:
    def __init__(self, pasta):
        self.n = 0
        self.pasta = Path(pasta)
        self.pasta.mkdir(parents=True, exist_ok=True)
        self.ficheiros = []

    def figura(self, fig, nome, titulo, numero=None):
        """Grava a figura em PNG, com o tamanho com que foi feita, escreve-a em Markdown com a legenda e devolve o número
        (nos anexos, um número próprio, como B1)."""
        import os
        import matplotlib.pyplot as plt

        if numero is None:
            self.n += 1
            numero = self.n
        caminho = self.pasta / f"{nome}.png"
        largura, altura = (round(float(v), 2) for v in fig.get_size_inches())
        fig.savefig(caminho, dpi=220)
        self.ficheiros.append(caminho)
        if os.environ.get(
            "FIGURAS_300DPI"
        ):  # cópia a 300 dpi para os diapositivos (FIGURAS_300DPI=1)
            os.makedirs(f"{self.pasta}/300dpi", exist_ok=True)
            fig.savefig(f"{self.pasta}/300dpi/{nome}.png", dpi=300)
        plt.close(fig)
        print(
            f"![Figura {numero}. {titulo}]({caminho.as_posix()})"
            f"{{width={largura}in height={altura}in}}\n"
        )
        return numero

    def publica(self, destino):
        """Copia os PNG registados nesta execução para a pasta de resultados."""
        destino = Path(destino).resolve()
        if destino == self.pasta.resolve():
            return
        destino.mkdir(parents=True, exist_ok=True)
        for caminho in self.ficheiros:
            copy2(caminho, destino / caminho.name)


def eixo(ax, qual, valores, d=0, **kw):
    """Marcas de um eixo com os números escritos como no texto (vírgula decimal e ponto nos milhares)."""
    rotulos = [fi(v) if d == 0 else f(v, d) for v in valores]
    (ax.set_yticks if qual == "y" else ax.set_xticks)(valores, rotulos, **kw)


# ------------------------------------------------------------------------------------------------------------------
# coordenadas e vizinhos
# ------------------------------------------------------------------------------------------------------------------
_PARA_METROS = Transformer.from_crs(4326, 3763, always_xy=True)


def em_metros(lon, lat):
    """Coordenadas em graus para metros no sistema PT-TM06 (EPSG:3763; D10)."""
    x, y = _PARA_METROS.transform(np.asarray(lon, float), np.asarray(lat, float))
    return np.column_stack([x, y])


_PARA_GRAUS = Transformer.from_crs(3763, 4326, always_xy=True)


def coordenadas(x, y):
    """Pontos em metros (PT-TM06) escritos em graus, como no texto: «latitude; longitude», com 5 casas decimais (cerca de 1 m)."""
    lon, lat = _PARA_GRAUS.transform(np.asarray(x, float), np.asarray(y, float))
    return [
        f"{f(a, 5)}; {f(b, 5)}" for a, b in zip(np.atleast_1d(lat), np.atleast_1d(lon))
    ]


def vizinho(base, pontos, k=1):
    """Distância e índice do vizinho mais próximo de cada ponto (como o nn2() do R)."""
    d, i = cKDTree(base).query(pontos, k=k)
    return d, i


def conta_raio(base, pontos, raio):
    """Número de pontos da base a raio metros ou menos de cada ponto (como o frNN() do package dbscan)."""
    return np.asarray(
        cKDTree(base).query_ball_point(pontos, r=raio, return_length=True)
    )


def dist_k_vizinho(xy, k=4):
    """Distância de cada ponto ao seu k-ésimo vizinho (como o kNNdist() da aula 2)."""
    d, _ = cKDTree(xy).query(xy, k=k + 1)
    return d[:, k]


def cotovelo(d):
    """Cotovelo da curva das distâncias por ordem crescente: o ponto mais afastado da reta entre os extremos."""
    s = np.sort(d)
    n = len(s)
    x = np.arange(n) / (n - 1)
    y = (s - s[0]) / (s[-1] - s[0])
    i = int(np.argmax(x - y))
    return s[i], x[i]


def dbscan(xy, eps, min_pts):
    """DBSCAN (Ester et al., 1996) como na aula 2: 0 é ruído e as zonas são numeradas a partir de 1."""
    from sklearn.cluster import DBSCAN

    return DBSCAN(eps=eps, min_samples=min_pts).fit(xy).labels_ + 1


# ------------------------------------------------------------------------------------------------------------------
# medidas de associação e testes
# ------------------------------------------------------------------------------------------------------------------
def cramers_v(x, y):
    """V de Cramér como o cramersV() do package lsr (qui-quadrado com a correção de Yates nos quadros 2 x 2)."""
    t = pd.crosstab(pd.Series(np.asarray(x)), pd.Series(np.asarray(y))).to_numpy()
    t = t[t.sum(axis=1) > 0][:, t.sum(axis=0) > 0]
    chi2 = stats.chi2_contingency(t, correction=True)[0]
    return float(np.sqrt(chi2 / (t.sum() * (min(t.shape) - 1))))


def eta(x, y):
    """Medida de associação Eta entre uma variável quantitativa x e uma qualitativa y, como a função Eta() da aula 3:
    raiz da soma dos quadrados entre grupos a dividir pela soma dos quadrados total."""
    x = pd.Series(np.asarray(x, float))
    y = pd.Series(np.asarray(y))
    ok = x.notna() & y.notna()
    x, y = x[ok], y[ok]
    medias = x.groupby(y).transform("mean")
    return float(
        np.sqrt(((medias - x.mean()) ** 2).sum() / ((x - x.mean()) ** 2).sum())
    )


def teste_binomial(k, n, *, familia="binomial_principal", contraste="Todos os pares"):
    """Teste binomial exato (p = 0,5) e IC 95% de Clopper-Pearson, como o binom.test() do R."""
    r = stats.binomtest(int(k), int(n), 0.5)
    ic = r.proportion_ci(confidence_level=0.95, method="exact")
    regista_teste(
        "Binomial exato bilateral",
        int(k),
        r.pvalue,
        familia=familia,
        contraste=contraste,
        n=int(n),
        proporcao=r.statistic,
        nulo=0.5,
        ic95_inf=ic.low,
        ic95_sup=ic.high,
    )
    return r.pvalue, (ic.low, ic.high)


def auc(p, y):
    """Área sob a curva ROC pela estatística de Mann-Whitney (proporção de pares bem ordenados)."""
    p = np.asarray(p, float)
    y = np.asarray(y, bool)
    r = stats.rankdata(p)
    n1 = y.sum()
    n0 = (~y).sum()
    return float((r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def metricas(prev, real, positivo="Sim"):
    """Accuracy, sensitivity, specificity, precisão e balanced accuracy (como o confusionMatrix() do caret) e F1."""
    prev = np.asarray(prev) == positivo
    real = np.asarray(real) == positivo
    vp = (prev & real).sum()
    vn = (~prev & ~real).sum()
    fp = (prev & ~real).sum()
    fn = (~prev & real).sum()
    sens = vp / (vp + fn)
    esp = vn / (vn + fp)
    prec = vp / (vp + fp) if vp + fp else np.nan
    return {
        "Accuracy": (vp + vn) / len(real),
        "Sensitivity": sens,
        "Specificity": esp,
        "Pos Pred Value": prec,
        "Balanced Accuracy": (sens + esp) / 2,
        "F1": 2 * prec * sens / (prec + sens) if vp else 0.0,  # aula 3, slide 111
        "VP": int(vp),
        "FN": int(fn),
        "FP": int(fp),
        "VN": int(vn),
    }


# ------------------------------------------------------------------------------------------------------------------
# modelos de regressão
# ------------------------------------------------------------------------------------------------------------------
def nome_termo(t):
    """Nomes dos coeficientes como no R: «Tipo[T.Com semáforo]» passa a «TipoCom semáforo»."""
    m = re.match(r"^(?:C\((\w+)[^\[]*|(\w+))\[T\.(.*)\]$", t)
    return (m.group(1) or m.group(2)) + m.group(3) if m else t


def logistica(formula, data, grupos=None):
    """Regressão logística (GLM binomial, como o glm(..., family = binomial) do R). Com grupos, os erros-padrão são
    agrupados (cluster-robust): os casos do mesmo grupo podem estar correlacionados, e os de grupos diferentes não.
    """
    modelo = smf.glm(formula, data=data, family=sm.families.Binomial())
    if grupos is None:
        res = modelo.fit()
    else:
        res = modelo.fit(
            cov_type="cluster", cov_kwds={"groups": pd.factorize(np.asarray(grupos))[0]}
        )
    return regista_modelo(res, "Logística binomial")


def tabela_or(res, z=1.96, tirar=("Intercept", "Concelho")):
    """Razões de chances (ou de taxas) com IC 95% de Wald e valor-p; sem a constante e os concelhos."""
    p = res.params
    se = res.bse
    pv = res.pvalues
    t = pd.DataFrame(
        {
            "Termo": [nome_termo(i) for i in p.index],
            "OR": np.exp(p.values),
            "IC_inf": np.exp(p.values - z * se.values),
            "IC_sup": np.exp(p.values + z * se.values),
            "p": pv.values,
        }
    )
    return t[
        ~t["Termo"].str.contains("|".join(tirar)) & (t["Termo"] != "alpha")
    ].reset_index(drop=True)


def binomial_negativa(formula, data, grupos=None):
    """Regressão binomial negativa com o theta estimado por máxima verosimilhança (como o glm.nb() do package MASS). Com
    grupos, os erros-padrão são agrupados, como na logistica()."""
    pois = smf.glm(formula, data=data, family=sm.families.Poisson()).fit()
    mod = smf.negativebinomial(formula, data=data, loglike_method="nb2")
    cov = (
        {}
        if grupos is None
        else {
            "cov_type": "cluster",
            "cov_kwds": {"groups": pd.factorize(np.asarray(grupos))[0]},
        }
    )
    res = mod.fit(
        start_params=np.append(pois.params.values, 1.0),
        method="newton",
        maxiter=200,
        disp=0,
        **cov,
    )
    if not res.mle_retvals.get("converged", True):
        res = mod.fit(
            start_params=res.params.values, method="bfgs", maxiter=2000, disp=0, **cov
        )
    res.theta = 1 / res.params["alpha"]
    return regista_modelo(res, "Binomial negativa", medida="Razão de contagens")


def quadricula(x, y, lado=1000):
    """Quadrícula de lado metros (por omissão, 1 km) em que fica cada ponto, para agrupar os erros-padrão (D24)."""
    return (
        np.floor(np.asarray(x) / lado).astype(int).astype(str)
        + "_"
        + np.floor(np.asarray(y) / lado).astype(int).astype(str)
    )


def clogit(y, X, grupos):
    """Regressão logística condicional, um estrato por acidente (como o clogit() do package survival)."""
    X = pd.DataFrame(X).astype(float)
    modelo = ConditionalLogit(np.asarray(y, float), X, groups=np.asarray(grupos))
    with warnings.catch_warnings(record=True) as avisos:
        warnings.simplefilter("always")
        res = modelo.fit(disp=0, method="newton", maxiter=100)
    score = float(np.max(np.abs(modelo.score(np.asarray(res.params)))))
    res.pacd_score = score
    res.pacd_avisos = " | ".join(f"{a.category.__name__}: {a.message}" for a in avisos)
    res.pacd_convergiu = bool(
        np.isfinite(res.params).all() and np.isfinite(res.bse).all()
        and np.isfinite(score) and score < 1e-4
        and not any(a.category.__name__ == "ConvergenceWarning" for a in avisos)
    )
    # Identificar o ajuste exato, sem ocultar avisos nem mudar o estimador.
    for a in avisos:
        warnings.warn(f"Termos {list(X.columns)}: {a.message}", a.category, stacklevel=2)
    if not res.pacd_convergiu:
        warnings.warn(f"Ajuste condicional a rever: {list(X.columns)}; score={score:.6g}", RuntimeWarning, stacklevel=2)
    return regista_modelo(res, "Logística condicional")


def tabela_clogit(res):
    p = res.params
    se = res.bse
    return pd.DataFrame(
        {
            "Termo": p.index,
            "OR": np.exp(p.values),
            "IC_inf": np.exp(p.values - Z95 * se.values),
            "IC_sup": np.exp(p.values + Z95 * se.values),
            "p": res.pvalues.values,
        }
    )


# ------------------------------------------------------------------------------------------------------------------
# treino e teste, under-sampling e árvore de classificação (aula 3)
# ------------------------------------------------------------------------------------------------------------------
def divide(ids, fracao, semente):
    """Escolhe ao acaso a fração dos identificadores que vai para o treino."""
    rng = np.random.default_rng(semente)
    return rng.choice(
        np.asarray(ids), size=int(round(len(ids) * fracao)), replace=False
    )


def under_sampling(df, y, semente):
    """Como o downSample() do caret: de cada classe ficam tantos casos como na classe mais pequena, ao acaso."""
    rng = np.random.default_rng(semente)
    n = df[y].value_counts().min()
    partes = [
        g.iloc[rng.choice(len(g), size=n, replace=False)]
        for _, g in df.groupby(y, observed=True, sort=True)
    ]
    return pd.concat(partes).reset_index(drop=True)


def over_sampling(df, y, semente):
    """Como o upSample() do caret: cada classe com menos casos do que a maior é substituída por uma amostra com reposição
    do tamanho da maior; a maior fica como está."""
    rng = np.random.default_rng(semente)
    n = df[y].value_counts().max()
    partes = [
        g if len(g) == n else g.iloc[rng.choice(len(g), size=n, replace=True)]
        for _, g in df.groupby(y, observed=True, sort=True)
    ]
    return pd.concat(partes).reset_index(drop=True)


class Arvore:
    """Árvore de classificação com as regras do package tree do R usado na aula 3 (grow.c do package): só se divide um
    nó com minsize ou mais casos, cada lado fica com pelo menos mincut casos, e a divisão escolhida é a que mais baixa a
    deviance, desde que a baixe em mais de mindev vezes a deviance da raiz. Nas variáveis qualitativas, as categorias
    ordenam-se pela proporção da 2.ª classe e as que têm a mesma proporção ficam juntas. Na previsão, um caso com uma
    categoria que o nó não viu fica nesse nó, como no predict() do package tree."""

    def __init__(self, mincut=5, minsize=10, mindev=0.01):
        self.mincut, self.minsize, self.mindev = mincut, minsize, mindev

    @staticmethod
    def _dev(n1, n):
        n1 = np.asarray(n1, float)
        n = np.asarray(n, float)
        n0 = n - n1
        with np.errstate(divide="ignore", invalid="ignore"):
            t = np.where(
                n0 > 0, n0 * np.log(np.where(n > 0, n0 / n, 1)), 0.0
            ) + np.where(n1 > 0, n1 * np.log(np.where(n > 0, n1 / n, 1)), 0.0)
        return -2 * t

    def fit(self, X, y, classes=("Não", "Sim")):
        self.classes = classes
        self.vars = list(X.columns)
        self.num = {
            v: pd.api.types.is_numeric_dtype(X[v])
            and not pd.api.types.is_bool_dtype(X[v])
            for v in self.vars
        }
        self.X = {
            v: (X[v].to_numpy(float) if self.num[v] else X[v].astype(str).to_numpy())
            for v in self.vars
        }
        self.y = (np.asarray(y) == classes[1]).astype(float)
        self.ordem = {
            v: [
                str(c)
                for c in (
                    X[v].cat.categories
                    if isinstance(X[v].dtype, pd.CategoricalDtype)
                    else sorted(set(self.X[v]))
                )
            ]
            for v in self.vars
            if not self.num[v]
        }
        self.nos = []
        self.raiz_dev = float(self._dev(self.y.sum(), len(self.y)))
        self._cresce(np.arange(len(self.y)))
        self.usadas = list(
            dict.fromkeys(no["var"] for no in self.nos if "var" in no)
        )  # pela ordem dos nós, como o summary() do R
        return self

    def _melhor(self, idx, alvo):
        """A divisão com a menor deviance dos dois lados, abaixo do alvo; empates: a primeira encontrada."""
        y = self.y[idx]
        n = len(idx)
        melhor, bval = None, np.inf
        for v in self.vars:
            x = self.X[v][idx]
            if self.num[v]:
                o = np.argsort(x, kind="mergesort")
                xs = x[o]
                c1 = np.cumsum(y[o])
                k = np.arange(1, n)
                valido = (
                    (xs[1:] != xs[:-1]) & (k >= self.mincut) & (n - k >= self.mincut)
                )
                if not valido.any():
                    continue
                dv = np.where(
                    valido,
                    self._dev(c1[:-1], k) + self._dev(c1[-1] - c1[:-1], n - k),
                    np.inf,
                )
                j = int(np.argmin(dv))
                val = dv[j]
                corte = ("<", (xs[j] + xs[j + 1]) / 2)
            else:
                cats, inv = np.unique(x, return_inverse=True)
                if len(cats) < 2:
                    continue
                nk = np.bincount(inv).astype(float)
                sk = np.bincount(inv, weights=y)
                if len(cats) == 2:
                    if nk.min() < self.mincut:
                        continue
                    val = float(self._dev(sk[0], nk[0]) + self._dev(sk[1], nk[1]))
                    corte = ("em", {cats[0]}, {cats[1]})
                else:
                    pr = sk / nk
                    val = np.inf
                    corte = None
                    for fence in np.unique(pr)[1:]:
                        esq = pr < fence
                        nl = nk[esq].sum()
                        nr = n - nl
                        if nl < self.mincut or nr < self.mincut:
                            continue
                        dv = float(
                            self._dev(sk[esq].sum(), nl) + self._dev(sk[~esq].sum(), nr)
                        )
                        if dv < val:
                            val, corte = dv, ("em", set(cats[esq]), set(cats[~esq]))
                    if corte is None:
                        continue
            if val < alvo and val < bval:
                bval, melhor = val, (v, corte)
        return melhor

    def _cresce(self, idx, rotulo="raiz", num=1, prof=0):
        i = len(self.nos)
        dev = float(self._dev(self.y[idx].sum(), len(idx)))
        no = {
            "n": len(idx),
            "p": float(self.y[idx].mean()),
            "dev": dev,
            "rotulo": rotulo,
            "num": num,
            "prof": prof,
        }
        self.nos.append(no)
        if len(idx) < self.minsize:
            return i
        alvo = dev - self.mindev * self.raiz_dev
        if alvo <= 1e-6 * self.raiz_dev:
            return i
        melhor = self._melhor(idx, alvo)
        if melhor is None:
            return i
        v, corte = melhor
        x = self.X[v][idx]
        esq = x < corte[1] if corte[0] == "<" else np.isin(x, list(corte[1]))
        no.update({"var": v, "corte": corte})
        if corte[0] == "<":
            r_esq, r_dir = f"{v} < {corte[1]:g}", f"{v} > {corte[1]:g}"
        else:
            r_esq, r_dir = (
                f"{v}: " + ",".join(c for c in self.ordem[v] if c in lado)
                for lado in corte[1:]
            )
        no["esq"] = self._cresce(idx[esq], r_esq, 2 * num, prof + 1)
        no["dir"] = self._cresce(idx[~esq], r_dir, 2 * num + 1, prof + 1)
        return i

    def prob(self, X):
        out = np.empty(len(X))
        cols = {
            v: (X[v].to_numpy(float) if self.num[v] else X[v].astype(str).to_numpy())
            for v in self.vars
        }
        for r in range(len(X)):
            no = self.nos[0]
            while "var" in no:
                x = cols[no["var"]][r]
                c = no["corte"]
                if c[0] == "<":
                    no = self.nos[no["esq"] if x < c[1] else no["dir"]]
                elif x in c[1]:
                    no = self.nos[no["esq"]]
                elif x in c[2]:
                    no = self.nos[no["dir"]]
                else:
                    break  # categoria que o nó não viu no treino
            out[r] = no["p"]
        return out

    def classe(self, X):
        return np.where(self.prob(X) > 0.5, self.classes[1], self.classes[0])

    def __str__(self):
        """A árvore escrita como o print() do package tree: nó), divisão, n, deviance, classe e (probabilidades); * = folha."""
        linhas = [
            f"nó), divisão, n, deviance, classe, (prob. {self.classes[0]}, {self.classes[1]}); * = folha"
        ]
        for no in self.nos:
            classe = self.classes[1] if no["p"] > 0.5 else self.classes[0]
            linhas.append(
                f"{'  ' * no['prof']}{no['num']}) {no['rotulo']} {no['n']} {float(f"{no['dev']:.4g}"):g} {classe} ( {1 - no['p']:.4f} {no['p']:.4f} )"
                + (" *" if "var" not in no else "")
            )
        return "\n".join(linhas)

    def folhas(self):
        return sum(1 for no in self.nos if "var" not in no)
