"""Reconstitui e valida os dois ajustes recentes dos peões com os dados ANSR."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from threadpoolctl import threadpool_limits

import atropelante
import preparacao
from firth_peoes import ajusta_firth_peoes, diagnostico, testa_sintetico
from exportacao_analise import ExportacaoAnalise, no_bloco


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ansr", type=Path, required=True)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--saida", type=Path, required=True)
    args = parser.parse_args()
    args.saida.mkdir(parents=True, exist_ok=True)
    with threadpool_limits(limits=4):
        testa_sintetico()
        dados = preparacao.carrega(args.ansr, args.cache)
        assert len(dados["cond"]) == 605188
        contagem = pd.read_excel(args.ansr/"acidentes-2024.xlsx",
            sheet_name="30dias_acV", usecols=["Id. Acidente","Num veículos envolvidos"])
        contagem.columns = ["Id.Acidente","Veículos"]
        contagem["Id.Acidente"] = contagem["Id.Acidente"].map(preparacao.texto)
        contagem["Veículos"] = pd.to_numeric(contagem["Veículos"], errors="coerce")
        lig, fluxo, _ = atropelante.liga_veiculo(dados["acid"], dados["cond"], dados["pe"],
            contagem.set_index("Id.Acidente").Veículos)
        leves = atropelante.base_modelo(lig[lig.Tipo_veiculo.eq("Passageiros")])
        formula = "Grave ~ Idade10 + " + atropelante.AJUSTE
        rows, diags, contagens = [], [], []
        for nome, d, n in (
            ("Apenas 2023–2024", leves[leves.Ano.ge(2023)], 5865),
            ("Apenas 2024", leves[leves.Ano.eq(2024)], 2926),
        ):
            assert len(d) == n
            m = smf.glm(formula, d, family=sm.families.Binomial())
            assert len(m.endog) == n
            diag = diagnostico(m)
            diag["modelo"] = nome
            diags.append(diag)
            print("DIAGNÓSTICO", json.dumps(diag, ensure_ascii=False), flush=True)
            for var in ["Na_passadeira", "Sexo_peao", "Idade_peao", "Luz", "Tempo", "Limite", "Meio", "Distrito", "Ano"]:
                c = d.groupby(var, observed=True).Grave.agg(Peoes="size", Graves="sum").reset_index()
                c = c.rename(columns={var:"nivel"})
                c["variavel"], c["modelo"] = var, nome
                contagens.append(c)
                if var == "Na_passadeira":
                    print(nome, var, c.to_string(index=False), flush=True)
            a = ajusta_firth_peoes(m, d["Id.Acidente"], "BFGS")
            b = ajusta_firth_peoes(m, d["Id.Acidente"], "trust-exact")
            np.testing.assert_allclose(a.params, b.params, rtol=1e-4, atol=1e-4)
            np.testing.assert_allclose(a.bse, b.bse, rtol=1e-4, atol=1e-4)
            for res in (a, b):
                assert np.isfinite(res.params).all() and np.isfinite(res.bse).all()
                assert np.isfinite(res.conf_int()).all().all() and (res.bse > 0).all()
                ci = res.conf_int()
                for termo in res.params.index:
                    rows.append({"modelo":nome,"otimizador":res.pacd_metodo,"termo":termo,
                        "n":n,"acidentes":res.n_groups,"coeficiente":res.params[termo],
                        "erro_padrao":res.bse[termo],"OR":np.exp(res.params[termo]),
                        "IC_inf":np.exp(ci.loc[termo,0]),"IC_sup":np.exp(ci.loc[termo,1]),
                        "valor_p":res.pvalues[termo],"score":res.pacd_score,
                        "condicao_informacao":res.pacd_condicao_info})
            print("FIRTH PEÕES VALIDADO", nome, "n", n, "acidentes", a.n_groups,
                  "OR idade", np.exp(a.params.Idade10), "IC", np.exp(a.conf_int().loc["Idade10"]).tolist(),
                  "p", a.pvalues.Idade10, "score", a.pacd_score, flush=True)
        pd.DataFrame(rows).to_csv(args.saida/"coeficientes.csv", index=False)
        pd.concat(contagens, ignore_index=True).to_csv(args.saida/"categorias.csv", index=False)
        (args.saida/"diagnostico.json").write_text(json.dumps(diags,ensure_ascii=False,indent=2),encoding="utf-8")
        auditoria = ExportacaoAnalise()
        with no_bloco(auditoria,"p2-peao-veiculo"):
            idade, modelos, marg = atropelante.testa_idade(lig)
        assert len(modelos) == 6 and np.isfinite(modelos[["OR por 10 anos","IC inf.","IC sup."]]).all().all()
        ajustes = pd.DataFrame(auditoria.ajustes)
        assert len(ajustes) == 6
        assert ajustes.convergiu.all() and ajustes.coeficientes_finitos.all() and ajustes.erros_padrao_finitos.all(), ajustes
        for nome in ("Apenas 2023–2024", "Apenas 2024"):
            r = modelos.loc[modelos.Análise.eq(nome)].iloc[0]
            ref = next(x for x in rows if x["modelo"]==nome and x["otimizador"]=="BFGS" and x["termo"]=="Idade10")
            np.testing.assert_allclose([r["OR por 10 anos"],r["IC inf."],r["IC sup."]],[ref["OR"],ref["IC_inf"],ref["IC_sup"]],rtol=1e-5)
        modelos.to_csv(args.saida/"modelos.csv",index=False)
        ajustes.to_csv(args.saida/"ajustes.csv",index=False)
        pd.DataFrame([marg]).to_csv(args.saida/"margens.csv",index=False)
        print(modelos.to_string(index=False),flush=True)
        print("Todos os seis modelos de peões: coeficientes e erros-padrão finitos; resultados consistentes.",flush=True)


if __name__ == "__main__":
    main()
