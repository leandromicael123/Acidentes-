# Análise em Python

Abra `Analise_Peoes_Carros.ipynb` nesta pasta para percorrer a análise. Instale as dependências em `requirements.txt`.

- `analise_notebook.py` reúne os caminhos e as operações usadas pelo notebook.
- `preparacao.py` harmoniza os ficheiros ANSR. `dados_modelos.py` constrói as amostras e preditores.
- `avaliacao_temporal.py` compara os modelos em anos posteriores ao treino. A classe `PainelPassadeiras` concentra a preparação de atributos para cada ano.
- `sensibilidade.py` define as amostras, os ajustes e os testes para omissos e truncagem de idades. `validacao_metodologica.py` executa estes testes, reavalia a cartografia e exporta as tabelas e o grafo.
- `atropelante.py`, `investigacao.py`, `rede_historica.py`, `contexto_urbano.py` e `populacao.py` contêm as restantes análises.

Consulte a [descrição dos CSV de validação](../../resultados_temporais/validacao/README.md) para recalcular os testes.
