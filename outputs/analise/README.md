# Testes, modelos e quadros

| CSV | Conteúdo |
| --- | --- |
| [Testes do relatório](testes/testes_relatorio.csv) | Estatística, hipótese nula ou contraste, amostra, graus de liberdade ou réplicas quando aplicável, valor-p e intervalos. |
| [Testes de sensibilidade](testes/testes_sensibilidade.csv) | Omissos na cartografia, truncagem das idades e estabilidade das listas de visitas à data do mapa. |
| [Ajustes](modelos/ajustes.csv) e [coeficientes](modelos/coeficientes.csv) | 45 ajustes identificados por bloco e 795 linhas de estimativas, com fórmula ou termos, tamanho da amostra, covariância, verosimilhança, AIC, erro-padrão, estatística de Wald, valor-p e IC95%. |
| [Métricas temporais](modelos/metricas_validacao.csv) | 70 linhas de resultados por modelo, ano, análise e origem, incluindo os exercícios anteriores. |
| [Contrastes bootstrap](modelos/contrastes_bootstrap.csv) | Diferenças e IC95% da avaliação temporal. A coluna `ic95_exclui_zero` indica se ambos os limites ficam do mesmo lado de zero. |
| [Índice dos quadros](quadros/indice.csv) | Os 67 quadros do relatório e do suplemento, em CSV individuais. |

O valor-p nominal e o valor-p ajustado por Holm têm colunas distintas. O ajuste nos testes do relatório aplica-se às quatro faixas da diferença de idade, às duas cidades no teste de Moran e às duas correlações com comércio. As comparações cartográficas mantêm as famílias de testes da [validação](../validacao/README.md). As colunas booleanas usam o limiar de 0,05. Os zeros numéricos em valores-p de correlações correspondem ao limite da precisão do cálculo. Uma célula vazia indica que a medida não se aplica ou não foi estimada. As correlações simples são exploratórias devido à dependência espacial ou à presença de vários condutores na mesma colisão. Os coeficientes dos modelos usam valores-p nominais. As métricas preditivas têm valores-p apenas quando existe um teste comparativo válido.

## Leitura dos resultados

- **Idade do carro e lesão do condutor.** Na logística condicional ajustada, mais dez anos associaram-se a um OR de 2,66 (IC95% 2,32–3,04, p = 2,51 × 10⁻⁴⁵). A comparação usa 1 277 colisões com um condutor com lesão grave. Os quatro escalões de diferença de idade mantêm p de Holm abaixo de 0,05. A interpretação é associativa e depende da seleção de acidentes com vítimas. A evidência de diferenças por período (p = 0,110) ou de um efeito adicional dos cortes de coorte (p = 0,053) é inconclusiva.
- **Idade do carro e gravidade no peão.** No modelo ajustado, OR de 1,08 por década (IC95% 1,03–1,15, p = 0,0043). Em 2023–2024, o IC95% (0,96–1,21) inclui 1.
- **Rede viária e chuva.** Há concentração espacial em Lisboa e no Porto face à distribuição proporcional ao comprimento da rede (p de Holm = 0,002 em cada cidade). Os modelos de chuva por dia e por hora foram inconclusivos (p = 0,830 e 0,396).
- **Sinalização nas passadeiras.** A associação com semáforo é sensível ao ajuste por comércio. O OR passou de 0,97 (p = 0,554) para 0,74 (p = 7,17 × 10⁻¹⁰). O agrupamento espacial alarga o IC95% para 0,65–0,84 no ajuste com comércio. Estes resultados descrevem a amostra observada e a especificação.
- **Listas de visitas em 2024.** O HGB sem histórico ficou três casos abaixo do Bayes empírico no top 20, com IC95% de −11 a +5. Os contrastes de 50 e 100 visitas também incluem zero. Na sensibilidade à data da cartografia, nenhum dos 36 testes de listas ficou abaixo de 0,05 após Holm.

As linhas `p2-modelos-06`, `p2-modelos-07` e `p2-modelos-08` correspondem, respetivamente, a qualquer lesão, lesão grave e morte. Cada linha da tabela de coeficientes remete para a respetiva especificação em `ajustes.csv`.
