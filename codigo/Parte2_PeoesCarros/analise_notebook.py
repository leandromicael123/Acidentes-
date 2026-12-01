"""Entrada legível para explorar os resultados e repetir a análise de peões."""

from pathlib import Path

import pandas as pd

import atropelante
import preparacao


class AnaliseSinistralidade:
    """Reúne caminhos e operações disponíveis para o notebook."""

    def __init__(self, pasta_projeto):
        self.pasta = Path(pasta_projeto).resolve()
        self.revisao = self.pasta.parents[1]

    def resultados_temporais(self, nome):
        """Devolve os resultados agregados guardados na revisão."""
        return pd.read_csv(self.revisao / "resultados_temporais" / nome)

    def fonte_publica(self, nome):
        """Lê um dos cruzamentos públicos preparados para o relatório."""
        return pd.read_csv(
            self.revisao
            / "dados"
            / {
                "servico_gtfs.csv": "transportes",
                "contadores_lisboa.csv": "trafego",
                "massa_novos_eea.csv": "veiculos",
            }[nome]
            / nome
        )

    def preparar_ansr(self, pasta_dados):
        """Prepara os boletins sem gravar uma cópia em cache."""
        return preparacao.carrega(Path(pasta_dados), ficheiro=None)

    def lesao_peao(self, dados, pasta_dados):
        """Liga os peões ao único veículo e estima os modelos do relatório."""
        contagem = pd.read_excel(
            Path(pasta_dados) / "acidentes-2024.xlsx",
            sheet_name="30dias_acV",
            usecols=["Id. Acidente", "Num veículos envolvidos"],
        )
        contagem.columns = ["Id.Acidente", "Veículos"]
        contagem["Id.Acidente"] = contagem["Id.Acidente"].map(preparacao.texto)
        contagem["Veículos"] = pd.to_numeric(contagem["Veículos"], errors="coerce")
        base, fluxo, auditoria = atropelante.liga_veiculo(
            dados["acid"],
            dados["cond"],
            dados["pe"],
            contagem.set_index("Id.Acidente")["Veículos"],
        )
        grupos, modelos, diferenca = atropelante.testa_idade(base)
        return fluxo, auditoria, grupos, modelos, diferenca
