# Sinistralidade rodoviária em Leiria (2019 e 2023) — Parte 1

Projeto Aplicado em Ciência de Dados, ISCTE-IUL, 2026/27 — Grupo 20.

## Estrutura

- `relatorio/relatorio.pdf`: relatório final (8 páginas de corpo principal, 16 no total).
- `relatorio/latex/relatorio.tex`: fonte LaTeX.
- `codigo/parte1_leiria.ipynb`: preparação, análise, testes de robustez, gráficos, exportação e validação.
- `codigo/requirements.txt`: dependências.
- `dados/`: colocar aqui os 12 Excel originais, de acesso reservado; não incluídos no ZIP de submissão.
- `resultados/`: quadros Excel, CSV agregados, figuras vetoriais, tabelas LaTeX e registos de validação.

## Dados

Obter os dados originais da ANSR através da UC no [Moodle do ISCTE](https://moodle.iscte-iul.pt/) ou solicitá-los à equipa docente. Extrair o arquivo recebido, se necessário, e copiar os 12 Excel diretamente para `dados/`, sem renomear, sem modificar folhas, sem criar subpastas e sem colocar o ZIP original nessa pasta.

```text
dados/
├── README.md
├── acidentes-2010.xlsx
├── acidentes-2011.xlsx
├── acidentes-2012.xlsx
├── acidentes-2013.xlsx
├── acidentes-2014.xlsx
├── acidentes-2015.xlsx
├── acidentes-2016.xlsx
├── acidentes-2017.xlsx
├── acidentes-2018.xlsx
├── acidentes-2019.xlsx
├── acidentes-2023.xlsx
└── acidentes-2024.xlsx
```

Total: 216 251 675 bytes (216,25 MB). Não há ficheiros de 2020–2022 neste conjunto. 2019 e 2023 suportam a análise principal, os restantes anos a série histórica. Conferir os ficheiros com o manifesto `resultados/validacao/sha256_dados.csv` antes de executar. Em PowerShell, na raiz:

```powershell
$manifesto = Import-Csv .\resultados\validacao\sha256_dados.csv
foreach ($r in $manifesto) {
    $p = Join-Path .\dados $r.ficheiro
    if (!(Test-Path -LiteralPath $p -PathType Leaf)) { throw "Falta: $p" }
    if ((Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash -ne $r.sha256) { throw "SHA-256 diferente: $p" }
}
```

## Reprodução

1. Extrair o ZIP mantendo a estrutura e colocar os dados como indicado. Usar Python 3.13.5 (versão de execução validada).
2. A partir da raiz, criar um ambiente e instalar as dependências. Em Windows PowerShell:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r codigo/requirements.txt
   .\.venv\Scripts\python.exe -m jupyter notebook codigo/parte1_leiria.ipynb
   ```

   Em Linux/macOS, substituir `.\.venv\Scripts\python.exe` por `.venv/bin/python`.
3. Executar **Restart Kernel and Run All Cells**. Guardar previamente uma cópia dos resultados de referência e conferir os hashes dos dados; para testar a reprodução, pode remover a pasta `resultados/`. O notebook gera os diretórios e os resultados diretamente dos dados originais e verifica que os 12 XLSX não foram modificados.
4. Para recompilar o relatório, instalar uma distribuição LaTeX com `pdflatex`, Latin Modern e suporte `babel` para português (em Debian: `texlive-lang-portuguese`, `texlive-latex-extra`, `texlive-fonts-recommended` e `lmodern`). Após a geração dos resultados, a partir da raiz:

   ```bash
   cd relatorio/latex
   pdflatex -interaction=nonstopmode -halt-on-error -output-directory=.. relatorio.tex
   pdflatex -interaction=nonstopmode -halt-on-error -output-directory=.. relatorio.tex
   ```

   O PDF fica em `relatorio/relatorio.pdf`. As quatro figuras e as sete tabelas LaTeX dos anexos B–E são geradas pelo notebook; o texto e os quadros principais estão definidos no LaTeX.

## Resultados novos e robustez

- `holm_distribuicoes.csv`: sete testes entre anos, ajuste de Holm.
- `holm_regionais.csv`: oito testes regionais, ajuste de Holm e sensibilidade com variância agrupada por acidente para a gravidade dos peões.
- `intervalos_diferencas.csv`: 11 diferenças de proporções em pontos percentuais, com IC95 individuais (Newcombe-Wilson para acidentes; Wald agrupado por acidente para peões).
- `gravidade_localizacao_or.csv`: quatro razões de chances (OR), diferenças de proporções e respetivos IC95, estratificados por ano e localização.
- `interacao_localizacao.csv`: dois testes de Wald da razão de OR dentro/fora das localidades, ajustados por Holm.
- `Parte1_Leiria_2019_2023_quadros.xlsx`: os resultados anteriores e cinco novas folhas de robustez.

Os testes de Holm usam famílias distintas de sete testes temporais, oito regionais e dois testes de interação. Os IC95 são individuais, não simultâneos. A sensibilidade agrupada por acidente usa uma variante da família regional com oito valores-p. Os resultados pressupõem independência entre acidentes; não se modelou dependência espacial ou temporal residual. Não sustentam interpretações causais nem demonstram uma alteração da interação entre anos.

Os valores oficiais da ANSR permanecem os transcritos no código original. A verificação das 65 células de referência foi confrontada com o enunciado de 28 de outubro de 2026. A comparação independente em `resultados/validacao/comparacao_versao_anterior.txt` documenta uma auditoria anterior, não é uma dependência e não é recriada pelo notebook.

## Entrega

Entregar o relatório e o código num ZIP através do Moodle. Não incluir os 12 Excel originais, caches ou ficheiros que contenham microdados. Utilizar os dados exclusivamente no âmbito da UC e eliminá-los no final do semestre. Não forçar a inclusão no GitHub com `git add -f`. Os dados originais não são distribuídos neste pacote.
