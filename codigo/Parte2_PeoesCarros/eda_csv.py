"""Perfis exploratórios dos conjuntos de dados usados na análise."""

import argparse
from pathlib import Path

import geopandas as gpd
import pandas as pd
from PIL import Image

from exportacao_analise import csv_tabela
from preparacao import ANOS, carrega, ler

EXTENSOES = {".csv", ".parquet", ".gpkg", ".geojson", ".jpg"}
MAX_CATEGORIAS = 24


def perfil(nome, base, reservado):
    """Descreve colunas e distribuições de baixa cardinalidade."""
    linhas, frequencias = [], []
    for coluna in base.columns:
        dados = base[coluna]
        n = len(dados)
        validos = dados.dropna()
        chave = coluna.casefold()
        protegido = reservado and (
            chave.startswith(("id.", "latitude", "longitude"))
            or chave in {"lat", "lon", "datahora", "data", "ponto", "nome_arruamento"}
            or "coordenada" in chave
        )
        geometria = str(dados.dtype) == "geometry"
        linha = {
            "dataset": nome,
            "variavel": coluna,
            "tipo": str(dados.dtype),
            "registos": n,
            "validos": len(validos),
            "omissos": n - len(validos),
            "omissos_pct": 100 * (n - len(validos)) / n if n else None,
            "distintos": validos.nunique(),
            "media": None,
            "desvio_padrao": None,
            "minimo": None,
            "p25": None,
            "mediana": None,
            "p75": None,
            "maximo": None,
        }
        if (
            not protegido
            and not geometria
            and pd.api.types.is_numeric_dtype(dados)
            and len(validos)
        ):
            q = validos.astype(float).describe()
            linha.update(
                zip(
                    (
                        "media",
                        "desvio_padrao",
                        "minimo",
                        "p25",
                        "mediana",
                        "p75",
                        "maximo",
                    ),
                    q[["mean", "std", "min", "25%", "50%", "75%", "max"]],
                )
            )
        linhas.append(linha)
        if protegido or geometria or not 1 <= linha["distintos"] <= MAX_CATEGORIAS:
            continue
        contagem = validos.value_counts()
        if reservado:
            # Junta categorias raras para evitar publicar perfis com células reduzidas.
            pequenas = contagem.lt(5)
            if pequenas.any():
                n_pequenas = int(contagem.loc[pequenas].sum())
                contagem = contagem.loc[~pequenas].copy()
                if n_pequenas >= 5:
                    contagem.loc["Categorias agrupadas"] = n_pequenas
        frequencias.extend(
            {
                "dataset": nome,
                "variavel": coluna,
                "categoria": categoria,
                "contagem": int(conta),
                "pct_validos": 100 * conta / len(validos),
            }
            for categoria, conta in contagem.items()
        )
    return pd.DataFrame(linhas), pd.DataFrame(
        frequencias,
        columns=["dataset", "variavel", "categoria", "contagem", "pct_validos"],
    )


def datasets_publicos(raiz):
    """Identifica fontes de dados e mapas no repositório, com as subpastas."""
    caminhos = list((raiz / "dados").rglob("*"))
    codigo = raiz / "codigo/Parte2_PeoesCarros"
    caminhos.extend(p for p in codigo.iterdir() if p.suffix in {".csv", ".geojson"})
    return sorted(p for p in caminhos if p.is_file() and p.suffix.lower() in EXTENSOES)


def le_publico(ficheiro):
    ext = ficheiro.suffix
    if ext == ".csv":
        return pd.read_csv(ficheiro, low_memory=False)
    if ext == ".parquet":
        if ficheiro.name == "bgri2021_sintra.parquet":
            return gpd.read_parquet(ficheiro)
        return pd.read_parquet(ficheiro)
    if ext == ".jpg":
        with Image.open(ficheiro) as imagem:
            return pd.DataFrame(
                [
                    {
                        "largura_px": imagem.width,
                        "altura_px": imagem.height,
                        "modo": imagem.mode,
                    }
                ]
            )
    return gpd.read_file(ficheiro)


def passageiros(pasta):
    # A análise usa passageiros na cobertura por ano. O perfil complementa-a.
    campos = ("Sexo", "Lesões_a_30_dias", "Acessórios_de_Segurança", "Tipo_Passageiro")
    bases = []
    for ano in ANOS:
        dados = ler(ano, "passageiros", pasta)
        colunas = [c for c in dados if c in campos or c.startswith("Passag_Gr")]
        bases.append(dados[colunas].assign(Ano=ano))
    return pd.concat(bases, ignore_index=True)


def exporta(pasta, raiz, ansr, cache):
    pasta.mkdir(parents=True, exist_ok=True)
    inventario = []

    def escreve(nome, fonte, dados, reservado=False):
        a, b = perfil(nome, dados, reservado)
        dest = pasta / nome
        dest.mkdir(exist_ok=True)
        csv_tabela(a, dest / "perfil.csv")
        csv_tabela(b, dest / "frequencias.csv")
        inventario.append(
            {
                "dataset": nome,
                "fonte": fonte,
                "registos": len(dados),
                "variaveis": len(dados.columns),
                "perfil": f"{nome}/perfil.csv",
                "frequencias": f"{nome}/frequencias.csv",
            }
        )

    for ficheiro in datasets_publicos(raiz):
        relativo = ficheiro.relative_to(raiz)
        nome = "__".join((*relativo.parts[-2:-1], ficheiro.stem))
        print(nome, flush=True)
        escreve(nome, relativo.as_posix(), le_publico(ficheiro))
    dados = carrega(ansr, cache)
    for chave, nome in (("acid", "acidentes"), ("cond", "condutores"), ("pe", "peoes")):
        print(f"ANSR {nome}", flush=True)
        escreve(
            f"ansr_{nome}", "ANSR, dados preparados do Continente", dados[chave], True
        )
    print("ANSR passageiros", flush=True)
    escreve(
        "ansr_passageiros",
        "ANSR, folhas de passageiros dos 12 anos",
        passageiros(ansr),
        True,
    )
    csv_tabela(dados["dimensoes"], pasta / "cobertura_ansr_por_ano.csv")
    csv_tabela(pd.DataFrame(inventario), pasta / "indice.csv")


def main():
    raiz = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ansr", type=Path, required=True)
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--saida", type=Path, default=raiz / "resultados_temporais/eda")
    args = parser.parse_args()
    exporta(args.saida, raiz, args.ansr, args.cache)


if __name__ == "__main__":
    main()
