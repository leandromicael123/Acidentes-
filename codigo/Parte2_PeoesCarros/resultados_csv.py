"""Reúne a avaliação temporal e os testes de sensibilidade nos CSV de análise."""

import argparse
from pathlib import Path

import pandas as pd

from exportacao_analise import csv_tabela, sinaliza

FONTES_TESTES = {
    "omissos_testes": "Sinalização e valores cartográficos em falta",
    "tukey_testes": "Idade em pares, sensibilidade à regra de Tukey",
    "osm_2024_testes": "Estabilidade das listas à data da cartografia",
}
FONTES_METRICAS = {
    "locais_previsao.csv": ("Passadeiras e locais", "Principal"),
    "passadeiras.csv": ("Passadeiras", "Exercício anterior"),
    "condutores.csv": ("Condutores", "Exercício anterior"),
    "validacao/osm_2024_metricas.csv": (
        "Passadeiras e locais",
        "Sensibilidade cartográfica",
    ),
}


def testes_sensibilidade(origem):
    tabelas = []
    for nome, analise in FONTES_TESTES.items():
        caminho = f"validacao/{nome}.csv"
        t = pd.read_csv(origem / caminho)
        t.insert(0, "fonte", caminho)
        t.insert(1, "analise", analise)
        t["abaixo_0_05_sem_ajuste"] = sinaliza(t.valor_p)
        if "valor_p_holm" in t:
            t["abaixo_0_05_holm"] = sinaliza(t.valor_p_holm)
        tabelas.append(t)
    return pd.concat(tabelas, ignore_index=True)


def metricas_temporais(origem):
    metricas = []
    for caminho, (unidade, finalidade) in FONTES_METRICAS.items():
        dados = pd.read_csv(origem / caminho)
        dados.insert(0, "fonte", caminho)
        dados.insert(1, "unidade", unidade)
        dados.insert(2, "analise", finalidade)
        metricas.append(dados)
    return pd.concat(metricas, ignore_index=True)


def contrastes_temporais(origem):
    """Um IC bootstrap exclui zero quando ambos os extremos têm o mesmo sinal."""
    tabelas = []
    for nome in ("locais_diferencas", "condutores_diferencas"):
        caminho = f"{nome}.csv"
        t = pd.read_csv(origem / caminho)
        t.insert(0, "fonte", caminho)
        inferior, superior = t["IC 2,5%"], t["IC 97,5%"]
        t["ic95_exclui_zero"] = (
            (inferior.gt(0) | superior.lt(0))
            .astype("boolean")
            .where(inferior.notna() & superior.notna())
        )
        tabelas.append(t)
    return pd.concat(tabelas, ignore_index=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--resultados", type=Path, required=True)
    parser.add_argument("--saida", type=Path, required=True)
    args = parser.parse_args()
    for subpasta in ("modelos", "testes"):
        (args.saida / subpasta).mkdir(parents=True, exist_ok=True)
    for nome, tabela in (
        ("testes/testes_sensibilidade.csv", testes_sensibilidade(args.resultados)),
        ("modelos/metricas_validacao.csv", metricas_temporais(args.resultados)),
        ("modelos/contrastes_bootstrap.csv", contrastes_temporais(args.resultados)),
    ):
        csv_tabela(tabela, args.saida / nome)


if __name__ == "__main__":
    main()
