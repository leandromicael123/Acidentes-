"""Exporta tabelas, modelos e testes enquanto a análise é executada."""

import csv
import re
import unicodedata
from collections import Counter
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.stats.multitest import multipletests

_ATIVA = ContextVar("auditoria", default=None)
ALFA = 0.05


def csv_tabela(frame, path):
    frame.to_csv(path, index=False, encoding="utf-8-sig")


@contextmanager
def no_bloco(registo, bloco):
    """Associa os ajustes aos blocos que os usam."""
    token = _ATIVA.set((registo, bloco) if registo else None)
    try:
        yield
    finally:
        _ATIVA.reset(token)


def regista_modelo(resultado, familia, medida="OR", especificacao=None):
    """Regista um ajuste e devolve o mesmo objeto para o código chamador."""
    estado = _ATIVA.get()
    if estado is not None:
        auditoria, bloco = estado
        auditoria.modelo(resultado, familia, medida, bloco, especificacao)
    return resultado


def regista_teste(teste, estatistica, p, *, familia, **contexto):
    estado = _ATIVA.get()
    if estado is not None:
        auditoria, bloco = estado
        auditoria.testes.append(
            {
                "bloco": bloco,
                "familia": familia,
                "teste": teste,
                "estatistica": estatistica,
                "valor_p": p,
                **contexto,
            }
        )
    return p


class ExportacaoAnalise:
    """Conserva estimativas completas e liga cada saída à origem no relatório."""

    def __init__(self):
        self.contagem = Counter()
        self.ajustes = []
        self.coeficientes = []
        self.testes = []

    def modelo(self, res, familia, medida, bloco, especificacao=None):
        self.contagem[bloco] += 1
        chave = f"{bloco}-{self.contagem[bloco]:02}"
        termos = list(res.params.index)
        modelo = res.model
        llf = float(res.llf)
        self.ajustes.append(
            {
                "id_modelo": chave,
                "bloco": bloco,
                "familia": familia,
                "formula_ou_termos": especificacao
                or getattr(modelo, "formula", " + ".join(termos)),
                "n": int(res.nobs),
                "grupos_modelo": getattr(res, "n_groups", None),
                "gl_residuos": getattr(res, "df_resid", None),
                "logverosimilhanca": llf,
                "logverosimilhanca_penalizada": getattr(res, "penalized_llf", None),
                "condicao_informacao": getattr(res, "pacd_condicao_info", None),
                "aic": getattr(res, "aic", 2 * (len(termos) - llf)),
                "tipo_covariancia": getattr(res, "cov_type", "verosimilhanca"),
                "avisos_ajuste": getattr(res, "pacd_avisos", ""),
                "max_score_absoluto": getattr(res, "pacd_score", None),
                "coeficientes_finitos": bool(np.isfinite(res.params).all()),
                "erros_padrao_finitos": bool(np.isfinite(res.bse).all()),
                "convergiu": getattr(
                    res, "pacd_convergiu", getattr(res, "converged", getattr(res, "mle_retvals", {}).get("converged"))
                ),
            }
        )
        ci = np.asarray(res.conf_int())
        beta = res.params.to_numpy()
        with np.errstate(over="ignore"):
            tabela = pd.DataFrame(
                {
                    "id_modelo": chave,
                    "termo": termos,
                    "coeficiente": beta,
                    "erro_padrao": res.bse.to_numpy(),
                    "estatistica_wald": res.tvalues.to_numpy(),
                    "valor_p": res.pvalues.to_numpy(),
                    "ic95_inf": ci[:, 0],
                    "ic95_sup": ci[:, 1],
                    "medida": medida,
                    "efeito_exp": np.exp(beta),
                    "efeito_ic95_inf": np.exp(ci[:, 0]),
                    "efeito_ic95_sup": np.exp(ci[:, 1]),
                }
            )
        alfa = tabela.termo.eq("alpha")
        tabela.loc[
            alfa, ["medida", "efeito_exp", "efeito_ic95_inf", "efeito_ic95_sup"]
        ] = ["Dispersão", None, None, None]
        self.coeficientes.append(tabela)

    def grava(self, pasta, quadros):
        pasta = Path(pasta)
        for sub in ("modelos", "testes", "quadros"):
            (pasta / sub).mkdir(parents=True, exist_ok=True)
        a = pd.DataFrame(self.ajustes)
        c = pd.concat(self.coeficientes, ignore_index=True)
        c["abaixo_0_05_sem_ajuste"] = sinaliza(c.valor_p)
        csv_tabela(a, pasta / "modelos/ajustes.csv")
        csv_tabela(c, pasta / "modelos/coeficientes.csv")
        t = pd.DataFrame(self.testes)
        t["abaixo_0_05_sem_ajuste"] = sinaliza(t.valor_p)
        t["valor_p_holm"] = np.nan
        # Famílias com vários contrastes comparáveis foram definidas na análise.
        for familia in ("correlacoes_comercio", "binomial_por_faixa", "moran_cidades"):
            grupo = t.familia.eq(familia) & t.valor_p.notna()
            if grupo.any():
                t.loc[grupo, "valor_p_holm"] = multipletests(
                    t.loc[grupo, "valor_p"], method="holm"
                )[1]
        t["abaixo_0_05_holm"] = sinaliza(t.valor_p_holm)
        csv_tabela(t, pasta / "testes/testes_relatorio.csv")
        grava_quadros(pasta / "quadros", quadros)


def sinaliza(p):
    return p.lt(ALFA).astype("boolean").where(p.notna())


def grava_quadros(pasta, quadros):
    """Exporta também os quadros que só aparecem no suplemento."""
    indice = []
    for i, quadro in enumerate(quadros, start=1):
        texto = (
            unicodedata.normalize("NFKD", quadro["nome"])
            .encode("ascii", "ignore")
            .decode()
        )
        nome = f"{i:02}_{re.sub(r'[^a-z0-9]+', '_', texto.lower()).strip('_')}.csv"
        with (pasta / nome).open("w", encoding="utf-8-sig", newline="") as saida:
            writer = csv.writer(saida)
            writer.writerow(quadro["colunas"])
            writer.writerows(quadro["linhas"])
        indice.append(
            {
                "ficheiro": nome,
                "nome": quadro["nome"],
                "descricao": quadro["titulo"],
                "linhas": len(quadro["linhas"]),
            }
        )
    # Remover apenas exportações numeradas que já não pertencem ao índice.
    atuais = {linha["ficheiro"] for linha in indice}
    for caminho in pasta.glob("*.csv"):
        if re.fullmatch(r"\d+_[a-z0-9_]+\.csv", caminho.name) and caminho.name not in atuais:
            caminho.unlink()
    csv_tabela(pd.DataFrame(indice), pasta / "indice.csv")
