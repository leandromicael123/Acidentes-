"""preparacao.py: leitura dos 12 ficheiros da ANSR, validação, limpeza e integração das tabelas usadas nas duas perguntas.

O relatorio.py chama a função prepara() e guarda o resultado em dados_preparados.pkl, para não repetir a leitura. O
ficheiro volta a ser feito sempre que algum dos Excel ou este programa forem mais recentes do que ele. Os dados da ANSR
(pasta dados/) e o dados_preparados.pkl não vão no ZIP da entrega e apagam-se no fim do semestre.
"""

import os
import pickle
import re
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np
import pandas as pd

import qualidade_condutores

ANOS = list(range(2010, 2020)) + [2023, 2024]  # não há ficheiros de 2020 a 2022
FOLHAS_2010 = {
    "acidentes": "30 Dias _ Acidentes",
    "condutores": "30 Dias_Cond_Veic",
    "passageiros": "30 Dias_Passag",
    "peoes": "30 Dias_Peões",
}
FOLHAS_2023 = {
    "acidentes": "30dias_acV",
    "condutores": "30dias_cond",
    "passageiros": "30dias_psg",
    "peoes": "30dias_peao",
}
FICHEIRO = Path(__file__).resolve().parents[2] / "outputs/cache/dados_preparados.pkl"

# 2010-2014: Relatório anual 2018, quadro «1. Acidentes e vítimas: 2010-2018», p. 5; 2015-2024: Relatório anual 2024,
# Quadro III.2, p. 64. Acid_graves = acidentes com mortos + acidentes com feridos graves.
OFICIAL = pd.DataFrame(
    {
        "Ano": list(range(2010, 2025)),
        "AcV": [
            35426,
            32541,
            29867,
            30339,
            30604,
            31953,
            32299,
            34416,
            34235,
            35704,
            26501,
            29217,
            32788,
            34974,
            36338,
        ],
        "Acid_graves": [
            2832,
            2670,
            2289,
            2202,
            2331,
            2374,
            2215,
            2408,
            2355,
            2421,
            1988,
            2242,
            2362,
            2586,
            2684,
        ],
        "Mortos": [
            937,
            891,
            718,
            637,
            638,
            593,
            563,
            602,
            675,
            626,
            509,
            532,
            591,
            613,
            595,
        ],
        "Feridos_graves": [
            2475,
            2265,
            1941,
            1946,
            2010,
            2148,
            1999,
            2117,
            1995,
            2168,
            1723,
            1987,
            2124,
            2308,
            2455,
        ],
        "Feridos_leves": [
            43890,
            39695,
            36164,
            36807,
            37005,
            38808,
            39106,
            41776,
            41335,
            43183,
            30693,
            34194,
            38446,
            41041,
            42672,
        ],
    }
)
MEDIDAS = ["AcV", "Acid_graves", "Mortos", "Feridos_graves", "Feridos_leves"]


# ------------------------------------------------------------------------------------------------------------------
# funções gerais
# ------------------------------------------------------------------------------------------------------------------
def ler(ano, tabela, pasta_dados="dados"):
    """Uma folha de um ficheiro, com os nomes das colunas como nos CSV das aulas (sem « SUM», «. » → «.», espaço → «_»)."""
    folha = (FOLHAS_2010 if ano <= 2019 else FOLHAS_2023)[tabela]
    x = pd.read_excel(
        Path(pasta_dados) / f"acidentes-{ano}.xlsx",
        sheet_name=folha,
        skiprows=1 if ano == 2023 else 0,
        engine="calamine",
    )
    x = x.loc[
        :, [not str(c).startswith("Unnamed") for c in x.columns]
    ]  # coluna A vazia em 2023
    x.columns = [
        re.sub(" ", "_", re.sub(r"\. ", ".", re.sub(" SUM$", "", str(c))))
        for c in x.columns
    ]
    # como o read_excel do R: espaços no início e no fim do texto cortados, e texto vazio como omisso
    for c in x.columns:
        if x[c].dtype == object or pd.api.types.is_string_dtype(x[c]):
            x[c] = (
                x[c]
                .map(lambda v: (v.strip() or None) if isinstance(v, str) else v)
                .astype(object)
            )
    return x


