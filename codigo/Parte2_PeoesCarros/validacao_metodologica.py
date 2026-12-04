"""Reexecuta as análises de sensibilidade e grava os resultados agregados."""

import argparse
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from statsmodels.stats.multitest import multipletests
from threadpoolctl import threadpool_limits

from avaliacao_temporal import SEMENTE, avalia_passadeiras, pesos_top
from dados_modelos import (
    caracteristicas_passadeiras,
    mapa_passadeiras,
    nomes_municipios,
)
from estilo_graficos import AZUL_CLARO, AZUL_ISCTE, GRELHA, TEXTO, aplica_estilo
from preparacao import carrega
from sensibilidade import (
    ajuste_passadeiras,
    ajuste_tukey,
    amostra_passadeiras,
    ligeiros_com_idade,
    pares_elegiveis,
)

MODELOS = [
    "Contagem 2013–2019",
    "Bayes empírico",
    "HGB Poisson",
    "HGB Poisson sem histórico",
]
NO_IDADE = "Idade do veículo"
NO_SELECAO = "Acidente com vítima (S)"
NO_INTENSIDADE = "Intensidade do embate"
REPLICAS = 3000
DATA_OSM_2024 = "2024-01-01T21:21:15Z"


def dag_selecao():
    """Devolve as setas assumidas e a regra de inclusão do DAG."""
    return pd.DataFrame(
        [
            {
                "origem": origem,
                "destino": NO_SELECAO,
                "condicionado": True,
                "regra": "S = 1",
                "interpretacao": "Via não causal possível entre os pais de S",
            }
            for origem in (NO_IDADE, NO_INTENSIDADE)
        ]
    )


def figura_dag():
    """Desenha o colisor e destaca o critério usado para selecionar a amostra."""
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(5.8, 1.65), layout="constrained")
    ax.set_axis_off()
    pos = {NO_IDADE: 0.15, NO_SELECAO: 0.5, NO_INTENSIDADE: 0.83}
    rotulos = {
        NO_IDADE: "Idade do\nveículo",
        NO_SELECAO: "Acidente com\nvítima (S = 1)",
        NO_INTENSIDADE: "Intensidade\ndo embate",
    }
    for no, x in pos.items():
        ax.text(
            x,
            0.58,
            rotulos[no],
            ha="center",
            va="center",
            bbox={
                "boxstyle": "round,pad=0.45",
                "facecolor": AZUL_CLARO if no == NO_SELECAO else GRELHA,
                "edgecolor": AZUL_ISCTE if no == NO_SELECAO else TEXTO,
            },
        )
    for origem in (NO_IDADE, NO_INTENSIDADE):
        extremo = 0.39 if origem == NO_IDADE else 0.62
        arranque = 0.25 if origem == NO_IDADE else 0.72
        ax.annotate(
            "",
            (extremo, 0.58),
            (arranque, 0.58),
            arrowprops={"arrowstyle": "->", "color": TEXTO, "lw": 1.6},
        )
    ax.text(
        0.5,
        0.12,
        "O estudo inclui os acidentes com S = 1.",
        ha="center",
        va="center",
        fontsize=9,
    )
    return fig


