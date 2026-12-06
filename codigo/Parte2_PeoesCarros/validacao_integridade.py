"""Quantifica o efeito de cada correção de integridade sobre a pergunta 2."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest, chi2
from threadpoolctl import threadpool_limits

from investigacao import descreve_pares, risco_em_pares
from metodos import clogit, wald_firth
from preparacao import ANOS, carrega
from sensibilidade import (
    AJUSTE_CONDUTORES,
    coeficientes,
    covariaveis_condutor,
    discordantes,
    ligeiros_com_idade,
    pares_elegiveis,
)


def reconstitui_antes(dados):
    """Reproduz a antiga projeção, incluindo as repetições, para comparação.

    Usa a correspondência entre linhas de origem; não deduplica com base apenas
    nos preditores e não volta a ler os Excel. «Grupo_etario_original» preserva
    exatamente a classificação anterior à expansão e à inferência dos 60–64.
    """
    base = dados["cond"].drop_duplicates(["Ano", "Linha_fonte"]).copy()
    base["Grupo_etario"] = base.Grupo_etario_original
    repetidas = dados["linhas_condutores_consolidadas"].rename(columns={
        "ano": "Ano", "linha_excel_conservada": "Linha_fonte",
    })
    copias = repetidas.merge(base, on=["Ano", "Linha_fonte"], validate="m:1")
    copias["Linha_fonte"] = copias.linha_excel
    return (
        pd.concat([base, copias[base.columns]], ignore_index=True)
        .sort_values(["Ano", "Linha_fonte"], kind="stable")
        .reset_index(drop=True)
    )


def cenarios_condutores(dados):
    """Decompõe o efeito da consolidação, expansão e reconstrução etária."""
    cond = dados["cond"]
    simples = cond.drop_duplicates(["Ano", "Linha_fonte"]).copy()
    simples["Grupo_etario"] = simples.Grupo_etario_original
    idade_omissa = cond.copy()
    idade_omissa.loc[idade_omissa.Idade_60_64_inferida, "Grupo_etario"] = "sem grupo"
    return {
        "Antes": reconstitui_antes(dados),
        "Sem repetições; sem expansão": simples,
        "Contagens expandidas; idade 60–64 desconhecida": idade_omissa,
        "Corrigido; 60–64 inferido": cond,
    }


class ValidacaoIntegridade:
    """Exporta denominadores, ajustes, testes e efeito das correções."""

    def __init__(self, dados, saida):
        self.dados = dados
        self.saida = Path(saida)
        self.saida.mkdir(parents=True, exist_ok=True)

    def grava(self, nome, tabela):
        tabela.to_csv(self.saida / f"{nome}.csv", index=False, encoding="utf-8")

    def executa(self):
        self.grava("fontes_por_ano", self.dados["auditoria_condutores"])
        self.grava("repeticoes_por_lesao", self.dados["auditoria_lesoes_condutores"])
        # A correspondência individual é local; os resultados públicos são agregados.
        privado = self.saida.parents[1] / "cache/correcao_condutores"
        privado.mkdir(parents=True, exist_ok=True)
        self.dados["linhas_condutores_consolidadas"].to_csv(
            privado / "linhas_consolidadas.csv", index=False
        )
        fluxos, coef, ajustes, testes, riscos, idades = [], [], [], [], [], []
        for nome, cond in cenarios_condutores(self.dados).items():
            print(nome, flush=True)
            dados = {**self.dados, "cond": cond}
            ligeiros, limite = ligeiros_com_idade(cond)
            pares = pares_elegiveis(dados, ligeiros)
            disc = discordantes(pares, "Idade_w")
            base = covariaveis_condutor(disc).assign(Idade10=disc.Idade_w / 10)
            sem_infracao = [
                "Não identificada", "Obstáculo imprevisto na faixa de rodagem",
                "Encandeamento", "Falha mecânica do veiculo",
                "Rebentamento de pneumático", "Queda de carga ou objecto",
            ]
            base["Infraccao"] = ~(
                base.Inf_comp.isin(sem_infracao) | base.Inf_comp.isna()
            )
            base["Mudanca"] = base.Accoes.str.lower().str.contains(
                "mudança de direc", na=False
            )
            fluxos.append({
                "cenario": nome, "condutores": len(cond),
                "feridos_graves": int(cond.Lesao.eq("Ferido grave").sum()),
                "mortos": int(cond.Lesao.eq("Morto").sum()),
                "idade_sem_grupo": int(cond.Grupo_etario.eq("sem grupo").sum()),
                "idade_varios": int(cond.Grupo_etario.eq("vários").sum()),
                "idade_60_64": int(cond.Grupo_etario.eq("60-64").sum()),
                "colisoes_elegiveis": pares["Id.Acidente"].nunique(),
                "pares_discordantes": disc["Id.Acidente"].nunique(),
                "limite_tukey": limite,
            })
            idade = cond.groupby(["Ano", "Grupo_etario"]).size().rename("condutores")
            idades.append(idade.reset_index().assign(cenario=nome))
            resumo = descreve_pares(pares)
            resumo = resumo.loc[resumo["Diferença"].gt(0)]
            risco = risco_em_pares(resumo)
            riscos.append({"cenario": nome, **risco, "razao_riscos": (
                (risco["Só antigo"] + risco["Ambos"])
                / (risco["Só recente"] + risco["Ambos"])
            )})
            caso = base.loc[base.Grave].set_index("Id.Acidente").Idade_w
            controlo = base.loc[~base.Grave].set_index("Id.Acidente").Idade_w
            n = len(caso)
            k = int(caso.gt(controlo.reindex(caso.index)).sum())
            b = binomtest(k, n, p=0.5)
            ic = b.proportion_ci(method="exact")
            testes.append({
                "cenario": nome, "teste": "Binomial exato bilateral",
                "hipotese_nula": "Probabilidade de o caso ser o mais antigo = 0,5",
                "estatistica": k, "n": n, "gl": np.nan,
                "proporcao": b.statistic, "ic95_inf": ic.low,
                "ic95_sup": ic.high, "valor_p": b.pvalue,
            })
            modelos = {}
            especificacoes = {
                "M1": ["Idade10"],
                "M2": ["Idade10", *AJUSTE_CONDUTORES],
                "M3": ["Idade10", *AJUSTE_CONDUTORES, "Infraccao", "Mudanca"],
                "M2 sem idade": AJUSTE_CONDUTORES,
            }
            for modelo, termos in especificacoes.items():
                r = clogit(base.Grave, base[termos], base["Id.Acidente"])
                modelos[modelo] = r
                coef.append(coeficientes(modelo, r).assign(cenario=nome))
                score = r.pacd_score
                ajustes.append({
                    "cenario": nome, "modelo": modelo, "pares": n,
                    "condutores": len(base), "n_parametros": len(r.params),
                    "logverosimilhanca": r.llf,
                    "aic": r.aic,
                    "estimador": "Firth",
                    "logverosimilhanca_penalizada": r.penalized_llf,
                    "max_score_absoluto": score,
                    "convergiu": r.pacd_convergiu,
                    "condicao_informacao": r.pacd_condicao_info,
                    "erros_padrao_finitos": bool(np.isfinite(r.bse).all()),
                    "coeficientes_finitos": bool(np.isfinite(r.params).all()),
                })
            wald, p_idade = wald_firth(modelos["M2"], ["Idade10"])
            testes.append({
                "cenario": nome, "teste": "Wald M2 (Firth)",
                "hipotese_nula": "Coeficiente da idade do carro igual a zero",
                "estatistica": wald, "gl": 1, "n": n,
                "valor_p": p_idade,
            })
        self.grava("fluxo_amostras", pd.DataFrame(fluxos))
        self.grava("coeficientes", pd.concat(coef, ignore_index=True))
        self.grava("ajustes", pd.DataFrame(ajustes))
        testes = pd.DataFrame(testes)
        testes["abaixo_0_05"] = testes.valor_p.lt(0.05)
        self.grava("testes", testes)
        self.grava("riscos_absolutos", pd.DataFrame(riscos))
        self.grava("idades_por_ano", pd.concat(idades, ignore_index=True))
        return pd.DataFrame(fluxos)


def manifesto_fontes(ansr, saida):
    """Regista os conteúdos usados; não depende apenas da data de modificação."""
    caminhos = [Path(ansr) / f"acidentes-{ano}.xlsx" for ano in ANOS]
    caminhos += sorted(Path(__file__).parent.glob("*.py"))
    manifesto = [{
        "ficheiro": f.name, "bytes": f.stat().st_size,
        "sha256": hashlib.file_digest(f.open("rb"), "sha256").hexdigest(),
    } for f in caminhos]
    Path(saida, "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def main():
    raiz = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ansr", type=Path, required=True)
    parser.add_argument("--cache", type=Path, default=raiz / "outputs/cache/dados_preparados.pkl")
    parser.add_argument("--saida", type=Path, default=raiz / "outputs/validacao/integridade")
    args = parser.parse_args()
    with threadpool_limits(limits=4):
        dados = carrega(args.ansr, args.cache)
        print(ValidacaoIntegridade(dados, args.saida).executa().to_string(index=False))
        manifesto_fontes(args.ansr, args.saida)


if __name__ == "__main__":
    main()