def texto(v):
    """Identificadores como texto: os números sem casas decimais (como o as.character do R), o resto tal como está."""
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return None
    if isinstance(v, (int, np.integer)) or (
        isinstance(v, float) and float(v).is_integer()
    ):
        return str(int(v))
    return str(v)


def numero(s):
    """Converte para número; texto que não seja número passa a NaN (vírgula decimal aceite)."""
    return pd.to_numeric(
        s.map(lambda v: v.replace(",", ".") if isinstance(v, str) else v),
        errors="coerce",
    )


ACENTOS = str.maketrans("áàâãéêíóôõúçÁÀÂÃÉÊÍÓÔÕÚÇ", "aaaaeeioooucAAAAEEIOOOUC")


def sem_acentos(s):
    """Concelhos e freguesias sem acentos nem maiúsculas, para comparar nomes (D4)."""
    return s.map(
        lambda v: (
            re.sub(r"\s+", " ", v.translate(ACENTOS).lower().strip())
            if isinstance(v, str)
            else None
        )
    )


def dist_km(la1, lo1, la2, lo2):
    return np.sqrt(
        ((la1 - la2) * 111.0) ** 2
        + ((lo1 - lo2) * 111.3 * np.cos((la1 + la2) / 2 * np.pi / 180)) ** 2
    )


def no_retangulo(la, lo):
    with np.errstate(invalid="ignore"):
        return (
            ~np.isnan(la)
            & ~np.isnan(lo)
            & (la >= 36.9)
            & (la <= 42.2)
            & (lo >= -9.6)
            & (lo <= -6.1)
        )


def graus_minutos(v):
    """Lê o valor como graus e minutos (38,4512 = 38° 45,12'); NaN se os minutos passarem de 60."""
    a = np.abs(v)
    g = np.floor(a)
    m = (a - g) * 100
    with np.errstate(invalid="ignore"):
        return np.sign(v) * np.where(m < 60, g + m / 60, np.nan)


def grupo_etario(x, prefixo):
    """Escalão a partir das colunas 0/1: «sem grupo» se todas forem 0; «vários» se a soma passar de 1."""
    g = [c for c in x.columns if re.search(prefixo, c) and "Não_Def" not in c]
    m = x[g].to_numpy(dtype=float)
    s = m.sum(axis=1)
    nomes = np.array([re.sub(r".*\((.*)\).*", r"\1", c) for c in g])
    grupo = nomes[np.argmax(m, axis=1)]
    return np.where(s == 1, grupo, np.where(s == 0, "sem grupo", "vários"))


def uniformizar_lesoes(s):
    """A mesma grafia em todos os anos («Ferido Leve» e «Ferido Grave» de 2024); «NÃO DEFINIDO» passa a omisso."""
    s = s.map(
        lambda v: (
            v.replace("Ferido Grave", "Ferido grave").replace(
                "Ferido Leve", "Ferido leve"
            )
            if isinstance(v, str)
            else v
        )
    )
    return s.where(~s.isin(["NÃO DEFINIDO"]), None)


def coluna(x, nome):
    return x[nome] if nome in x.columns else pd.Series([None] * len(x), index=x.index)


def omisso(df, colunas):
    for v in colunas:
        df[v] = df[v].where(~df[v].isin(["NÃO DEFINIDO"]), None)


# ------------------------------------------------------------------------------------------------------------------
# preparação
# ------------------------------------------------------------------------------------------------------------------
def atropelamentos_por_concelho(tabelas):
    """Agrega acidentes com peões, sem exigir coordenadas, para os dois anos nacionais."""
    contagens = []
    for ano in (2023, 2024):
        chave = "Id.Acidente"
        a = tabelas["acidentes"][ano][[chave, "Distrito", "Concelho"]].copy()
        pe = tabelas["peoes"][ano][[chave, "Lesões_a_30_dias"]].copy()
        a[chave], pe[chave] = a[chave].map(texto), pe[chave].map(texto)
        pe["Grave"] = uniformizar_lesoes(pe["Lesões_a_30_dias"]).isin(
            ["Morto", "Ferido grave"]
        )
        casos = pe.groupby(chave, dropna=False).Grave.any().reset_index()
        juntos = casos.merge(a, on=chave, how="left", validate="1:1", indicator=True)
        if juntos[chave].isna().any() or not juntos._merge.eq("both").all():
            raise ValueError(
                f"Há registos de peões sem acidente correspondente em {ano}."
            )
        tabela = (
            juntos.groupby(["Distrito", "Concelho"], dropna=False)
            .agg(Atropelamentos=(chave, "size"), Graves=("Grave", "sum"))
            .reset_index()
        )
        contagens.append(tabela.assign(Ano=ano))
    return pd.concat(contagens, ignore_index=True)


