# Sinistralidade rodoviária em Leiria (2019 e 2023) — Parte 1

Projeto Aplicado em Ciência de Dados, ISCTE-IUL, 2026/27 — Grupo 20.

Análise dos acidentes com vítimas em Leiria em 2019 e 2023, com os 13 indicadores mensais do enunciado, comparação com o Continente e contextualização histórica. O relatório tem oito páginas de corpo principal.

## 1. Estrutura

```text
Acidentes-/
├── codigo/
│   ├── parte1_leiria.ipynb
│   └── requirements.txt
├── dados/
│   └── README.md
├── relatorio/
│   ├── relatorio.pdf
│   └── latex/
│       └── relatorio.tex
├── resultados/
│   ├── Parte1_Leiria_2019_2023_quadros.xlsx
│   ├── *.csv
│   ├── figuras/
│   ├── tabelas/
│   └── validacao/
├── .gitignore
└── README.md
```

## 2. Obter e colocar os dados

Os dados originais da ANSR foram disponibilizados pela equipa docente no âmbito da UC. Obter os ficheiros através do [Moodle do ISCTE](https://moodle.iscte-iul.pt/) ou solicitá-los à equipa docente por via institucional. Não existe neste repositório uma ligação pública de descarga autorizada.

Clonar o branch (ou extrair o ZIP de submissão mantendo a estrutura):

```bash
git clone --branch Primeira-parte --single-branch https://github.com/leandromicael123/Acidentes-.git
cd Acidentes-
```

Se os dados estiverem num ZIP, extrair os 12 Excel originais e copiá-los diretamente para `dados/`, ao lado do README. Não colocar a pasta de origem inteira dentro de `dados/`, não copiar o ZIP e não alterar os nomes, as folhas ou o conteúdo dos Excel.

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

Dimensão total dos ficheiros originais utilizados: 216 251 675 bytes (216,25 MB; aproximadamente 206,23 MiB). Não existem ficheiros de 2020–2022 neste conjunto. Os anos 2019 e 2023 são usados na análise principal; os restantes são necessários para reproduzir o Anexo C.

Conferir a lista e a integridade SHA-256 com o manifesto em [`resultados/validacao/sha256_dados.csv`](resultados/validacao/sha256_dados.csv). O notebook calcula os hashes antes e depois de executar para verificar que os dados não foram modificados; a comparação com o manifesto de referência deve ser feita antes da execução.

Em Windows PowerShell, na raiz do projeto:

```powershell
$manifesto = Import-Csv .\resultados\validacao\sha256_dados.csv
foreach ($r in $manifesto) {
    $p = Join-Path .\dados $r.ficheiro
    if (!(Test-Path -LiteralPath $p -PathType Leaf)) { throw "Falta: $p" }
    $hash = (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash
    if ($hash -ne $r.sha256) { throw "SHA-256 diferente: $p" }
}
Write-Host '12 ficheiros ANSR conferidos.'
```

Se existir uma divergência, confirmar com o docente a versão dos dados. Não substituir silenciosamente o manifesto nem os resultados.

## 3. Executar o notebook

É necessário Python (versão registada no notebook: 3.13.5). As dependências estão listadas em `codigo/requirements.txt`; não estão fixadas por versão. A partir da raiz:

```bash
python -m venv .venv
```

Ativar o ambiente em Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Em Linux/macOS, usar `source .venv/bin/activate`. Se o PowerShell bloquear a ativação, pode usar diretamente `.\.venv\Scripts\python.exe` em vez de `python`, sem alterar a política de execução.

```bash
python -m pip install -r codigo/requirements.txt
python -m jupyter notebook codigo/parte1_leiria.ipynb
```

No Jupyter, selecionar o kernel do ambiente instalado e executar **Restart Kernel and Run All Cells**. O notebook pode ser aberto a partir da raiz ou da pasta `codigo/` e procura a raiz que contém `dados/` e `codigo/`. Não necessita de editar caminhos absolutos.

O notebook gera os diretórios de resultados quando não existem. Para testar a reprodução, guardar uma cópia dos resultados de referência, verificar os dados com o manifesto e só depois remover a pasta `resultados/`. Não apagar `dados/` durante a execução.

## 4. Resultados e validação

- `quadro_mensal_2019.csv` e `quadro_mensal_2023.csv`: 13 indicadores por mês, 312 células no total.
- `testes_distribuicoes.csv` e `testes_regionais.csv`: sete comparações entre anos e oito comparações regionais.
- `historico_ansr.csv`, `gravidade_categorias.csv`, `gravidade_concelhos.csv`, `indicadores_regionais.csv`, `peoes_mensal.csv`, `correlacoes_mensais.csv`, `totais_ansr.csv` e `totais_leiria.csv`: análises complementares.
- `Parte1_Leiria_2019_2023_quadros.xlsx`: resultados consolidados.
- `figuras/`: quatro gráficos vetoriais em PDF.
- `tabelas/`: três tabelas LaTeX dos anexos B, C e D.
- `validacao/`: hashes dos dados, registo de execução e identificação de empates; `comparacao_versao_anterior.txt` documenta uma comparação independente anterior e não é uma dependência nem é recriada pelo notebook.

O código gera gráficos e quadros a partir dos dados originais, sem importar gráficos ou resultados previamente calculados. A validação verifica as 65 células de referência do enunciado, a coerência das contagens, os 12 anos históricos e a integridade dos Excel.

Os valores-p apresentados usam o nível nominal de 5%, sem ajuste para comparações múltiplas. A ausência de significância não demonstra igualdade. Os valores oficiais publicados pela ANSR são os transcritos no código original; as diferenças relativamente aos ficheiros de 2023 são discutidas na secção 2.1 do relatório.

## 5. Compilar o relatório

Instalar uma distribuição LaTeX com `pdflatex`, Latin Modern e suporte `babel` para português (em Debian: `texlive-lang-portuguese`, `texlive-latex-extra`, `texlive-fonts-recommended` e `lmodern`). Após a geração dos resultados, a partir da raiz:

```bash
cd relatorio/latex
pdflatex -interaction=nonstopmode -halt-on-error -output-directory=.. relatorio.tex
pdflatex -interaction=nonstopmode -halt-on-error -output-directory=.. relatorio.tex
```

O PDF fica em `relatorio/relatorio.pdf`. As figuras e os anexos B, C e D são lidos de `resultados/`; o texto e os quadros principais estão definidos no LaTeX. Confirmar o índice, as 15 páginas totais (oito de corpo principal) e a consistência com os resultados do notebook. O workflow de compilação também verifica a paginação antes de publicar o PDF.

## 6. Entrega e proteção dos dados

De acordo com o enunciado, entregar o relatório PDF e o código num ficheiro ZIP através do Moodle, no grupo correspondente. Não incluir os 12 Excel originais da ANSR, nem cópias, caches ou ficheiros temporários contendo microdados. Como são os dados propostos pela equipa docente, a sua obtenção é feita pelo canal institucional, não por uma ligação pública.

O `.gitignore` exclui `dados/` (exceto o README) e ficheiros temporários de execução. Não utilizar `git add -f` para forçar a inclusão dos dados. Os dados devem ser utilizados exclusivamente no âmbito da UC e totalmente eliminados no final do semestre, nos termos do enunciado. Evitar a disponibilização pública do trabalho a outros grupos durante a avaliação.

Antes de submeter, conferir que o PDF corresponde à versão final, que o notebook foi executado sem erros e que o ZIP não contém microdados.
