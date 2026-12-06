# Documentos renderizados

A execução de `relatorio.py` grava aqui o Word, o Markdown calculado e o JSON dos quadros. As figuras são lidas da pasta [graficos/png](../graficos/png/).

O código-fonte do documento encontra-se em `codigo/Parte2_PeoesCarros/Parte2_PeoesCarros.qmd`.

## Verificação do Word parcial

O documento `PACD_Grupo20_Figuras_Revistas_Parcial.docx` contém 15 imagens com legenda. Cada uma tem um PNG correspondente. Para encontrar a imagem pelo número usado no Word, consulte a coluna `figura_word`. [Auditoria das figuras](../graficos/auditoria_visual.csv)

A verificação comparou campos numéricos de 264 linhas de 29 quadros. Em 262 linhas, os valores correspondiam aos CSV com a precisão apresentada. As duas diferenças ocorreram nas extremidades de intervalos de confiança.

| Quadro e termo | No Word | CSV com o quantil normal de 95% |
| --- | --- | --- |
| B21, limite inferior para tipo de ligeiro desconhecido com Tukey | 0,57 | 0,575004, apresentado como **0,58** a duas casas |
| B22, limite superior para 20 ou mais comércios no modelo completo | 6,49 | 6,484998, apresentado como **6,48** a duas casas |

O cálculo com 1,96 reproduz os dois valores do Word. A diferença está na precisão usada para o quantil. Os coeficientes e a leitura dos intervalos face a 1 coincidem. [Truncagem](../validacao/tukey_coeficientes.csv) · [Omissões cartográficas](../validacao/omissos_coeficientes.csv)

- **Atropelamentos.** Os 10.025 acidentes e a taxa anual de 44,8 por 100 mil residentes referem-se aos 308 concelhos. As 38.949 passadeiras, os 25,6% dos casos atribuídos a 550 travessias e as quatro primeiras visitas pertencem à área descritiva dos 21 concelhos. As visitas propostas têm três casos em 2023–2024, com pelo menos um peão morto ou ferido grave em cada grupo. [Concelhos](../analise/quadros/56_concelhos.csv) · [Primeiras visitas](../analise/quadros/04_quadro_4.csv)
- **Comparação das listas.** As primeiras 20 visitas abrangem 17, 19 e 16 ocorrências na avaliação original pela contagem, Bayes empírico e HGB sem histórico. O IC de −11 a +5 compara o HGB com o Bayes empírico. Os testes contra a contagem histórica são os 36 contrastes da análise cartográfica. O mapa de 2026 nessa análise dá 17 para o HGB sem histórico porque a amostra segue outro recorte. [Avaliação original](../locais_previsao.csv) · [Intervalos](../locais_diferencas.csv) · [Sensibilidade cartográfica](../validacao/osm_2024_metricas.csv)
- **Condutores e peões.** A reconciliação de integridade altera as amostras e os resultados anteriores. Os valores de referência são os CSV de [integridade](../validacao/integridade/fluxo_amostras.csv), [riscos absolutos](../validacao/integridade/riscos_absolutos.csv) e [coeficientes](../validacao/integridade/coeficientes.csv). O relatório e as exportações devem ser regenerados com o workflow de integridade, que verifica a correspondência entre estas fontes e os quadros finais. A conclusão continua a referir associações, não causalidade.
- **Âmbito das figuras.** O código usa os registos do Continente para a distribuição horária da Figura 1 do Word e para o painel C da Figura B3. As legendas na fonte refletem esse âmbito. No painel A de B3, a série do Eurostat usa a classe acima de 20 anos para Portugal e a série da ANSR inclui os 20 anos no Continente. A figura distingue os dois recortes. [Dados do parque do Eurostat](https://ec.europa.eu/eurostat/databrowser/view/road_eqs_carage/default/table)
- **Histórico no OpenStreetMap.** Os extratos de janeiro de 2023 e 2024 mostram travessias a 100 m de três dos quatro pontos de visita. A Estrada de Benfica tem zero nos dois extratos. A fonte do relatório passou a identificar esse local e a distinguir as travessias na envolvente do histórico de cada nó. [Extratos](../analise/quadros/06_osm_historico_primeiras_visitas.csv) · [Histórico dos nós](../analise/quadros/61_quadro_b18.csv)

A auditoria acima refere-se à versão anterior à reconciliação dos condutores. A execução do workflow de integridade verifica as novas exportações; a revisão gráfica e a paginação do documento final continuam a ser necessárias.