def carregar_tabelas(pasta_dados):
    """Lê as fontes ANSR e consolida os registos dos condutores."""
    # 1. Leitura dos 12 ficheiros (D1)
    tabelas = {
        t: {a: ler(a, t, pasta_dados) for a in ANOS}
        for t in ("acidentes", "condutores", "passageiros", "peoes")
    }
    dimensoes = pd.DataFrame(
        {"Ano": ANOS, **{t: [len(tabelas[t][a]) for a in ANOS] for t in tabelas}}
    )
    auditorias = {
        ano: qualidade_condutores.reconcilia_condutores(x, ano)
        for ano, x in tabelas["condutores"].items()
    }
    tabelas["condutores"] = {
        ano: auditoria.tabela for ano, auditoria in auditorias.items()
    }
    dimensoes["condutores_reconciliados"] = [
        len(tabelas["condutores"][ano]) for ano in ANOS
    ]
    atropelamentos_nacionais = atropelamentos_por_concelho(tabelas)
    return tabelas, dimensoes, auditorias, atropelamentos_nacionais


def comparar_totais_oficiais(tabelas):
    """Compara as contagens anuais com as séries oficiais a 30 dias."""
    # 2. Totais dos ficheiros e totais oficiais da ANSR (Continente, vítimas a 30 dias)
    def continente(x):
        return x[~x["Distrito"].astype(str).str.match("^Ilha")]

    tot = []
    for a in ANOS:
        x = continente(tabelas["acidentes"][a])
        m, fg, fl = (
            x["Num.Mortos_a_30_dias"].astype(float),
            x["Num.Feridos_graves_a_30_dias"].astype(float),
            x["Num.Feridos_ligeiros_a_30_dias"].astype(float),
        )
        tot.append(
            {
                "Ano": a,
                "AcV": len(x),
                "Acid_graves": int(((m + fg) > 0).sum()),
                "Mortos": int(m.sum()),
                "Feridos_graves": int(fg.sum()),
                "Feridos_leves": int(fl.sum()),
            }
        )
    totais_ficheiros = pd.DataFrame(tot)
    of = OFICIAL.set_index("Ano").loc[ANOS, MEDIDAS].reset_index(drop=True)
    dif_oficial = pd.concat(
        [totais_ficheiros[["Ano"]], totais_ficheiros[MEDIDAS] - of], axis=1
    )
    anos_iguais = [
        a for a, z in zip(ANOS, (dif_oficial[MEDIDAS] != 0).sum(axis=1)) if z == 0
    ]
    return totais_ficheiros, dif_oficial, anos_iguais


