# Parte 2 — Atropelamentos junto a passadeiras e lesões em carros mais antigos

Projeto Aplicado em Ciência de Dados, ISCTE-IUL, 2026/27 — Grupo 20.

## Reprodução da análise

1. Obter os 12 Excel originais da ANSR através do Moodle da UC. Colocar os ficheiros `acidentes-2010.xlsx` a `acidentes-2019.xlsx`, `acidentes-2023.xlsx` e `acidentes-2024.xlsx`, sem renomear, em `codigo/Parte2_PeoesCarros/dados/`, ou definir a variável de ambiente `PACD_ANSR` com o caminho da pasta autorizada.
2. As fontes públicas complementares utilizadas na análise encontram-se nas subpastas de `dados/`. A proveniência, os links e as licenças estão em [dados/FONTES.txt](dados/FONTES.txt) e nos README de cada subpasta. Para reproduzir os resultados, utilizar os mesmos extratos e conservar a estrutura das pastas. Se o ZIP de submissão não contiver os dados públicos, é necessário obtê-los separadamente; o acesso aos extratos preparados deve ser acordado com os docentes.
3. Usar Python 3.12. Na pasta `codigo/Parte2_PeoesCarros`, instalar as dependências:

   ```powershell
   python -m pip install -r requirements.txt -r requirements-notebook.txt
   python -m ipykernel install --user --name pacd --display-name "Python PACD"
   ```

4. Abrir [Analise_Peoes_Carros.ipynb](codigo/Parte2_PeoesCarros/Analise_Peoes_Carros.ipynb) no VS Code ou Jupyter com esse kernel. Reiniciar o kernel e executar todas as células por ordem. O notebook valida os ficheiros ANSR, recalcula os modelos e gera as figuras; não depende dos resultados publicados.
5. Consultar o [README do código](codigo/Parte2_PeoesCarros/README.md) para mais detalhes sobre o Quarto e a exportação de resultados, e o [índice de resultados](outputs/README.md) para os CSV agregados.

## Submissão

O relatório final em PDF deve acompanhar o código no ZIP entregue através do Moodle. O atlas de figuras e o Markdown em `outputs/` não substituem o relatório final.

Não incluir os Excel ANSR, dados de entrada, caches ou microdados no ZIP. Usar os dados reservados exclusivamente no âmbito da UC e eliminá-los no final do semestre. Não publicar os dados reservados nem partilhar o trabalho de forma que facilite a cópia por outros grupos.
