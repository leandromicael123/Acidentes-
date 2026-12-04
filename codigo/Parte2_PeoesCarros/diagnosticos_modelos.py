"""Diagnósticos agregados do teste de 2024, sem registos individuais."""

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, precision_recall_curve


def importancia_por_permutacao(x, y, preve, modelo, semente, *, grupos=None):
    """Desce a associação com o desfecho por permutação de cada atributo."""
    grupos = grupos or {}
    agrupadas = {coluna for colunas in grupos.values() for coluna in colunas}
    atributos = {coluna: [coluna] for coluna in x if coluna not in agrupadas} | grupos
    rng = np.random.default_rng(semente)
    ordem = [rng.permutation(len(x)) for _ in range(5)]
    base = average_precision_score(y, preve(x))
    linhas = []
    for atributo, colunas in atributos.items():
        perturbado = x.copy()
        perdas = []
        for idx in ordem:
            for coluna in colunas:
                perturbado[coluna] = x[coluna].array.take(idx)
            perdas.append(base - average_precision_score(y, preve(perturbado)))
        linhas.append((modelo, atributo, np.mean(perdas), min(perdas), max(perdas)))
    return pd.DataFrame(
        linhas, columns=["Modelo", "Atributo", "Perda de AP", "Mínima", "Máxima"]
    )


def diagnosticos_agregados(dados, pesos_top):
    """Conserva contagens, curvas e importância; os vetores de entrada ficam em memória."""
    yt, graves, concelhos, locais = dados["locais"]
    y, idades, condutores = dados["condutores"]
    ganhos, erros_l, curvas, calibra, erros_c = [], [], [], [], []
    orcamentos = (1, 5, 10, 20, 30, 50, 75, 100)
    for nome, pred in locais.items():
        for k in orcamentos:
            pesos = pesos_top(pred, k)
            ganhos.append((nome, k, pesos @ yt, pesos @ graves))
        fora = graves * (1 - pesos_top(pred, 20))
        for concelho, total in pd.Series(fora).groupby(concelhos).sum().items():
            erros_l.append((nome, concelho, total))
    for nome, pred in condutores.items():
        precisao, sensibilidade, _ = precision_recall_curve(y, pred)
        pontos = np.unique(
            np.linspace(0, len(precisao) - 1, min(len(precisao), 401), dtype=int)
        )
        curvas.extend((nome, sensibilidade[i], precisao[i]) for i in pontos)
        base = pd.DataFrame({"Desfecho": y, "Probabilidade": pred})
        classes = pd.qcut(pred, 10, duplicates="drop")
        for _, bloco in base.groupby(classes, observed=True):
            calibra.append(
                (nome, len(bloco), bloco.Probabilidade.mean(), bloco.Desfecho.mean())
            )
        pesos = pesos_top(pred, int(np.ceil(0.05 * len(y))))
        faixa = np.select(
            [idades < 5, idades < 10, idades < 20],
            ["0–4", "5–9", "10–19"],
            default="20 ou mais",
        )
        for idade in ("0–4", "5–9", "10–19", "20 ou mais"):
            grupo = y & (faixa == idade)
            erros_c.append((nome, idade, int(grupo.sum()), pesos @ grupo))
    quadros = {
        "ganhos_locais": (ganhos, ["Modelo", "Visitas", "Acidentes", "Graves"]),
        "erros_locais": (erros_l, ["Modelo", "Concelho", "Graves fora do top 20"]),
        "curvas_condutores": (curvas, ["Modelo", "Sensibilidade", "Precisão"]),
        "calibracao_condutores": (
            calibra,
            ["Modelo", "Condutores", "Prevista", "Observada"],
        ),
        "erros_condutores": (
            erros_c,
            ["Modelo", "Idade do carro", "Graves", "Graves nos alertas"],
        ),
    }
    return {
        nome: pd.DataFrame(linhas, columns=colunas)
        for nome, (linhas, colunas) in quadros.items()
    } | {nome: dados[nome] for nome in ("importancia_locais", "importancia_condutores")}