def preparar_acidentes(tabelas):
    """Normaliza atributos e restringe a amostra longitudinal ao Continente."""
    # 3. Tabela de acidentes (Continente): atributos usados, datas e grafias uniformes (D2, D3)
    vars_ = [
        "Id.Acidente",
        "Datahora",
        "Entidades_Fiscalizadoras",
        "Velocidade_geral",
        "Velocidade_local",
        "Dia_da_Semana",
        "Latitude_GPS",
        "Longitude_GPS",
        "Num.Mortos_a_30_dias",
        "Num.Feridos_graves_a_30_dias",
        "Num.Feridos_ligeiros_a_30_dias",
        "Distrito",
        "Concelho",
        "Freguesia",
        "Nome_arruamento",
        "Tipos_Vias",
        "Localizações",
        "Luminosidade",
        "Natureza",
        "Factores_Atmosféricos",
        "Intersecção_Vias",
        "Sinais_Luminosos",
        "Marca_Via",
        "Traçado_1",
    ]
    partes = []
    for a in ANOS:
        x = tabelas["acidentes"][a][vars_].copy()
        x["Id.Acidente"] = x["Id.Acidente"].map(texto)
        for v in (
            "Velocidade_geral",
            "Velocidade_local",
            "Latitude_GPS",
            "Longitude_GPS",
        ):  # 2013: uma longitude «-»
            x[v] = numero(x[v])
        partes.append(x)
    acidentes = pd.concat(partes, ignore_index=True)
    n_total = len(acidentes)
    acidentes = acidentes[~acidentes["Distrito"].astype(str).str.match("^Ilha")].reset_index(drop=True)
    n_ilhas = n_total - len(acidentes)
    # chaves: cada acidente aparece uma só vez
    assert (
        not acidentes["Id.Acidente"].duplicated().any()
    ), "Id.Acidente repetido na tabela de acidentes"
    dh = pd.to_datetime(acidentes["Datahora"].astype(str), format="%Y:%m:%d %H:%M:%S")
    assert not dh.isna().any()
    acidentes["Ano"] = dh.dt.year
    acidentes["Mes"] = dh.dt.month
    acidentes["Hora"] = dh.dt.hour
    acidentes["Data"] = dh.dt.normalize()
    assert acidentes["Ano"].isin(ANOS).all()
    acidentes["Dia_da_Semana"] = acidentes["Dia_da_Semana"].map(
        lambda v: v.replace("-feira", "-Feira", 1).strip() if isinstance(v, str) else v
    )
    ent = acidentes["Entidades_Fiscalizadoras"]
    acidentes["Entidade"] = np.where(
        ent.isin(["GNR", "Guarda Nacional Republicana"]),
        "GNR",
        np.where(ent.isin(["PSP", "Polícia de Segurança Pública"]), "PSP", None),
    )
    acidentes.loc[acidentes["Luminosidade"].isin(["Pleno dia"]), "Luminosidade"] = "Em pleno dia"
    acidentes.loc[acidentes["Luminosidade"].isin(["Sol escandeante"]), "Luminosidade"] = (
        "Sol encandeante"
    )
    acidentes.loc[acidentes["Tipos_Vias"].isin(["Outra via"]), "Tipos_Vias"] = "Outra Via"
    acidentes.loc[acidentes["Distrito"].isin(["Viana Do Castelo"]), "Distrito"] = (
        "Viana do Castelo"
    )
    omisso(
        acidentes,
        [
            "Tipos_Vias",
            "Localizações",
            "Luminosidade",
            "Natureza",
            "Factores_Atmosféricos",
            "Intersecção_Vias",
            "Sinais_Luminosos",
            "Marca_Via",
            "Traçado_1",
        ],
    )
    for v in ("Velocidade_geral", "Velocidade_local"):
        acidentes.loc[acidentes[v] == 0, v] = np.nan
    acidentes["Mortos"] = acidentes["Num.Mortos_a_30_dias"].astype(int)
    acidentes["FG"] = acidentes["Num.Feridos_graves_a_30_dias"].astype(int)
    acidentes["FL"] = acidentes["Num.Feridos_ligeiros_a_30_dias"].astype(int)
    acidentes["Grave"] = (acidentes["Mortos"] + acidentes["FG"]) > 0
    # concelho e freguesia sem acentos nem maiúsculas (D4)
    acidentes["conc"] = sem_acentos(acidentes["Concelho"])
    acidentes.loc[
        (acidentes["conc"] == "lagoa") & (sem_acentos(acidentes["Distrito"]) == "faro"), "conc"
    ] = "lagoa (algarve)"  # 2024: «Lagoa», no Algarve
    acidentes.loc[acidentes["conc"] == "sobral de monte agraco", "conc"] = (
        "sobral monte agraco"  # 2024: «Sobral de Monte Agraço»
    )
    acidentes["freg"] = sem_acentos(acidentes["Freguesia"])
    n_conc = acidentes["conc"].nunique()
    # nome do concelho para os quadros: o mais frequente em 2024 (o único ano com acentos); empates por ordem alfabética
    c24 = (
        acidentes[acidentes["Ano"] == 2024]
        .groupby(["conc", "Concelho"])
        .size()
        .reset_index(name="n")
    )
    c24 = c24.sort_values(
        ["conc", "n", "Concelho"], ascending=[True, False, True]
    ).drop_duplicates("conc")
    nome24 = dict(zip(c24["conc"], c24["Concelho"]))
    acidentes["Concelho"] = [
        nome24.get(c, o) for c, o in zip(acidentes["conc"], acidentes["Concelho"])
    ]
    return acidentes, n_total, n_ilhas, n_conc


