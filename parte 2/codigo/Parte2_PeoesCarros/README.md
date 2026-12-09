# Análise em Python

Abra `Analise_Peoes_Carros.ipynb` nesta pasta para executar os 86 blocos da análise Quarto e ver as 19 figuras diretamente no notebook. Instale as dependências de `requirements.txt` e `requirements-notebook.txt`.

```powershell
python -m pip install -r requirements.txt -r requirements-notebook.txt
python -m ipykernel install --user --name pacd --display-name "Python PACD"
```

Abra o notebook no VS Code ou Jupyter com esse kernel e execute todas as células. Os 12 Excel ANSR devem estar em `dados/` nesta pasta, ou indique o caminho autorizado na variável `PACD_ANSR`. O regressor XGBoost Poisson foi excluído das listas de inspeção por não integrar a análise final do relatório; os classificadores XGBoost dos condutores permanecem na análise complementar. O notebook recalcula obrigatoriamente as avaliações temporais, os diagnósticos e os testes de sensibilidade antes de executar os 86 blocos do Quarto. Não copia nem consulta CSV de resultados publicados. Os CSV em `dados/` são fontes de entrada públicas; os CSV intermédios necessários aos módulos são gerados nesta execução. O workflow testa o notebook sem a pasta `outputs/` original. O código científico dos 86 blocos está visível nas células `%%analise`. O Quarto continua a ser a fonte de referência; o executor valida a correspondência e a ordem antes de executar cada célula. Os gráficos são gerados a partir dos objetos Matplotlib em memória; não são importados de `outputs/graficos/`. As ortofotografias de origem são a única entrada raster. A execução usa uma pasta temporária e não substitui os ficheiros publicados. Não publique o notebook executado com dados reservados.

- `analise_notebook.py` reúne os caminhos e as operações usadas pelo notebook.
- `preparacao.py` organiza a leitura, a comparação dos totais oficiais, a normalização dos acidentes, a correção geográfica e a integração de condutores e peões em funções independentes. `dados_modelos.py` constrói as amostras e os preditores.
- `avaliacao_temporal.py` compara os modelos em anos posteriores ao treino. A classe `PainelPassadeiras` concentra a preparação de atributos para cada ano.
- `sensibilidade.py` define as amostras, os ajustes e os testes para omissos e truncagem de idades. `validacao_metodologica.py` executa estes testes, reavalia a cartografia e exporta as tabelas e o grafo.
- `atropelante.py`, `investigacao.py`, `rede_historica.py`, `contexto_urbano.py` e `populacao.py` contêm as restantes análises.

- `eda_csv.py` exporta um perfil e uma tabela de frequências por fonte. `exportacao_analise.py` regista os ajustes e testes numa execução do relatório. `resultados_csv.py` junta as saídas da avaliação temporal e da validação de sensibilidade.
- `estilo_graficos.py` define a identidade das figuras. `atlas_graficos.py` reúne os PNG e as legendas do documento renderizado num PDF com marcadores.
- Ao executar `relatorio.py`, os PNG ficam em `outputs/graficos/png/` e o Word, o Markdown renderizado e o JSON dos quadros em `outputs/relatorios/`.

## Validação das figuras

O workflow de figuras valida os diagramas e chama o workflow reutilizável do notebook. Ambos executam os 86 blocos a partir das fontes, com os resultados publicados isolados, e comparam os 93 CSV usando o mesmo diagnóstico (rtol=1e-8 e atol=1e-10). A comparação não exige igualdade textual do CSV, mas verifica os valores e a estrutura. As 19 imagens são verificadas quanto ao formato, dimensões, resolução e conteúdo. Na validação gráfica, o atlas e as versões a 300 dpi são produzidos a partir das figuras e legendas recém-geradas.

## Manter notebook e Quarto sincronizados

O código dos blocos é editado no Quarto. Depois de uma alteração, execute nesta pasta:

```powershell
python sincroniza_notebook.py
python sincroniza_notebook.py --verificar
```

O segundo comando verifica a sintaxe Python, a ordem e a correspondência dos blocos. O notebook mostra o código efetivamente executado, não uma cópia meramente ilustrativa. Os comentários explicam as decisões metodológicas. Os nomes de objetos principais são descritivos; as chaves de dados ANSR são preservadas para compatibilidade.

## Reproduzir as exportações

Na raiz do repositório, com as dependências instaladas e os ficheiros ANSR na pasta de dados, use os comandos abaixo em PowerShell. A geração do documento requer o Pandoc.

```powershell
$codigo = 'codigo/Parte2_PeoesCarros'
$env:PACD_EXPORTACAO = Join-Path (Get-Location) 'outputs/analise'
python "$codigo/eda_csv.py" --ansr "$codigo/dados"
python "$codigo/relatorio.py" "$codigo/Parte2_PeoesCarros.qmd"
python "$codigo/resultados_csv.py" --resultados outputs --saida $env:PACD_EXPORTACAO
python "$codigo/atlas_graficos.py" 'outputs/relatorios/Parte2_PeoesCarros.md' 'outputs/graficos/figuras.pdf'
```

Consulte o [índice de resultados](../../outputs/README.md) e a [descrição dos CSV de validação](../../outputs/validacao/README.md).
