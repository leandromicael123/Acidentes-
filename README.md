# Sinistralidade rodoviária em Leiria (2019 e 2023) — Parte 1

## Organização

- `relatorio/relatorio.pdf`: versão final do relatório, com oito páginas de corpo principal.
- `relatorio/latex/relatorio.tex`: código-fonte LaTeX; as figuras e tabelas de anexos são lidas de `resultados/`.
- `dados/`: pasta para os 12 ficheiros XLSX originais da ANSR (2010–2019, 2023 e 2024), não incluídos nesta versão pública.
- `codigo/parte1_leiria.ipynb`: notebook único, com preparação, análise, testes, gráficos, exportação e validação.
- `codigo/requirements.txt`: dependências Python.
- `resultados/`: quadros Excel, CSV agregados, figuras vetoriais, tabelas LaTeX geradas e registos de validação. Os ficheiros originais nunca são escritos nesta pasta.

## Reprodução

1. Clonar o branch ou extrair o ZIP mantendo a estrutura de pastas. Colocar os 12 ficheiros originais da ANSR em `dados/`, sem renomear.
2. A partir da raiz, instalar as dependências: `python -m pip install -r codigo/requirements.txt`.
3. Abrir `codigo/parte1_leiria.ipynb` no Jupyter e executar **Restart Kernel and Run All Cells**. Pode apagar `resultados/` antes de executar; o notebook recria os diretórios e gera todos os resultados estatísticos necessários à compilação. Não importa gráficos nem lê quadros agregados como entradas. O código verifica a integridade dos 12 XLSX por SHA-256 antes e depois da execução.
4. Para recompilar o relatório, é necessária uma distribuição LaTeX com `pdflatex` e os pacotes usados no preâmbulo. A partir da raiz:

   ```bash
   cd relatorio/latex
   pdflatex -interaction=nonstopmode -halt-on-error -output-directory=.. relatorio.tex
   pdflatex -interaction=nonstopmode -halt-on-error -output-directory=.. relatorio.tex
   ```

   O PDF é escrito em `relatorio/relatorio.pdf`. As tabelas B, C e D e os quatro gráficos são produzidos pelo notebook; os restantes quadros e o texto encontram-se no LaTeX, preservados da versão final revista.

## Observações

O notebook reúne o cálculo original, as análises complementares e os procedimentos de validação. Os valores oficiais publicados pela ANSR são os transcritos no código original, não uma nova consulta ao relatório oficial. O enunciado integral não foi fornecido; a verificação baseia-se nos valores de referência transcritos e na auditoria anterior. Os anos 2020–2022 não têm dados neste conjunto. Os testes usam valores-p não ajustados e nível nominal de 5%.

Os ficheiros em `resultados/validacao/` registam a execução e a comparação independente com a versão anterior. A comparação externa não é uma dependência do notebook.