def corrigir_coordenadas(acidentes):
    """Valida e corrige coordenadas, alterando a tabela de acidentes no local."""
    # 4. Coordenadas: correção dos registos em graus e minutos e do sinal da longitude (D5)
    # De cada registo testam-se duas leituras (graus decimais e graus e minutos), com o sinal da longitude reposto, e fica a
    # que fica perto do concelho registado; se ficarem as duas, a mais próxima da mediana da freguesia. «Perto do concelho»:
    # dentro do retângulo do Continente e a não mais do que o raio do concelho em 2023-2024 (percentil 95 da distância à
    # mediana das coordenadas do concelho, mais 5 km). O relatório confirma depois os pontos com os polígonos da CAOP2025.
    lat = acidentes["Latitude_GPS"].to_numpy(float)
    lon = acidentes["Longitude_GPS"].to_numpy(float)
    with np.errstate(invalid="ignore"):
        tem = ~np.isnan(lat) & ~np.isnan(lon) & (lat != 0) & (lon != 0)
    ref = (acidentes["Ano"].to_numpy() >= 2023) & tem & no_retangulo(lat, lon)
    conc = acidentes["conc"].to_numpy(object)
    r = pd.DataFrame({"conc": conc[ref], "lat": lat[ref], "lon": lon[ref]})
    clat = r.groupby("conc")["lat"].median()
    clon = r.groupby("conc")["lon"].median()
    chave_f = np.array(
        [
            f"{c}|{f if isinstance(f, str) else 'NA'}"
            for c, f in zip(conc, acidentes["freg"])
        ],
        dtype=object,
    )
    rf = pd.DataFrame({"k": chave_f[ref], "lat": lat[ref], "lon": lon[ref]})
    nf = rf.groupby("k").size()
    fl_ = rf.groupby("k")[["lat", "lon"]].median()
    fl_ = fl_[
        nf.reindex(fl_.index) >= 5
    ]  # freguesias com 5 ou mais acidentes em 2023-2024
    c_la = pd.Series(conc).map(clat).to_numpy(float)
    c_lo = pd.Series(conc).map(clon).to_numpy(float)
    r["d"] = dist_km(lat[ref], lon[ref], c_la[ref], c_lo[ref])
    raio = r.groupby("conc")["d"].quantile(0.95) + 5
    r_c = pd.Series(conc).map(raio).to_numpy(float)

    def perto(la, lo):
        d = dist_km(la, lo, c_la, c_lo)
        with np.errstate(invalid="ignore"):
            return tem & no_retangulo(la, lo) & ~np.isnan(d) & (d <= r_c)

    lon_s = -np.abs(lon)
    A = perto(lat, lon_s)
    lat_m = graus_minutos(lat)
    lon_m = graus_minutos(lon_s)
    B = perto(lat_m, lon_m)
    f_la = pd.Series(chave_f).map(fl_["lat"]).to_numpy(float)
    f_lo = pd.Series(chave_f).map(fl_["lon"]).to_numpy(float)
    r_la = np.where(np.isnan(f_la), c_la, f_la)
    r_lo = np.where(np.isnan(f_lo), c_lo, f_lo)
    dA = dist_km(lat, lon_s, r_la, r_lo)
    dB = dist_km(lat_m, lon_m, r_la, r_lo)
    with np.errstate(invalid="ignore"):
        usa_b = B & (~A | (~np.isnan(dB) & ~np.isnan(dA) & (dB < dA)))
    usa_a = A & ~usa_b
    acidentes["lat"] = np.where(usa_b, lat_m, np.where(usa_a, lat, np.nan))
    acidentes["lon"] = np.where(usa_b, lon_m, np.where(usa_a, lon_s, np.nan))
    acidentes["Ponto"] = usa_a | usa_b
    como_esta = perto(lat, lon)  # o valor do ficheiro, tal como está
    acidentes["Perto_original"] = como_esta
    acidentes["Origem_ponto"] = np.where(
        ~acidentes["Ponto"],
        "sem ponto",
        np.where(
            usa_b,
            "graus e minutos",
            np.where(
                como_esta,
                "graus decimais",
                "graus decimais, com o sinal da longitude corrigido",
            ),
        ),
    )
    anos_a = acidentes["Ano"].to_numpy()
    coord = pd.DataFrame(
        {
            str(a): {
                "como_esta": int(como_esta[anos_a == a].sum()),
                "corrigidas": int(acidentes["Ponto"].to_numpy()[anos_a == a].sum()),
                "acidentes": int((anos_a == a).sum()),
            }
            for a in ANOS
        }
    )
    leituras = {
        "as duas": int((A & B).sum()),
        "só uma": int((A ^ B).sum()),
        "nenhuma": int((tem & ~A & ~B).sum()),
        "sem coordenadas": int((~tem).sum()),
    }
    return coord, leituras