def figura_ganhos(dados, cores):
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(5.8, 2.3), layout="constrained")
    curto = {"HGB Poisson sem histórico": "HGB sem histórico"}
    estilos = ("o-", "s--", "^:")
    for (nome, linha), cor, estilo in zip(
        dados.groupby("Modelo", sort=False), cores, estilos, strict=True
    ):
        ax.plot(
            linha.Visitas,
            linha.Acidentes,
            estilo,
            color=cor,
            ms=3,
            label=curto.get(nome, nome),
        )
    ax.axvline(20, color="0.7", ls=":", lw=0.8)
    ax.set(xlabel="Visitas", ylabel="Acidentes abrangidos")
    ax.legend(loc="upper left", fontsize=8)
    return fig


ROTULOS = {
    "Tipo": "Tipo de travessia",
    "Classe": "Classe da via",
    "Vias": "Número de vias",
    "n_com": "Número de estabelecimentos",
    "d_par": "Distância à paragem",
    "d_esc": "Distância à escola",
    "Comercio": "Escalão de comércio",
    "Passadeiras": "Travessias por grupo",
    "Concelho": "Concelho",
    "Idade_cond": "Idade do condutor",
    "Idade_carro": "Idade do carro",
    "Idade_outro": "Idade do outro carro",
    "Outro": "Tipo do outro veículo",
    "Cinto": "Uso de cinto",
    "Limite_exato": "Limite exato de velocidade",
    "Limite": "Escalão do limite de velocidade",
    "Natureza": "Natureza da colisão",
    "Fora": "Fora da localidade",
    "Mulher": "Sexo do condutor",
    "Passageiros": "Ligeiro de passageiros",
}


def figura_importancia(locais, condutores, cores):
    import matplotlib.pyplot as plt

    fig, eixos = plt.subplots(
        2, 1, figsize=(5.8, 3.35), sharex=True, layout="constrained"
    )
    for ax, dados, cor, titulo in zip(
        eixos,
        (locais, condutores),
        cores,
        ("HGB sem histórico", "CatBoost com contexto"),
    ):
        d = dados.nlargest(5, "Perda de AP").sort_values("Perda de AP")
        ax.barh(
            d.Atributo.map(lambda nome: ROTULOS.get(nome, nome)),
            d["Perda de AP"],
            color=cor,
        )
        ax.axvline(0, color="0.5", lw=0.6)
        ax.set_title(titulo, loc="left", fontsize=9)
        ax.tick_params(labelsize=8)
    eixos[-1].set_xlabel("Redução média na precisão média (AP)")
    return fig


def figura_classificacao(curvas, calibracao, prevalencia, cores):
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    fig, (pr, cal) = plt.subplots(1, 2, figsize=(5.8, 2.45), layout="constrained")
    curto = {
        "CatBoost + contexto": "CatBoost com contexto",
        "Logística regularizada": "Logística L2",
    }
    estilos = (("o", "-"), ("s", "--"))
    for nome, cor, (marcador, traco) in zip(curvas.Modelo.unique(), cores, estilos):
        d = curvas[curvas.Modelo.eq(nome)]
        p = calibracao[calibracao.Modelo.eq(nome)]
        pr.plot(
            d.Sensibilidade,
            d.Precisão,
            linestyle=traco,
            color=cor,
            label=curto.get(nome, nome),
            lw=1.3,
        )
        cal.plot(
            p.Prevista,
            p.Observada,
            marker=marcador,
            linestyle=traco,
            color=cor,
            lw=1.2,
            ms=3,
        )
    pr.axhline(prevalencia, color="0.5", ls=":", lw=0.8)
    limite = 1.12 * calibracao[["Prevista", "Observada"]].max().max()
    cal.plot([0, limite], [0, limite], color="0.5", ls=":", lw=0.8)
    pr.set(xlabel="Sensibilidade", ylabel="Precisão", xlim=(0, 1), ylim=(0, 1))
    cal.set(
        xlabel="Probabilidade prevista",
        ylabel="Frequência observada",
        xlim=(0, limite),
        ylim=(0, limite),
    )
    pr.set_title("Precisão–sensibilidade", loc="left", fontsize=10)
    cal.set_title("Calibração por decil", loc="left", fontsize=10)
    for ax in (pr, cal):
        for eixo in (ax.xaxis, ax.yaxis):
            eixo.set_major_formatter(PercentFormatter(1, decimals=0))
    pr.legend(loc="upper right", fontsize=7)
    return fig
