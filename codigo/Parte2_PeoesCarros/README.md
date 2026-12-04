# Análise em Python

Abra `Analise_Peoes_Carros.ipynb` nesta pasta para percorrer a análise. Instale as dependências em `requirements.txt`.

- `analise_notebook.py` reúne os caminhos e as operações usadas pelo notebook.
- `preparacao.py` harmoniza os ficheiros ANSR. `dados_modelos.py` constrói as amostras e preditores.
- `avaliacao_temporal.py` compara os modelos em anos posteriores ao treino. A classe `PainelPassadeiras` concentra a preparação de atributos para cada ano.
- `sensibilidade.py` define as amostras, os ajustes e os testes para omissos e truncagem de idades. `validacao_metodologica.py` executa estes testes, reavalia a cartografia e exporta as tabelas e o grafo.
- `atropelante.py`, `investigacao.py`, `rede_historica.py`, `contexto_urbano.py` e `populacao.py` contêm as restantes análises.

- `eda_csv.py` exporta um perfil e uma tabela de frequências por fonte. `exportacao_analise.py` regista os ajustes e testes numa execução do relatório. `resultados_csv.py` junta as saídas da avaliação temporal e da validação de sensibilidade.
- `estilo_graficos.py` define a identidade das figuras. `atlas_graficos.py` reúne os PNG e as legendas do documento renderizado num PDF com marcadores.
- Ao executar `relatorio.py`, o relatório publica automaticamente os PNG em `resultados_temporais/graficos/png/` e mantém as cópias de trabalho necessárias para compor o documento.

## Reproduzir as exportações

Na raiz do repositório, com as dependências instaladas e os ficheiros ANSR na pasta de dados, use os comandos abaixo em PowerShell. A geração do documento requer o Pandoc.

```powershell
$codigo = 'codigo/Parte2_PeoesCarros'
$env:PACD_EXPORTACAO = Join-Path (Get-Location) 'resultados_temporais/analise'
python "$codigo/eda_csv.py" --ansr "$codigo/dados"
python "$codigo/relatorio.py" "$codigo/Parte2_PeoesCarros.qmd"
python "$codigo/resultados_csv.py" --resultados resultados_temporais --saida $env:PACD_EXPORTACAO
python "$codigo/atlas_graficos.py" "$codigo/Parte2_PeoesCarros.md" 'resultados_temporais/graficos/figuras.pdf'
```

Consulte o [índice de resultados](../../resultados_temporais/README.md) e a [descrição dos CSV de validação](../../resultados_temporais/validacao/README.md).