def preparar_intervenientes(tabelas, acidentes):
    """Harmoniza condutores e peões e valida a ligação ao acidente."""
    # 5. Tabelas de condutores e de peões (atributos usados; D6)
    condutores = pd.concat(
        [
            pd.DataFrame(
                {
                    "Id.Acidente": x["Id.Acidente"].map(texto),
                    "Ano": a,
                    "Sexo": x["Sexo"],
                    "Lesao": uniformizar_lesoes(x["Lesões_a_30_dias"]),
                    "Categoria": x["Categoria_Veículos"],
                    "Tipo_veiculo": x["Tipo_Veiculo"],
                    "Servico": x["Tipo_Serviço"],
                    "Ano_matricula": numero(x["Ano_matricula"]),
                    "Acessorios": x["Acessórios_Condutores"],
                    "Accoes": x["Acções_Condutores"],
                    "Inf_comp": x["Inf.Comp.a_Acções_e_Manobras"],
                    "Id.Veiculo": coluna(x, "Id.Veículo").map(texto),
                    "Grupo_etario": grupo_etario(x, "Condutor_Gr"),
                    "Idade_60_64_inferida": x["Idade_60_64_inferida"],
                    "Origem_idade": x["Origem_idade"],
                    "Linha_fonte": x["Linha_fonte"],
                    "Outros_factores": coluna(x, "Nomeoutrosfactores"),
                    "Grupo_etario_original": x["Grupo_etario_original"],
                    "Pessoas_na_linha_fonte": x["Pessoas_na_linha_fonte"],
                    "Pessoa_na_linha": x["Pessoa_na_linha"],
                }
            )
            for a, x in tabelas["condutores"].items()
        ],
        ignore_index=True,
    )
    peoes = pd.concat(
        [
            pd.DataFrame(
                {
                    "Id.Acidente": x["Id.Acidente"].map(texto),
                    "Id.Peao": x["Id.Peao"].map(texto),
                    "Ano": a,
                    "Sexo": x["Sexo"],
                    "Lesao": uniformizar_lesoes(x["Lesões_a_30_dias"]),
                    "Accao": x["Acções_Peão"],
                    "Tipo_peao": coluna(x, "Tipo_Peão"),
                    "Grupo_etario": grupo_etario(x, "Peao_Gr"),
                }
            )
            for a, x in tabelas["peoes"].items()
        ],
        ignore_index=True,
    )
    ids_todos = set(
        pd.concat([tabelas["acidentes"][a]["Id.Acidente"].map(texto) for a in ANOS])
    )
    exclusoes = {
        "condutores sem acidente": int((~condutores["Id.Acidente"].isin(ids_todos)).sum()),
        "peões sem acidente": int((~peoes["Id.Acidente"].isin(ids_todos)).sum()),
    }
    assert (
        exclusoes["condutores sem acidente"] == 0
        and exclusoes["peões sem acidente"] == 0
    )
    ids = set(acidentes["Id.Acidente"])
    exclusoes["condutores das ilhas"] = int((~condutores["Id.Acidente"].isin(ids)).sum())
    exclusoes["peões das ilhas"] = int((~peoes["Id.Acidente"].isin(ids)).sum())
    condutores = condutores[condutores["Id.Acidente"].isin(ids)].reset_index(drop=True)
    peoes = peoes[peoes["Id.Acidente"].isin(ids)].reset_index(drop=True)
    omisso(
        condutores,
        [
            "Sexo",
            "Categoria",
            "Tipo_veiculo",
            "Servico",
            "Acessorios",
            "Accoes",
            "Inf_comp",
        ],
    )
    omisso(peoes, ["Sexo", "Accao", "Tipo_peao"])
    n_pass = sum(
        len(x) for x in tabelas["passageiros"].values()
    )  # os passageiros só entram nas contagens da secção 2
    return condutores, peoes, exclusoes, n_pass


