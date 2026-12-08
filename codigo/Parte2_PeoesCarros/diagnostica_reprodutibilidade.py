"""Diagnostica diferenças de reprodução sem alterar os resultados nem as tolerâncias."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

RTOL, ATOL = 1e-8, 1e-10
FICHEIROS = [
    "passadeiras.csv", "locais_previsao.csv", "locais_diferencas.csv",
    "condutores.csv", "condutores_diferencas.csv",
    "ganhos_locais.csv", "erros_locais.csv", "importancia_locais.csv",
    "curvas_condutores.csv", "calibracao_condutores.csv",
    "erros_condutores.csv", "importancia_condutores.csv",
    "validacao/omissos_coeficientes.csv", "validacao/omissos_ajustes.csv",
    "validacao/omissos_testes.csv", "validacao/tukey_coeficientes.csv",
    "validacao/tukey_ajustes.csv", "validacao/tukey_testes.csv",
    "validacao/osm_2024_metricas.csv", "validacao/osm_2024_testes.csv",
]
CHAVES = ("id_modelo", "termo", "Ano", "Modelo", "Referência", "Métrica",
          "Lugares", "cartografia", "fonte", "unidade", "analise")

def valor(x):
    if pd.isna(x):
        return None
    if isinstance(x, np.generic):
        return x.item()
    return x

def diagnostica(ref, novo):
    ficheiros = list(FICHEIROS)
    estrutura = []
    for sub in ("analise/quadros", "analise/modelos"):
        a = {p.name for p in (ref / sub).glob("*.csv")}
        b = {p.name for p in (novo / sub).glob("*.csv")}
        if a != b:
            estrutura.append({"pasta": sub, "em_falta": sorted(a-b), "novos": sorted(b-a)})
        ficheiros.extend(f"{sub}/{nome}" for nome in sorted(a | b))
    resumo, detalhes = [], []
    for nome in ficheiros:
        try:
            a, b = pd.read_csv(ref / nome), pd.read_csv(novo / nome)
            pd.testing.assert_frame_equal(a, b, check_exact=False, rtol=RTOL, atol=ATOL)
        except (AssertionError, FileNotFoundError) as exc:
            item = {"ficheiro": nome, "erro": str(exc).splitlines()[0]}
            resumo.append(item)
            if not (ref / nome).exists() or not (novo / nome).exists():
                continue
            if a.shape != b.shape or not a.columns.equals(b.columns):
                item.update({"dimensoes_anteriores": list(a.shape), "dimensoes_novas": list(b.shape)})
                continue
            for col in a.columns:
                x, y = a[col], b[col]
                numerico = (pd.api.types.is_numeric_dtype(x) and pd.api.types.is_numeric_dtype(y)
                            and not pd.api.types.is_bool_dtype(x) and not pd.api.types.is_bool_dtype(y))
                if numerico:
                    xx, yy = x.to_numpy(dtype=float), y.to_numpy(dtype=float)
                    dif = ~np.isclose(xx, yy, rtol=RTOL, atol=ATOL, equal_nan=True)
                else:
                    dif = ~(x.eq(y).fillna(False) | (x.isna() & y.isna())).to_numpy()
                for i in np.flatnonzero(dif):
                    row = {"ficheiro": nome, "linha": int(i), "coluna": col,
                           "anterior": valor(x.iat[i]), "novo": valor(y.iat[i]),
                           **{k: valor(a[k].iat[i]) for k in CHAVES if k in a.columns}}
                    if numerico and np.isfinite(xx[i]) and np.isfinite(yy[i]):
                        row["delta"] = float(yy[i] - xx[i])
                        row["igual_2_decimais"] = bool(round(float(xx[i]), 2) == round(float(yy[i]), 2))
                        row["igual_3_decimais"] = bool(round(float(xx[i]), 3) == round(float(yy[i]), 3))
                    detalhes.append(row)
    return ficheiros, estrutura, resumo, detalhes

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--referencia", type=Path, required=True)
    parser.add_argument("--novo", type=Path, required=True)
    parser.add_argument("--saida", type=Path, required=True)
    args = parser.parse_args()
    ficheiros, estrutura, resumo, detalhes = diagnostica(args.referencia, args.novo)
    args.saida.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(detalhes).to_csv(args.saida / "diferencas_por_celula.csv", index=False)
    (args.saida / "resumo.json").write_text(json.dumps({
        "comparados": len(ficheiros), "divergentes": len(resumo), "estrutura": estrutura,
        "ficheiros": resumo,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Comparados {len(ficheiros)} CSV; divergências: {len(resumo)}")
    if estrutura:
        print("Estrutura:", estrutura)
    for item in resumo:
        nome = item["ficheiro"]
        d = pd.DataFrame([x for x in detalhes if x["ficheiro"] == nome])
        print(f"\n{nome}: {len(d)} células divergentes; {item['erro']}")
        if d.empty:
            continue
        print("Por coluna:", d.groupby("coluna").size().to_dict())
        if "delta" in d:
            print("Diferença absoluta máxima por coluna:",
                  d.groupby("coluna").delta.apply(lambda x: x.abs().max()).dropna().to_dict())
        # Os CSV comparados são saídas agregadas, nunca boletins individuais.
        if "id_modelo" in d:
            print("Modelos:", d.groupby("id_modelo").size().to_dict())
            cols = [c for c in ("id_modelo", "termo", "coluna", "anterior", "novo",
                                "delta", "igual_2_decimais", "igual_3_decimais") if c in d]
            print(d.loc[d.coluna.isin(["coeficiente", "efeito_exp", "valor_p", "condicao_informacao",
                                       "max_score_absoluto", "convergiu", "avisos_ajuste"]), cols].to_string(index=False))
        elif "Modelo" in d and "curvas" not in nome:
            cols = [c for c in ("Ano", "Modelo", "Referência", "Métrica", "coluna", "anterior", "novo", "delta") if c in d]
            print(d[cols].head(60).to_string(index=False))
        else:
            print(d.head(12).to_string(index=False))
    if resumo or estrutura:
        raise SystemExit(1)

if __name__ == "__main__":
    main()