def testa_listas(mapa, observado, graves, previsoes):
    """Compara listas fixas no mesmo mapa, por quadrículas de 1 km."""
    xy = mapa[["X", "Y"]].to_numpy()
    _, blocos = np.unique((xy // 1000).astype(int), axis=0, return_inverse=True)
    rng = np.random.default_rng(SEMENTE)
    linhas = []
    for nome in MODELOS:
        if nome == MODELOS[0]:
            continue
        for k in (20, 50, 100):
            diferenca = pesos_top(previsoes[nome], k) - pesos_top(
                previsoes[MODELOS[0]], k
            )
            for desfecho, valores in (("Todos", observado), ("Graves", graves)):
                totais = np.bincount(blocos, weights=diferenca * valores)
                obs = totais.sum()
                amostras = rng.choice(totais, size=(REPLICAS, len(totais))).sum(axis=1)
                inferior, superior = np.quantile(amostras, [0.025, 0.975])
                ativos = totais[totais != 0]
                sinais = 2 * rng.integers(0, 2, (REPLICAS, len(ativos))) - 1
                n_extremos = np.count_nonzero(
                    np.abs(sinais @ ativos) >= abs(obs) - 1e-12
                )
                linhas.append(
                    {
                        "modelo": nome,
                        "referencia": MODELOS[0],
                        "top_k": k,
                        "desfecho": desfecho,
                        "estatistica_diferenca": obs,
                        "ic95_inf_bootstrap": inferior,
                        "ic95_sup_bootstrap": superior,
                        "valor_p": (n_extremos + 1) / (REPLICAS + 1),
                        "teste": "Troca de sinais por bloco, bilateral",
                        "blocos": len(totais),
                        "blocos_ativos": len(ativos),
                        "replicas": REPLICAS,
                        "lado_bloco_m": 1000,
                        "semente": SEMENTE,
                    }
                )
    tabela = pd.DataFrame(linhas)
    # Os contrastes de cada desfecho formam uma família de testes.
    tabela["valor_p_holm"] = tabela.groupby("desfecho").valor_p.transform(
        lambda p: multipletests(p, method="holm")[1]
    )
    return tabela


def seleciona_periodo(dados):
    """Aplica o mesmo recorte temporal aos testes dos dois mapas."""
    acidentes, peoes = dados["acid"], dados["pe"]
    hora = pd.to_datetime(acidentes.Datahora.astype(str), format="%Y:%m:%d %H:%M:%S")
    # Em janeiro a hora legal no Continente coincide com UTC.
    anteriores = acidentes.Ano.eq(2024) & hora.lt(
        pd.Timestamp(DATA_OSM_2024).tz_localize(None)
    )
    ids = acidentes.loc[anteriores, "Id.Acidente"]
    peoes_antes = peoes["Id.Acidente"].isin(ids)
    teste = {"acid": acidentes.loc[~anteriores], "pe": peoes.loc[~peoes_antes]}
    amostra = pd.DataFrame(
        [
            {
                "data_extrato_utc": DATA_OSM_2024,
                "limites": "CAOP 2022",
                "acidentes_2024_anteriores_ao_extrato": len(ids),
                "acidentes_com_peao_anteriores_ao_extrato": peoes.loc[
                    peoes_antes, "Id.Acidente"
                ].nunique(),
                "peoes_anteriores_ao_extrato": int(peoes_antes.sum()),
                "anos_historico_fixo": "2013–2019",
                "anos_treino_hgb": "2016–2019 e 2023",
            }
        ]
    )
    return teste, amostra


class ValidacaoMetodologica:
    """Reúne os dados necessários aos testes e controla as suas saídas."""

    def __init__(self, dados_ansr, mapa_base, saida):
        self.dados = dados_ansr
        self.mapa_base = Path(mapa_base)
        self.saida = Path(saida)
        self.saida.mkdir(parents=True, exist_ok=True)

    def ajusta_passadeiras(self):
        acid, pe = self.dados["acid"], self.dados["pe"]
        limites = gpd.read_file(self.mapa_base / "caop2025_municipios.gpkg")
        nomes = nomes_municipios(limites, acid.Concelho.unique())
        _, _, passadeiras, _, _, _, xy_par, xy_esc, _ = mapa_passadeiras(
            self.mapa_base, limites
        )
        amostra = amostra_passadeiras(acid, pe, passadeiras, nomes)
        amostra = caracteristicas_passadeiras(amostra, xy_par, xy_esc)
        return ajuste_passadeiras(amostra)

    def ajusta_condutores(self):
        ligeiros, limite = ligeiros_com_idade(self.dados["cond"])
        return ajuste_tukey(pares_elegiveis(self.dados, ligeiros), limite)

    def avalia_cartografia(self, mapa_2024):
        pasta = Path(mapa_2024)
        campos = [
            "passadeiras.csv",
            "atividade.csv",
            "paragens.csv",
            "escolas.csv",
            "escolas_contorno.csv",
            "caop2022_municipios.gpkg",
        ]
        for nome in campos:
            if not (pasta / nome).is_file():
                raise FileNotFoundError(pasta / nome)
        limites = pasta / "caop2022_municipios.gpkg"
        dados_teste, amostra = seleciona_periodo(self.dados)
        metricas, testes = [], []
        for versao, pasta in [("2026", self.mapa_base), ("2024-01-01", pasta)]:
            met, mapa, y, graves, previsoes = avalia_passadeiras(
                dados_teste,
                pasta,
                por_local=True,
                apenas_sensibilidade=True,
                limites=limites,
            )
            met = met.loc[met.Modelo.isin(MODELOS)].copy()
            metricas.append(met.assign(cartografia=versao))
            testes.append(
                testa_listas(mapa, y, graves, previsoes).assign(cartografia=versao)
            )
        return (
            pd.concat(metricas, ignore_index=True),
            pd.concat(testes, ignore_index=True),
            amostra,
        )

    def grava(self, tabelas):
        for nome, tabela in tabelas.items():
            tabela.to_csv(self.saida / f"{nome}.csv", index=False, encoding="utf-8")

    def executa_ajustes(self):
        nomes = ("coeficientes", "ajustes", "testes")
        for tema, funcao in (
            ("omissos", self.ajusta_passadeiras),
            ("tukey", self.ajusta_condutores),
        ):
            print(f"A ajustar {tema}...", flush=True)
            self.grava(
                {f"{tema}_{nome}": tabela for nome, tabela in zip(nomes, funcao())}
            )
        self.grava({"dag_selecao": dag_selecao()})
        from matplotlib import pyplot as plt

        with plt.rc_context():
            aplica_estilo()
            fig = figura_dag()
            fig.savefig(self.saida / "dag_selecao.png", dpi=180)
            plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    codigo = Path(__file__).resolve().parent
    raiz = codigo.parents[1]
    parser.add_argument("--ansr", type=Path, default=codigo / "dados")
    parser.add_argument("--cache", type=Path)
    parser.add_argument(
        "--mapa-base", type=Path, default=raiz / "dados/cartografia_base"
    )
    parser.add_argument(
        "--mapa-2024", type=Path, default=raiz / "dados/osm_2024_atributos"
    )
    parser.add_argument(
        "--saida", type=Path, default=raiz / "resultados_temporais/validacao"
    )
    parser.add_argument(
        "--etapa", choices=("ajustes", "cartografia", "todas"), default="todas"
    )
    args = parser.parse_args()
    with threadpool_limits(limits=4):
        dados = carrega(args.ansr, args.cache)
        estudo = ValidacaoMetodologica(dados, args.mapa_base, args.saida)
        if args.etapa in ("ajustes", "todas"):
            estudo.executa_ajustes()
        if args.etapa in ("cartografia", "todas"):
            a, b, amostra = estudo.avalia_cartografia(args.mapa_2024)
            estudo.grava(
                {
                    "osm_2024_metricas": a,
                    "osm_2024_testes": b,
                    "osm_2024_amostra": amostra,
                }
            )


if __name__ == "__main__":
    main()