def prepara(pasta_dados="dados"):
    """Prepara as tabelas e conserva os indicadores usados no relatório."""
    (
        tabelas,
        dimensoes,
        auditorias,
        atropelamentos_nacionais,
    ) = carregar_tabelas(pasta_dados)
    totais_ficheiros, dif_oficial, anos_iguais = comparar_totais_oficiais(
        tabelas
    )
    acidentes, n_total, n_ilhas, n_conc = preparar_acidentes(tabelas)
    coord, leituras = corrigir_coordenadas(acidentes)
    condutores, peoes, exclusoes, n_pass = preparar_intervenientes(
        tabelas, acidentes
    )

    return {
        "acid": acidentes,
        "cond": condutores,
        "pe": peoes,
        "dimensoes": dimensoes,
        "auditoria_condutores": pd.DataFrame(
            [a.resumo for a in auditorias.values()]
        ),
        "auditoria_lesoes_condutores": pd.concat(
            [a.lesoes for a in auditorias.values()], ignore_index=True
        ),
        "linhas_condutores_consolidadas": pd.concat(
            [a.correspondencias for a in auditorias.values()], ignore_index=True
        ),
        "totais_ficheiros": totais_ficheiros,
        "atropelamentos_nacionais": atropelamentos_nacionais,
        "dif_oficial": dif_oficial,
        "anos_iguais": anos_iguais,
        "oficial": OFICIAL,
        "coord": coord,
        "leituras": leituras,
        "n_total": n_total,
        "n_ilhas": n_ilhas,
        "n_conc": n_conc,
        "n_pass": n_pass,
        "exclusoes": exclusoes,
        "anos": ANOS,
    }

def carrega(pasta_dados="dados", ficheiro=FICHEIRO):
    """Lê o dados_preparados.pkl; volta a fazê-lo se os Excel ou este programa forem mais recentes."""
    if ficheiro is None:
        return prepara(pasta_dados)
    pasta_dados = Path(pasta_dados).resolve()
    ficheiro = Path(ficheiro)
    fontes = [pasta_dados / f"acidentes-{a}.xlsx" for a in ANOS] + [
        Path(__file__), Path(qualidade_condutores.__file__)
    ]
    chave = tuple((str(f), f.stat().st_size, f.stat().st_mtime_ns) for f in fontes)
    if ficheiro.exists():
        with ficheiro.open("rb") as f:
            cache = pickle.load(f)
        if cache.get("fontes") == chave:
            return cache["dados"]
    dados = prepara(pasta_dados)
    ficheiro.parent.mkdir(parents=True, exist_ok=True)
    temporario = NamedTemporaryFile(dir=ficheiro.parent, delete=False)
    try:
        with temporario:
            pickle.dump({"fontes": chave, "dados": dados}, temporario)
        os.replace(temporario.name, ficheiro)
    finally:
        Path(temporario.name).unlink(missing_ok=True)
    return dados


if __name__ == "__main__":
    d = carrega()
    print(
        "preparação concluída:",
        len(d["acid"]),
        "acidentes do Continente,",
        len(d["cond"]),
        "condutores e",
        len(d["pe"]),
        "peões",
    )
