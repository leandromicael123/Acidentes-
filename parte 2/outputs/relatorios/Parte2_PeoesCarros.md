---
title: "Atropelamentos junto a passadeiras e lesões em carros mais antigos"
subtitle: "Projeto Aplicado em Ciência de Dados 2026/27, Parte 2"
author:
  - "Grupo 20"
  - "125293 - Leandro Bernardo"
  - "130667 - Tiago Oeber da Fonseca"
  - "43905 - Paula Relvas"
  - "130668 - Pedro Gonçalves"
  - "130584 - Inês Alves Poeira"
date: "Licenciatura em Ciência de Dados, dezembro de 2026"
lang: pt-PT
toc-title: "Índice"
---







```{=openxml}
<w:p><w:pPr><w:sectPr><w:type w:val="nextPage"/><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="708" w:footer="708" w:gutter="0"/></w:sectPr></w:pPr></w:p>
```



# Resumo executivo

| 10.025 | 1,4% / 25,6% | +1,16 p.p. |
|:---:|:---:|:---:|
| Acidentes com peões em 2023–2024 | Passadeiras e casos atribuídos | Diferença de lesão grave ou mortal no carro mais antigo |

Analisámos a concentração dos atropelamentos e a relação entre a idade dos automóveis e a gravidade das lesões, com dados da ANSR de 2010 a 2019 e de 2023 a 2024, complementados por informação cartográfica e populacional.

Para assegurar observações suficientes e reduzir erros de associação espacial, restringimos a análise aos concelhos com pelo menos 50 peões registados em passagens sinalizadas e 70% dos pontos até 20 m de uma passadeira cartografada. A regra resultou em 21 concelhos e 38.949 passadeiras. Destas, 1,4% concentraram 25,6% dos atropelamentos atribuídos. Dos 39 grupos com pelo menos três casos e ocorrências em ambos os anos de 2023 e 2024, 32 passaram a verificação geográfica. Quatro locais de Lisboa destacaram-se pela recorrência e gravidade, cada um com três acidentes e um caso grave ou mortal; em Dom João II e Benfica é necessário confirmar a configuração histórica das travessias antes de decidir obras.

Entre os 4.884 acidentes de 2024 avaliados, a utilização do mapa atual em vez do de janeiro de 2024 alterou a associação a uma travessia em 519 casos (10,6%). Na avaliação com cartografia histórica, nenhum modelo demonstrou vantagem estatisticamente significativa sobre a contagem histórica.

Nas 75.664 colisões entre veículos de idades diferentes, a frequência de lesão grave ou mortal foi de 2,34% no condutor do automóvel mais antigo e de 1,17% no mais recente. Na mesma colisão, dez anos adicionais de idade do automóvel estiveram associados a chances 2,97 vezes superiores de lesão grave ou mortal, após ajuste pelas características dos condutores e pelo tipo de veículo. Nos atropelamentos, a diferença estimada entre automóveis de cinco e 15 anos foi de 0,58 pontos percentuais na probabilidade de lesão grave ou mortal do peão; a associação não foi conclusiva em 2023–2024.

Os resultados orientam inspeções, mas a falta de volumes de atravessamentos impede estimar o risco por travessia. A associação com a idade dos automóveis não demonstra causalidade.



```{=openxml}
<w:p><w:pPr><w:sectPr><w:type w:val="nextPage"/><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="708" w:footer="708" w:gutter="0"/></w:sectPr></w:pPr></w:p>
```

# 1. Introdução

Em 2024, a ANSR contabilizou **595 mortos e 2.455 feridos graves a 30 dias** em Portugal Continental (ANSR, 2026, Quadro III.2). A estratégia Visão Zero 2030 inclui a segurança da infraestrutura e dos veículos entre as suas prioridades (Governo de Portugal, 2026). Para os municípios, a decisão imediata é onde concentrar as vistorias. Para a política automóvel, interessa perceber quem sofre as lesões mais graves após uma colisão e que informação é necessária para avaliar medidas sobre a frota.

A primeira pergunta é onde se concentram os atropelamentos de peões e que passadeiras corrigir primeiro. Uma rua movimentada pode concentrar acidentes mesmo quando cada travessia é pouco arriscada. Comparamos contagens e taxas por população residente, verificamos os pontos no mapa e testamos quantos casos uma lista anual abrangeria com um orçamento fixo de visitas.

A segunda pergunta é se, numa colisão entre dois automóveis ligeiros, o condutor do carro mais antigo tem maior probabilidade de morrer ou ficar ferido com gravidade. Comparar os dois condutores do mesmo acidente reduz diferenças de contexto. Comparamos ainda a gravidade das lesões dos peões em atropelamentos com um único veículo registado. Esse cruzamento permite estudar a associação com a idade do automóvel do ponto de vista de quem vai no carro e de quem é atingido, em amostras e com medidas distintas.

O diagrama da Secção 2.1 mostra como os registos de acidentes foram ligados ao mapa, aos residentes e ao parque automóvel.

O contributo do Grupo 20 consiste na integração e validação dos registos da ANSR com cartografia contemporânea e histórica, na comparação temporal de listas de inspeção e na análise emparelhada da gravidade das lesões dos condutores. O grupo desenvolveu o código de preparação, os testes de sensibilidade e os produtos cartográficos que permitem reproduzir e verificar estas análises.

## 1.1 Enquadramento na literatura

As funções de desempenho de segurança (*safety performance functions*) estimam quantos acidentes se esperam em locais semelhantes, tendo em conta o volume de peões, o tráfego e as características da via. Miranda-Moreno et al. (2011) estimaram em conjunto os fatores associados ao movimento pedonal e aos acidentes em interseções. O Bayes empírico combina a expectativa do modelo com o histórico do local e reduz a influência de contagens extremas (Hauer et al., 2002). Aqui, a população residente descreve a envolvente; as contagens de peões e do trânsito seriam necessárias para estimar a exposição na travessia.

A sinalização pode alterar o percurso, a espera e a forma como cada pessoa atravessa. Knoblauch et al. (1996) observaram diferenças de comportamento nos atravessamentos por idade e condições da travessia. A hipótese de compensação de risco exigiria medições desse comportamento antes e depois de uma alteração. Para estimar o efeito local da instalação de semáforos, seriam ainda precisos a data da obra, locais comparáveis e o histórico de volumes.

A comparação de condutores da mesma colisão elimina fatores comuns aos dois, como o local e a hora. A razão de chances condicional baseia-se nos pares discordantes; a razão de riscos usa também os pares concordantes (Cummings et al., 2003). A inclusão no boletim depende de quem se magoa. Se características dos carros e força do impacto afetam a probabilidade de inclusão, selecionar só colisões com vítimas pode introduzir viés de colisor. Estudos sobre a frota encontram associações entre a idade do carro e lesões dos condutores (Høye, 2019). Para quem atravessa, a altura da frente do veículo e a velocidade também importam (Monfort e Mueller, 2025).

# 2. Dados e preparação

## 2.1 Fontes e unidades de análise

Os ficheiros da Autoridade Nacional de Segurança Rodoviária (ANSR) cobrem 2010 a 2019, 2023 e 2024. Os dados de 2020 a 2022 estão em falta. O identificador de acidente liga as tabelas de acidentes, condutores e veículos, passageiros e peões. A comparação nacional de atropelamentos usa 2023 e 2024, que incluem as regiões autónomas. A preparação longitudinal e a análise dos condutores usam o Continente, com 398.696 acidentes, 605.188 condutores e 65.981 peões.

As folhas de 2010–2019 desdobram alguns registos por «Nomeoutrosfactores». Consolidámos 7.964 linhas repetidas em todos os restantes campos e preservámos os fatores associados. Essas repetições incluíam 3.527 linhas de feridos graves, 22,5% das linhas dessa lesão em 2010–2019. As colunas etárias são contagens, pelo que expandimos as linhas agregadas: no Continente, acrescentam 680 condutores. O fluxo é 612.472 − 7.964 + 680 = 605.188.

A coluna 60–64 falta nas dez folhas antigas. Quando todos os outros escalões e o indicador «Não definido» são zero, reconstruímos esse escalão por exclusão, assinalando 26.975 condutores como inferidos. A hipótese de codificação exaustiva é explícita; repetimos o ajuste mantendo estes casos como idade desconhecida. Nos ficheiros recentes, uma linha sem contagem etária permanece desconhecida. Os CSV de integridade guardam as contagens por ano, os testes e os coeficientes de cada cenário.

O OpenStreetMap fornece a localização e os atributos de passadeiras, paragens, escolas, comércio e serviços (OpenStreetMap contributors, 2026; Geofabrik, s.d.). A Carta Administrativa Oficial de Portugal (CAOP2025) identifica o concelho de cada local. O INE fornece as estimativas anuais de residentes por concelho (INE, 2026) e a grelha censitária do JRC e do Eurostat permite estimar a população à volta das passadeiras (Pigaiani et al., 2024, rev. 2026). O Eurostat (2026) também fornece a distribuição dos automóveis ligeiros de passageiros por classe de idade. O Quadro 1 reúne as fontes.

Table: Quadro 1. Fontes de dados, conteúdo e acesso.

|Fonte                                 |O que usámos                                                         |Acesso                                 |
|:-------------------------------------|:--------------------------------------------------------------------|:--------------------------------------|
|ANSR (12 ficheiros Excel)             |Acidentes com vítimas, condutores e peões de 2010 a 2019, 2023 e 2024|Acesso reservado                       |
|OpenStreetMap (extrato de Portugal)   |Passadeiras e vias, paragens, semáforos, escolas, lojas e serviços   |Público (ODbL), extrato de 21 nov. 2026|
|CAOP2025 (Direção-Geral do Território)|Limites dos 278 municípios do Continente                             |Público (CC-BY 4.0)                    |
|INE (0008273 e 0012918)               |Estimativas anuais de residentes, por concelho                       |Público (API do INE)                   |
|JRC e Eurostat (Censos 2021)          |Residentes estimados em células de 100 m                             |Público (dados da Comissão Europeia)   |
|Eurostat (road_eqs_carage)            |Ligeiros de passageiros por idade, Portugal, 2013 a 2025             |Público (API do Eurostat)              |



O ZIP que acompanha o relatório reúne o código Python, os extratos públicos e as instruções de execução no ficheiro LEIA-ME.txt. Os totais da ANSR, as regras de ligação e as decisões de validação constam do relatório e dos quadros suplementares.

![Figura 1. Fontes, preparação dos dados e análises de atropelamentos e de lesão grave.](../graficos/png/fig-etapas.png){width=5.8in height=2.05in}



## 2.2 Variáveis e desfechos

Considerámos lesão grave a morte ou o ferimento grave registado a 30 dias (ANSR, s.d.). Para as passadeiras, modelámos a presença de pelo menos um atropelamento e a contagem no período. Para os condutores, a idade do automóvel é a diferença entre o ano do acidente e o da primeira matrícula. O Quadro A3 identifica as variáveis das duas análises.

## 2.3 Qualidade dos registos e das coordenadas





Os totais coincidem com os da ANSR em 11 dos 12 anos. Em 2023, os ficheiros do Continente registam **558 mortos e 2.358 feridos graves**. O relatório a 30 dias da ANSR regista 613 e 2.308, respetivamente (ANSR, 2026, Quadro III.2). A diferença é de menos 55 mortos e mais 50 feridos graves, ou **menos cinco no conjunto**. As análises usam as categorias que constam dos ficheiros.

A localização exigiu duas verificações. Nos registos da GNR de janeiro de 2013 a setembro de 2016, parte das coordenadas foi escrita em graus e minutos num campo destinado a graus decimais. Restituímos o sinal da longitude e comparámos as duas leituras com a localização do concelho e da freguesia registados. O número de pontos que satisfazem o critério de proximidade ao concelho passou de 250.176 para 309.951. Na verificação pelos polígonos da CAOP2025, feita separadamente, 97,5% dos pontos ficaram dentro do concelho registado. De 2010 a 2012, a cobertura continuou baixa. A análise espacial começa por isso em 2013.

Table: Quadro 2. Acidentes com um ponto que satisfaz o critério de proximidade ao concelho, antes e depois da correção. A última coluna usa os limites municipais da CAOP2025.

|Período  |Acidentes|Com ponto, como estão no ficheiro (%)|Com ponto, depois da correção (%)|Pontos dentro do concelho registado (CAOP2025, %)|
|:--------|--------:|------------------------------------:|--------------------------------:|------------------------------------------------:|
|2010-2012|   97.834|                                 25,1|                             32,7|                                             94,8|
|2013-2016|  125.195|                                 50,6|                             91,2|                                             97,4|
|2017-2019|  104.355|                                 87,5|                             88,8|                                             97,6|
|2023-2024|   71.312|                                 99,6|                             99,6|                                             98,8|







Aceitámos datas de primeira matrícula entre 1900 e o ano do acidente. Entre os condutores de ligeiros, 99,4% tinham uma matrícula válida. Para limitar a influência de idades implausíveis, substituímos valores acima de 34,5 anos pelo limite superior de Tukey na análise de associação. Esta regra cria empates nas idades mais altas. Na previsão, calculámos o limite a partir do treino de cada divisão anual. O código NÃO DEFINIDO foi tratado como valor em falta. O Quadro B1 descreve as exclusões e as categorias de informação em falta.



## 2.4 Ligação dos registos ao mapa

Os nós de travessias explicitamente não marcadas foram excluídos. Agrupámos os nós a 5 m ou menos para reduzir a duplicação de passadeiras no mapa. O inventário resultante tinha 114.060 passadeiras. Projetámos as coordenadas para PT-TM06, em metros, e calculámos a distância entre cada acidente e a passadeira, paragem e escola mais próximas. A distância à escola foi medida até ao recinto.

O número de vias e a presença de ilhéu estavam em falta em 62,4% e 80,8% das passadeiras do Continente. Nos modelos, atribuímos uma categoria própria aos atributos omissos. Contámos as lojas e os serviços num raio de 100 m como aproximação à atividade pedonal. A ANSR não regista o número de pessoas que atravessam cada passadeira.

## 2.5 Caracterização inicial



Entre os 65.981 peões registados no Continente nos anos disponíveis, 10,0% morreram ou ficaram feridos com gravidade. A percentagem variou de 6,6% nas crianças até aos 14 anos a 15,2% nos peões com 75 ou mais anos. Nos dias úteis, os picos horários ocorreram de manhã e ao fim da tarde. A idade mediana dos ligeiros de passageiros nos acidentes passou de 10 anos, em 2010, para 15, em 2024.

![Figura 2. Idade dos ligeiros de passageiros envolvidos em acidentes e distribuição horária dos registos de peões atropelados no Continente.](../graficos/png/fig-contexto.png){width=5.8in height=1.95in}



# 3. Atropelamentos e prioridades de inspeção



## 3.1 Concordância entre os registos e o mapa





Para avaliar a ligação ao mapa, usámos os casos em que a polícia registou que o peão atravessava numa passagem sinalizada. Nos registos da PSP, 71,1% desses pontos ficavam a 20 m ou menos de uma passadeira, com uma distância mediana de 9,5 m. Ao deslocar cada ponto 150 m para nordeste, a proporção caiu para 10,7%. Nos registos da GNR, a concordância inicial foi de 46,4%. A distância mede em conjunto a qualidade das coordenadas e a cobertura do mapa. A Figura B2 apresenta a comparação por ação e entidade.



A análise descritiva exigiu 50 peões ou mais registados na passadeira, com pelo menos 70% dos pontos até 20 m de uma travessia cartografada. A regra selecionou 21 concelhos e 38.949 passadeiras. Pode sub-representar meios rurais cobertos pela GNR. Na área analisada, a razão de chances ajustada de lesão grave foi de 0,54 nos registos da PSP face aos da GNR (Quadro B5). A avaliação anual aplica o filtro só até 2019.

## 3.2 Onde se concentram os atropelamentos?







### Portugal, 2023–2024

Contámos uma vez cada acidente com pelo menos um peão registado pela ANSR e agrupámos pelo concelho indicado pela polícia. Esta leitura inclui os 308 concelhos, os 18 distritos do Continente e as duas regiões autónomas. Mantivemos os registos sem coordenadas. A comparação usa as estimativas de população do INE em cada ano. Nos quadros, uma contagem zero significa ausência de ocorrências nos ficheiros usados.

Houve **10.025 acidentes com peões**, ou 44,8 por 100 mil residentes e por ano. Os distritos de Lisboa e Porto tiveram as maiores contagens. Entre os restantes territórios, destacaram-se Madeira e Braga por residente. O quadro de distritos e regiões no Anexo B apresenta ambos os indicadores.

![Figura 3. Contagem e taxa nos 308 concelhos. A escala das contagens é linear até 10 e logarítmica acima desse valor. Os losangos assinalam os 21 concelhos da análise de passadeiras.](../graficos/png/fig-concelhos-portugal.png){width=5.8in height=2.7in}



Lisboa e Porto tiveram as maiores contagens municipais. Concelhos com poucos acidentes podem ficar acima da taxa nacional por terem poucos residentes. A folha **Concelhos** do Excel inclui as contagens, os denominadores e as taxas dos 308 concelhos.

### Passadeiras com ligação ao mapa

Nos 21 concelhos com cobertura cartográfica suficiente, cada acidente foi atribuído à passadeira mais próxima até 20 m. Assim, contamos o acidente uma só vez, ainda que envolva vários peões ou ocorra junto de duas travessias, e incluímos pontos nas imediações da marcação.



Para ter em conta a dimensão dos concelhos, dividimos a contagem pela população média de cada ano. Um concelho com 100 mil residentes médios durante dois anos contribui com 200 mil pessoa-anos.

Em 2023–2024, Lisboa teve 651 casos junto a passadeiras e o Porto teve 296. O Porto fica à frente quando se tem em conta a população. Registou 55,6 acidentes por ano por 100 mil residentes, face a 49,8 em Lisboa. São João da Madeira, com 21 casos, aparece em terceiro lugar por residente.



As taxas por residente ajudam a comparar concelhos de dimensões diferentes. Numa zona onde muitas pessoas vêm trabalhar ou fazer compras, seria preciso contar as travessias para saber qual a probabilidade de um peão sofrer um acidente.

Com um limite de 20 m, encontrámos uma passadeira próxima em 56,3% dos acidentes de 2023–2024. Ao deslocar todos os pontos 150 m, essa proporção caiu para 11,3%. A 100 m, até muitos dos pontos deslocados ficavam perto de uma travessia. É por isso que usámos 20 m. O Quadro B15 compara as distâncias testadas.

Nas 550 passadeiras com três atropelamentos ou mais, concentraram-se 25,6% dos casos atribuídos, apesar de estas representarem só 1,4% do inventário. Se todas tivessem a mesma frequência média, um modelo de Poisson daria cerca de 52 passadeiras com três casos ou mais. Onde passam mais pessoas e veículos, pode haver mais acidentes mesmo com o mesmo risco por travessia.

![Figura 4. Número de atropelamentos por passadeira na área de estudo e referência pela distribuição de Poisson com média comum. Eixo vertical em escala logarítmica.](../graficos/png/fig-concentracao.png){width=5.8in height=2.3in}



## 3.3 Comércio, tipo de via e sinalização



Nas passadeiras com pelo menos 20 lojas ou serviços a 100 m, 32,1% tiveram atropelamentos. Nas passadeiras sem comércio no mesmo raio, foram 6,7%. A atividade pedonal e o tráfego podem contribuir para esta diferença (Miranda-Moreno et al., 2011). Na área estudada faltavam etiquetas para o número de vias em 57,4% das passadeiras, para o ilhéu em 76,2% e para o tipo de travessia em 9,3%.

Comparámos a probabilidade de uma passadeira ter pelo menos um atropelamento e, separadamente, quantos casos se registaram no local. Se a probabilidade de registar um caso for de 20%, por exemplo, as chances são de 1 para 4 (20% a dividir por 80%). A razão de chances compara esse quociente entre dois tipos de passadeira. No Quadro 3 fizemos a comparação tendo em conta o concelho e as restantes características observadas.

Table: Quadro 3. Frequência observada de atropelamentos e razões de chances ajustadas por característica e concelho. A referência tem valor 1. O modelo tem categorias próprias para atributos em falta e para passadeiras sem via automóvel.

|Variável                             |Passadeiras|% com atropelamentos|Atropelamentos por 100 passadeiras|Razão de chances (IC 95%)|
|:------------------------------------|----------:|-------------------:|---------------------------------:|------------------------:|
|**Semáforo**                         |           |                    |                                  |                         |
|Não                                  |     30.823|                13,2|                              18,7|                        1|
|Sim                                  |      4.504|                27,6|                              43,8|       0,74 (0,67 a 0,81)|
|**Classe da estrada**                |           |                    |                                  |                         |
|Local                                |     23.773|                 9,5|                              12,3|                        1|
|Terciária                            |      6.108|                17,8|                              26,2|       1,99 (1,83 a 2,18)|
|Secundária                           |      5.173|                25,0|                              39,2|       2,90 (2,64 a 3,18)|
|Principal                            |      3.568|                27,6|                              45,5|       3,56 (3,20 a 3,97)|
|**N.º de vias**                      |           |                    |                                  |                         |
|1                                    |      4.360|                14,1|                              19,8|                        1|
|2                                    |     10.943|                19,7|                              30,2|       1,38 (1,24 a 1,54)|
|3 ou mais                            |      1.286|                40,0|                              71,7|       1,99 (1,70 a 2,33)|
|**Paragem a 30 m ou menos**          |           |                    |                                  |                         |
|Não                                  |     32.784|                13,0|                              18,5|                        1|
|Sim                                  |      6.165|                22,8|                              35,4|       1,56 (1,45 a 1,68)|
|**Escola a 100 m ou menos**          |           |                    |                                  |                         |
|Não                                  |     28.488|                13,8|                              20,3|                        1|
|Sim                                  |     10.461|                16,6|                              23,6|       1,17 (1,09 a 1,25)|
|**Ilhéu**                            |           |                    |                                  |                         |
|Não                                  |      8.245|                17,1|                              26,6|                        1|
|Sim                                  |      1.018|                17,7|                              30,4|       0,88 (0,72 a 1,06)|
|**Lojas e serviços a 100 m ou menos**|           |                    |                                  |                         |
|Nenhum                               |     14.057|                 6,7|                               8,6|                        1|
|1 a 4                                |     13.346|                13,8|                              18,8|       2,06 (1,89 a 2,24)|
|5 a 19                               |      8.669|                22,7|                              34,1|       3,69 (3,38 a 4,04)|
|20 ou mais                           |      2.877|                32,1|                              54,5|       5,79 (5,17 a 6,49)|



Pelo menos um atropelamento foi registado em 27,6% das passadeiras com semáforo, face a 13,2% das restantes com tipo identificado. As passadeiras semaforizadas podem concentrar mais travessias e tráfego. Miranda-Moreno et al. (2011) mostram por que é importante medir esses volumes ao comparar cruzamentos. Aqui, o comércio é uma aproximação do movimento pedonal.

Ao comparar locais com oferta comercial semelhante, a razão de chances associada ao semáforo passou de 0,97 para 0,74. O modelo de contagem mostrou um padrão semelhante. Como os boletins e o mapa deixam por medir quantos peões e carros usam cada cruzamento, para avaliar o efeito de um semáforo seria útil acompanhar locais semelhantes antes e depois de o instalar.



Ao excluir o número de vias e o ilhéu, a razão de chances do semáforo passou de 0,74 para 0,82. Para a categoria de maior comércio, passou de 5,79 para 5,69.

## 3.4 Que passadeiras visitar primeiro?





Os quatro locais do quadro abaixo justificam uma inspeção pela recorrência e gravidade registadas. Cada grupo reúne três atropelamentos em 2023–2024, incluindo um com morte ou ferimento grave. A atribuição usa o mapa atual e não demonstra que a mesma passadeira existisse nessa posição à data do acidente. A decisão sobre obras depende de validação histórica e de observação no local. Agrupámos as travessias vizinhas para poder vistoriar um cruzamento numa só visita. Dos 39 grupos com atropelamentos nos dois anos e pelo menos três no total, 32 passaram as verificações de localização do Anexo A.

Table: Quadro 4. Primeiras visitas propostas. Contagens de acidentes por grupo. A coluna Graves inclui mortes e ferimentos graves de peões.

|N.º|Via de referência, em Lisboa|2023|2024|Graves|Passadeiras no mapa atual|
|--:|:---------------------------|---:|---:|-----:|------------------------:|
|  1|Avenida Dom João II         |   1|   2|     1|                        4|
|  2|Rua Morais Soares           |   1|   2|     1|                        4|
|  3|Estrada de Benfica          |   1|   2|     1|                        2|
|  4|Avenida das Forças Armadas  |   2|   1|     1|                        8|



![Figura 5. Quatro locais prioritários em Lisboa, num raio de 100 m. Os símbolos dos acidentes representam células de 25 m e o seu tamanho aumenta com a contagem. Os símbolos vazios marcam casos a mais de 20 m de qualquer passadeira. Rede: OpenStreetMap (ODbL), 29 de novembro de 2026.](../graficos/png/fig-primeiras-visitas.png){width=5.8in height=4.75in}



Na Avenida Dom João II, os três acidentes atribuídos ao grupo ficam a 15 m ou menos das travessias do mapa atual (Quadro B7). O raio de 100 m contém cinco acidentes em 2023–2024; dois ficam a mais de 20 m de qualquer travessia atual e não pertencem aos três atribuídos ao grupo. A vistoria deve examinar ambos os conjuntos. O nó atual de referência desta avenida e o da Estrada de Benfica não têm versão compatível no fim de 2023 nem de 2024. Isso impede validar retrospetivamente a atribuição àquela travessia, mas não prova que não existisse uma passadeira no terreno. Os extratos de janeiro contêm duas travessias até 100 m na Avenida Dom João II e nenhuma no ponto de Benfica. É necessário confirmar a configuração histórica junto do município antes de propor a correção de uma passadeira específica.

Se houver margem para uma segunda ronda, a Rua de São Bento, em Lisboa, e a Rua de Júlio Dinis, no Porto, destacam-se pelo número de ocorrências. Tiveram 8 e 7 atropelamentos, respetivamente, sem casos graves registados nesses grupos. Em Odivelas, Viseu e São João da Madeira, é preciso primeiro confirmar nos boletins os locais dos casos graves.

Ao contar os residentes num raio de 500 m, destacam-se por taxa a Alameda Professor Hernâni Monteiro, no Porto, e a Rua da Figueira da Foz, em Coimbra. A lista por população, as moradas com ligação ao mapa e a comparação entre raios estão no Anexo B.



## 3.5 O que muda quando se usa um modelo?

Se um município puder fazer apenas 20 visitas, interessa saber quantos acidentes ficariam dentro da lista. Usámos os registos até 2019 para definir os concelhos da avaliação e, depois de comparar os métodos em 2023, reservámos 2024 para o teste.

A referência mais simples ordena os locais pela contagem de 2013 a 2019. O Bayes empírico ajusta essa contagem com a frequência esperada em locais semelhantes, o que dá mais estabilidade onde há poucos casos. O modelo de árvores HGB, escolhido em 2023, usa só características do mapa, como o comércio e o tipo de via. Assim, podemos ver quanto se ganha quando falta um historial local.

Das 916 ocorrências de 2024, as primeiras 20 visitas teriam abrangido 17 com o histórico simples, 19 com o Bayes empírico e 16 com o HGB. A diferença entre o HGB e o Bayes foi de menos três, com um intervalo de 95% de menos 11 a 5 acidentes. Com qualquer uma das três listas, ficaria de fora quase toda a sinistralidade grave. O HGB apanharia um dos 78 casos graves e as duas referências ficariam a zero. Este resultado explica por que a lista de visitas da Secção 3.4 começa pelos casos graves recentes.

![Figura 6. Acidentes abrangidos em 2024 à medida que cresce o número de visitas. Para a contagem histórica, estão marcados os três orçamentos publicados.](../graficos/png/fig-ganhos.png){width=5.8in height=2.3in}



A avaliação foi retrospetiva, com cartografia consultada em 2026. A comparação por passadeira isolada e os restantes orçamentos podem ser consultados no Excel.



Com o mapa de janeiro de 2024, as primeiras 20 visitas abrangeram 17,0 acidentes pelo Bayes empírico, 17,0 pelo HGB e 14,8 pela contagem histórica. A cobertura e o universo de locais dependem da data do mapa, pelo que a comparação entre modelos usa sempre a mesma cartografia.

## 3.6 Paragens e escolas



23,8% dos peões atropelados estavam a 30 m ou menos de uma paragem. O Quadro B2 lista os locais após agrupar os nós da mesma paragem.

Entre os peões atropelados até 100 m de uma escola, 11,6% tinham até 14 anos, face a 8,2% entre os que estavam mais longe. Nos horários de entrada e saída em dias úteis ocorreram 62,4% dos casos com crianças perto de escolas e 45,9% dos casos afastados. A comparação inclui as férias e o horário indica uma oportunidade para observar os percursos pedonais.

As 498 crianças atropeladas perto de escolas repartem-se por 371 recintos. O Quadro B3 permite orientar a observação dos percursos.

## 3.7 Onde os atropelamentos se espalham pela rua



O DBSCAN agrupou atropelamentos próximos com um raio de 30 m e um mínimo de quatro ocorrências (Ester et al., 1996). A maior concentração fica na **Avenida 24 de Julho, em Lisboa**, com 43 acidentes, dos quais 24 a 20 m ou menos de uma passadeira. A travessia mais bem colocada nessa zona ficou no lugar 79 da lista por passadeira. Este é um caso em que a leitura por zona identifica um problema disperso por vários pontos. O Quadro B4 e a Figura B1 mostram os agrupamentos.

A Avenida 24 de Julho é um exemplo em que faz sentido vistoriar um troço inteiro. A contagem por passadeira divide a concentração por vários pontos, ao passo que a equipa pode observar, numa só vistoria, os percursos ao longo da avenida.

## 3.8 Gravidade e sensibilidade das estimativas





A lesão grave foi mais frequente entre os peões mais velhos e nos acidentes à noite em ruas sem iluminação. Também foi mais comum nas vias com limite acima de 50 km/h. Esse valor descreve a via em que ocorreu o acidente. Para relacionar a lesão com o embate, seria preciso saber a velocidade a que o veículo atingiu o peão (Quadro B5).

Quando várias passadeiras partilham o trânsito da mesma avenida, tratá-las como casos independentes dá uma ideia demasiado precisa. Repetimos o cálculo das margens de erro agrupando locais próximos em quadrículas de 1 km. Também repetimos a ligação com outras distâncias e com a exigência de correspondência no nome da rua. O padrão de concentração manteve-se.

Várias passadeiras do mesmo cruzamento podem partilhar a sinalização, o tráfego e os percursos dos peões. Ao agrupá-las até 20 m, a razão de chances associada ao semáforo passou para 0,81 (IC 95% 0,70 a 0,94). A 30 m, foi 0,86 (IC 95% 0,74 a 1,01). O segundo intervalo inclui 1. A associação é sensível à unidade de análise, e a vistoria deve considerar o cruzamento inteiro.

## 3.9 Cartografia histórica, rede viária e condições da envolvente



**Estado do mapa.** Repetimos a ligação a 20 m a nós de travessia no Continente com os mesmos filtros de marcação nos extratos de janeiro de 2014, 2015, 2016, 2017, 2018, 2019, 2023 e 2024. Nos mesmos pontos de 2024, o mapa anual colocou 1.560 de 4.884 acidentes junto a uma travessia. O mapa atual colocou 2.043. Em 519 casos a classificação mudou, contando os dois sentidos. Nos extratos de janeiro de 2023 e 2024, três dos quatro locais prioritários tinham travessias cartografadas a 100 m. Nenhuma travessia cumpriu os critérios cartográficos nessa envolvente da Estrada de Benfica. A edição no OSM data o registo cartográfico. A verificação física e as mudanças ocorridas dentro de cada ano exigem outras fontes.

**Concentração ao longo da rede.** Para evitar ligar ruas próximas sem ligação viária, projetámos os pontos de 2024 até 20 m à rede OSM de janeiro, conservando a conectividade dos nós. O núcleo triangular distribui cada acidente por 75, 150 ou 300 m de percurso, em passos de cerca de 35 m (cf. Okabe et al., 2009). Com 150 m, o troço de maior densidade ficou em Rua José Estevão em Lisboa e em Ponte Dom Luís I (tabuleiro inferior) no Porto. Num teste de Moran em células de 200 m, com 999 simulações proporcionais ao comprimento de via, I foi 0,176 em Lisboa e 0,199 no Porto (p = 0,001 e 0,001). O teste verifica concentração além da extensão da rede. O pico no tabuleiro inferior da Ponte Luís I diz respeito a concentrações em 2024 e depende da largura do núcleo. A lista de vistorias usa dois anos, a gravidade e a associação à passadeira. A intensidade em rede também depende dos volumes e da precisão dos pontos.

![Figura 7. Densidade de acidentes com peões em 2024 ao longo da rede, com largura de núcleo de 150 m. Classes comuns de um acidente por km; o extremo superior inclui densidades iguais ou superiores a cinco.](../graficos/png/fig-rede-viaria.png){width=7.4in height=3.65in}



**Transportes, chuva e sol.** Num dia útil de 2024, a STCP (Município do Porto, 2024) programou 1.225 viagens distintas com pelo menos uma paragem a 100 m da Rua de Júlio Dinis. Na Avenida Dom João II, a Carris programou 102 a 100 m e 1.944 a 250 m num dia útil de 2026. A Carris Metropolitana acrescentou oferta no raio mais largo (Carris, s.d.; Carris Metropolitana, s.d.). A distância e o ano do horário mudam a leitura. Estes números medem oferta programada. Faltaram embarques e contagens de peões. A oferta de 2026 ficou fora do modelo de acidentes de 2024.

Cruzámos os quatro locais com os contadores públicos de Lisboa em 2023. O mais próximo das Forças Armadas fica a 461 m, na mesma avenida, e mediu uma média de 31.924 veículos por dia nos 61 dias com 24 horas de observação. Nos outros locais, o contador com dias completos mais próximo ficava noutra via e a mais de 1 km. Mesmo nas Forças Armadas, o volume entre cruzamentos pode mudar. A informação disponível não permite calcular uma taxa por veículo nos quatro locais nem um TMDA representativo do ano inteiro.

Em Lisboa e no Porto, usando a precipitação diária de uma reanálise meteorológica, a razão ajustada de contagens entre dias com pelo menos 1 mm e os restantes foi 1,02 (IC 95% 0,87–1,19). Ajustámos por cidade, mês e dia da semana. A série pública do IPMA consultada não cobria essas datas. Na análise por hora, juntámos os acidentes à precipitação estimada na mesma janela, com ajuste adicional pela hora do dia. A razão de contagens para pelo menos 0,1 mm foi 1,09 (IC 95% 0,89–1,33). A grelha meteorológica aproxima a chuva no concelho, com variações possíveis entre ruas. Entre os pontos ligados a um troço e com hora válida, apenas 7 de 102 casos das 8 h e das 18 h tinham sol de baixa altura (0°–10°) alinhado com o eixo (±20°). Desconhecemos o sentido efetivo do veículo, as sombras e a nebulosidade no local. O alinhamento descreve uma possibilidade de encandeamento.

**Idade dos residentes.** Em Sintra, cruzámos os pontos de 2023–2024 com as subsecções estatísticas dos Censos (INE, 2021). Abrangeram-se 375 de 376 acidentes com ponto válido. A frequência por 10 mil residentes foi de 4,9 nas subsecções com até 15% de residentes de 65 ou mais anos e de 15,3 naquelas acima de 25%. A idade dos moradores caracteriza o local. A idade de quem atravessa e os seus percursos continuam por medir.

**Primeiras vistorias.** Comparámos imagens da DGT de 2015, 2018 e 2023 (Direção-Geral do Território, s.d.). Na Avenida Dom João II, a estrutura elevada cobre parte da área a confirmar. Na Rua Morais Soares, os veículos junto aos braços do cruzamento tornam pertinente medir a distância de visibilidade a partir da travessia. Em Benfica vêem-se marcações nos dois braços da via lateral em 2018 e 2023. Nas Forças Armadas, a marcação da caixa do cruzamento é visível nessas duas datas. As imagens aéreas permitem verificar a configuração da envolvente e orientar as visitas. A iluminação noturna, a legalidade do estacionamento e o estado atual das marcas exigem observação ao nível da rua.

# 4. Idade do automóvel e lesão grave do condutor



## 4.1 Parque automóvel e acidentes



Nos anos comuns às duas fontes, a classe mais antiga abrangia 19,2% do parque, 20,7% dos carros envolvidos em acidentes com vítimas e 34,6% dos condutores com lesão grave. O Eurostat publica a classe «mais de 20 anos» para Portugal. Nos registos da ANSR do Continente, as idades são calculadas por ano e a classe inclui os veículos com 20 anos. Os valores descrevem a composição de cada fonte. Faltam os quilómetros percorridos por classe etária.

Para dar escala à diferença, compare-se a composição dos acidentes. Por cada 100 condutores com lesão grave, 34,6 conduziam um carro com 20 ou mais anos, face a 20,7 entre os carros envolvidos em acidentes com vítimas. A diferença é de 13,9 por 100. É uma comparação observada no universo de condutores e veículos registados, com exposição por idade por medir.

## 4.2 Comparação dos condutores da mesma colisão



Selecionámos colisões entre dois automóveis ligeiros sem peões envolvidos, com as duas idades de matrícula válidas e os dois desfechos registados. Excluímos veículos parados ou estacionados porque a situação de impacto difere da de dois carros em circulação. Os pares permitem comparar condutores expostos à mesma estrada, hora e circunstâncias gerais. Para estimar a associação com a idade, a logística condicional usa os pares com carros de idades diferentes em que só um condutor teve lesão grave (Cummings et al., 2003).

Das 79.378 colisões elegíveis, 1.885 tinham carros de idades diferentes e apenas um dos condutores morreu ou ficou gravemente ferido. Nesses acidentes, o condutor com lesão grave ia no carro mais antigo em 1.383 casos, ou 73,4% (IC 95% 71,3% a 75,4%). O teste binomial bilateral comparou o resultado com 50% (p < 0,001).



Para medir a diferença absoluta incluímos também colisões sem lesão grave e aquelas em que ambos os condutores tiveram lesão grave. Das **75.664 colisões entre carros de idades diferentes**, 1.383 tiveram lesão grave apenas no carro mais antigo, 502 apenas no mais recente e 385 nos dois. A frequência foi **2,34% no carro mais antigo e 1,17% no mais recente**. A diferença foi de 1,16 pontos percentuais (IC 95% 1,05 a 1,28, reamostrando colisões).

A diferença foi de 3,20 pontos percentuais nas 3.875 colisões entre um carro de 20 ou mais anos e outro de até quatro anos. Em 2023–2024, ficou em 1,14 pontos. Entre dois ligeiros de passageiros com ambos os condutores a usar cinto, foi de 1,08 pontos. Considerando só mortes, as frequências foram 0,52% e 0,16%. O Quadro B10 mostra os denominadores e os intervalos. Nos pares com um único caso grave, contámos 881 condutores com lesão grave a mais no carro antigo. A contagem refere-se às colisões estudadas e abrange os anos disponíveis.

![Figura 8. Diferença na percentagem de lesões graves observada na mesma colisão, por distância entre os anos da primeira matrícula. Entre parênteses, o número de pares. Barras com IC de 95% por colisão.](../graficos/png/fig-riscos-em-pares.png){width=5.8in height=2.5in}



## 4.3 A idade do carro dentro da mesma colisão



Os condutores de carros de idades diferentes também têm perfis diferentes. Nos automóveis com 20 ou mais anos, 21,7% dos condutores tinham pelo menos 65 anos. Nos carros com menos de cinco anos, a proporção era 9,2%. Usámos regressão logística condicional, com um estrato por acidente, para ajustar as diferenças observadas entre os dois condutores. O diagnóstico intrapar identificou separação quase completa nas categorias de sexo e grupo etário desconhecidos. Aplicámos a redução de viés de Firth (1993) a todos os ajustes condicionais inferenciais, preservando as covariáveis. Os IC de 95% e testes de Wald são aproximações assintóticas.

Por mais dez anos de idade do carro, o OR passou de 3,10 sem ajuste para 2,97 após ajuste (IC 95% 2,64 a 3,34). No modelo com a infração e a manobra, foi 2,95. Nesse modelo, o OR das condutoras face aos condutores foi 1,31 (IC 95% 1,09 a 1,57, Quadro 5).

Table: Quadro 5. Razões de chances de lesão grave em regressões logísticas condicionais com redução de viés de Firth sobre pares de condutores da mesma colisão. Os modelos 2 e 3 incluem categorias próprias para os atributos desconhecidos.

|Variável                                              |Modelo 1: só a idade do carro|Modelo 2: com o condutor|Modelo 3: com o papel no acidente|
|:-----------------------------------------------------|:---------------------------:|:----------------------:|:-------------------------------:|
|Idade do carro (por cada 10 anos)                     |      3,10 (2,76 a 3,47)     |   2,97 (2,64 a 3,34)   |        2,95 (2,62 a 3,32)       |
|Condutora (sexo feminino)                             |                             |   1,29 (1,08 a 1,55)   |        1,31 (1,09 a 1,57)       |
|Condutor com menos de 25 anos                         |                             |   0,91 (0,72 a 1,14)   |        0,88 (0,70 a 1,11)       |
|Condutor com 65 ou mais anos                          |                             |   2,23 (1,76 a 2,82)   |        2,16 (1,70 a 2,74)       |
|Sem cinto de segurança                                |                             |  7,80 (2,83 a 21,53)   |       6,68 (2,44 a 18,34)       |
|Ligeiro de passageiros (e não de mercadorias ou outro)|                             |   1,73 (1,42 a 2,10)   |        1,72 (1,41 a 2,09)       |
|Infração registada pela polícia                       |                             |                        |        1,64 (1,31 a 2,05)       |
|Estava a mudar de direção                             |                             |                        |        1,01 (0,75 a 1,37)       |



A lesão grave foi cerca de duas vezes mais frequente no carro mais antigo do que no mais recente (2,34% contra 1,17%). A razão de riscos de 1,99 inclui as 385 colisões em que ambos sofreram lesão grave. O modelo usa as colisões com um só caso grave e tem em conta as diferenças de perfil entre condutores. Nesse ajuste, as chances aumentaram por um fator de 2,97 a cada dez anos de idade do carro. A figura compara também os escalões, incluindo o valor de 9,32 para carros com 20 ou mais anos, face aos de até quatro. A frequência divide os casos pelo total de condutores. As chances dividem os casos pelos condutores que escaparam à lesão grave (Cummings, McKnight e Greenland, 2003).

![Figura 9. Comparação dentro da mesma colisão. À esquerda, percentagem de casos no carro mais antigo entre colisões com um único condutor com lesão grave. À direita, razões de chances ajustadas, tomando como referência os carros de 0 a 4 anos. Intervalos de confiança de 95%.](../graficos/png/fig-pares.png){width=5.8in height=2.35in}



Nos 171 pares de 2024 com um único caso grave, o modelo com idade identificou o condutor mais atingido em 73,1% dos casos. Sem a idade, acertou em 60,8%. O Excel guarda os testes usados para decidir como representar a idade no modelo.

## 4.4 Sensibilidade e limites da comparação



Nos pares com condutores do mesmo sexo e escalão etário, a razão de chances por dez anos foi de 2,58, com um intervalo de confiança mais largo. O teste de interação entre a idade e o período deu p = 0,01. O Quadro B6 apresenta as análises de sensibilidade.

Ao usar as idades originais nos mesmos pares e com o mesmo ajuste, o OR por década passou de 2,97 para 2,94. O Quadro B21 apresenta os três cenários.

A idade do veículo e a intensidade do embate podem influenciar a ocorrência de vítimas. Restringir a análise aos acidentes com vítimas condiciona a amostra nesse ponto e pode associar a idade à intensidade do embate. As setas representam hipóteses. A estimativa refere-se aos acidentes observados.

![Figura 10. Possível viés de seleção de acidentes com vítimas.](../graficos/png/fig-dag-selecao.png){width=5.8in height=1.65in}



## 4.5 Colisões sem vítimas e coortes de primeira matrícula

Table: Quadro 6. Análise de sensibilidade. Colisões hipotéticas adicionais com ambos os condutores ilesos.

|Pares acrescentados|Antigo (%)|Recente (%)|Diferença (p.p.)|
|------------------:|---------:|----------:|---------------:|
|                  0|      2,34|       1,17|            1,16|
|             37.832|      1,56|       0,78|            0,78|
|             75.664|      1,17|       0,59|            0,58|
|            151.328|      0,78|       0,39|            0,39|
|            302.656|      0,47|       0,23|            0,23|



Os cenários acrescentam acidentes que a base deixaria de fora. Se um número igual ao de pares observados tivesse ambos os condutores ilesos, as frequências baixariam de 2,34% e 1,17% para 1,17% e 0,59%. A razão de riscos ficaria em 1,99 e a comparação condicional manter-se-ia, porque os pares acrescentados têm o mesmo desfecho nos dois carros. As frequências simuladas dependem do denominador escolhido. O exercício deixa em aberto outros mecanismos de seleção, como diferenças na comunicação de acidentes leves.

O Regulamento (CE) n.º 661/2009 introduziu o controlo eletrónico de estabilidade em novembro de 2011 para novos tipos de ligeiros e em novembro de 2014 para as novas matrículas abrangidas. Testámos se duas categorias de primeira matrícula (2011–2014 e desde 2015) acrescentavam informação à idade contínua, com o mesmo ajuste e os mesmos pares (teste conjunto de Wald, p = 0,004). O contraste sugere diferenças entre coortes, sem identificar o efeito causal do equipamento. O ano da matrícula indica a época do veículo de forma aproximada. A base não identifica o equipamento instalado nem a data de homologação. Para 213 pares discordantes de ligeiros de passageiros, ambos com matrículas entre 2002 e 2018, juntámos a massa média da frota nova em Portugal no ano da primeira matrícula (Agência Europeia do Ambiente, 2018, 2020). No mesmo subconjunto, a razão de chances da idade passou de 1,94 para 1,56 (IC 95% 0,83–2,96) com essa variável. A média nacional distingue coortes de matrícula. Para separar a proteção oferecida ao condutor da força transmitida ao outro carro, seriam necessárias as massas individuais.

O índice de poder de compra do INE de 2021 ficou disponível para 1.877 pares discordantes. Como o concelho é o mesmo para os dois condutores, testámos se a associação com a idade variava com o índice (p = 0,492). O local do acidente caracteriza o contexto, com alcance limitado para estudar rendimento, manutenção ou local de residência de cada condutor.

## 4.6 A idade do automóvel e a gravidade da lesão do peão

Table: Quadro 7. Lesão grave ou morte do peão por idade do ligeiro de passageiros registado.

|Idade do carro (anos)| Peões|Graves|Graves (%)|
|:--------------------|-----:|-----:|---------:|
|0 a 4                | 6.279|   492|      7,84|
|5 a 9                | 8.389|   694|      8,27|
|10 a 19              |17.965| 1.652|      9,20|
|20 ou mais           | 6.463|   634|      9,81|



Ligámos os peões aos boletins de atropelamento de peões pelo identificador do acidente e conservámos aqueles com um único registo de veículo. Nos boletins de 2024, o campo independente de número de veículos confirmou um único veículo em 3.821 de 4.026 acidentes candidatos. Excluímos os casos discordantes. Nos outros anos, a ligação apoia-se na existência de um único registo. O modelo principal abrange 39.096 peões, em atropelamentos com ligeiros de passageiros de matrícula válida.

A regressão logística ajusta por idade e sexo do peão, indicação de travessia na passadeira, limite da via, luz, chuva registada, meio, distrito e ano. Os erros-padrão são agrupados por acidente. Nos recortes de 2023–2024 e 2024, a separação impedia a estimação convencional de todos os coeficientes; conservámos as covariáveis com redução de viés de Firth e IC de Wald aproximados, usando uma covariância sandwich do score ajustado por acidente. Por década adicional do automóvel, a razão de chances foi 1,08 (IC 95% 1,03–1,14). Na mesma composição de casos, o modelo estima mais 0,58 pontos percentuais de lesões graves entre um carro de 5 e um de 15 anos (IC 95% 0,20–0,96). Em 2023–2024, o intervalo alargou-se (0,97–1,21). Limitando aos boletins de 2024, o intervalo foi de 0,97 a 1,31. O resultado mede a gravidade entre peões registados, condicionada à ocorrência do atropelamento. O boletim não mede a altura da frente do veículo, a velocidade de impacto ou a atuação de travagem autónoma.

# 5. Conclusões

## 5.1 Onde se concentram os atropelamentos e que passadeiras corrigir primeiro?

Os distritos de Lisboa e Porto tiveram mais acidentes com peões. Em relação à população, a Madeira e Braga também se destacaram. Nos 21 concelhos em que foi possível ligar acidentes a passadeiras, Lisboa teve mais casos do que o Porto em 2023–2024, embora o Porto tenha registado mais casos por residente. São João da Madeira, com 21 casos, passou do 17.º lugar por contagem para o terceiro por residente.

A Avenida Dom João II, a Rua Morais Soares, a Estrada de Benfica e a Avenida das Forças Armadas justificam inspeção, pois os grupos definidos no mapa atual têm ocorrências nos dois anos recentes e um caso grave cada. Na Avenida Dom João II e no ponto de Benfica, a prioridade é confirmar a localização histórica: o nó de referência atual não é compatível nos finais de 2023 e 2024. A evidência disponível não permite selecionar já uma passadeira concreta para obras nem atribuir os acidentes a um defeito da infraestrutura. Se houver recursos para voltar ao terreno, a Rua de São Bento e a Rua de Júlio Dinis vêm a seguir pela frequência. Nos locais com um caso grave e coordenadas incertas, o trabalho começa por confirmar o boletim.

Antes de decidir obras, as equipas podem observar quem atravessa e em que horários. Na Avenida Dom João II, interessa observar os percursos dentro do raio de 100 m, distinguindo os acidentes atribuídos ao grupo dos restantes. Na Estrada de Benfica, importa seguir o trajeto entre a escola e as paragens. Na Rua Morais Soares, medir a visibilidade com veículos estacionados. Nas Forças Armadas, registar a distância e os tempos de atravessamento. Em cada local, contar peões e veículos por sentido, incluindo os períodos das 8 h e das 18 h, e repetir em condições de luz distintas. Atualizar a lista com os registos mais recentes antes de cada ronda.

## 5.2 Um carro mais velho protege pior o condutor?

Entre as 75.664 colisões com carros de idades diferentes, a lesão grave atingiu 2,34% dos condutores no carro mais antigo e 1,17% no mais recente. Essa diferença é relevante para avaliar a segurança da frota. Os dados juntam, contudo, carros de épocas diferentes e impactos de força desigual, por isso não permitem dizer quanto se deve ao desgaste ao longo dos anos.

O valor por década na logística condicional representa a comparação dos dois condutores dado um único caso grave. Para avaliar o tamanho da diferença, interessam também as frequências absolutas e os 385 pares com dois casos graves. A simulação mostra quanto as frequências descem se houver mais colisões sem vítimas.

Entre os peões, a associação ajustada foi pequena. O intervalo de 2023–2024 inclui a unidade. Evitar atropelamentos e reduzir a gravidade quando ocorrem são efeitos diferentes. Para separar idade, construção e equipamento dos automóveis, o próximo estudo precisaria de registar modelo, massa e altura da frente do veículo, direção e força do impacto e velocidade. A comparação de condutores beneficiaria ainda de dados sobre colisões sem vítimas e de um identificador do veículo no registo do peão.

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# Referências

Geofabrik (s.d.). *Arquivos históricos OpenStreetMap de Portugal*, extrações de janeiro. [Dados](https://download.geofabrik.de/europe/portugal.html)

Direção-Geral do Território (s.d.). *Ortofotos digitais de Portugal Continental*. [Coleções](https://www.dgterritorio.gov.pt/atividades/cartografia/cartografia-topografica/ortofotos/ortofotos-digitais) e [OrtoSat 2023](https://gisimage.cm-lisboa.pt/arcgis/rest/services/OrtoSat_2023_DGT/MapServer)

Høye, A. (2019). Vehicle registration year, age, and weight – Untangling the effects on crash risk. *Accident Analysis & Prevention*, 123, 1–11. [DOI](https://doi.org/10.1016/j.aap.2018.11.002)

Monfort, S. S., e Mueller, B. C. (2025). A modern injury risk curve for pedestrian injury in the United States: The combined effects of impact speed and vehicle front-end height. [Estudo do IIHS](https://www.iihs.org/topics/bibliography/ref/2322)

Knoblauch, R. L., Pietrucha, M. T., e Nitzburg, M. (1996). Field studies of pedestrian walking speed and start-up time. *Transportation Research Record*, 1538, 27–38. [DOI](https://doi.org/10.1177/0361198196153800104)

Okabe, A., Satoh, T., e Sugihara, K. (2009). A kernel density estimation method for networks, its computational method and a GIS-based tool. *International Journal of Geographical Information Science*, 23(1), 7–32. [DOI](https://doi.org/10.1080/13658810802475491)

Agência Europeia do Ambiente (2018, 2020). *Monitoring CO₂ emissions from passenger cars and vans*, relatórios sobre 2016 e 2018. [Quadro A1.2](https://www.eea.europa.eu/en/analysis/publications/co2-emissions-new-cars-and-vans-2016) e [Quadro A3.2](https://www.eea.europa.eu/en/analysis/publications/co2-emissions-from-cars-and-vans-2018/)

União Europeia (2009). *Regulamento (CE) n.º 661/2009*, artigo 13.º. [EUR-Lex](https://eur-lex.europa.eu/legal-content/PT/TXT/?uri=CELEX%3A32009R0661)

Instituto Nacional de Estatística (dados de 2021). *Poder de compra per capita*, indicador 0008614. [Série](https://www.ine.pt/xurl/indx/0008614/PT)

Instituto Nacional de Estatística (2021). *Base Geográfica de Referenciação da Informação dos Censos 2021*. [Dados INE](https://mapas.ine.pt/download/index2021.phtml) e [subsecções de Sintra](https://sig.cm-sintra.pt/arcgis/rest/services/PortalInternet/Censos2021/MapServer/0)

Open-Meteo (s.d.). *Historical Weather API*, precipitação diária de 2024. [Método e fontes](https://open-meteo.com/en/docs/historical-weather-api)

Município do Porto (2024). *Horários, paragens e rotas STCP*, ficheiro de agosto de 2024. [Dados](https://dadosabertos.cm-porto.pt/dataset/horarios-paragens-e-rotas-stcp)

Município de Lisboa (2024). *Monitorização de parâmetros ambientais, arquivo de tráfego de julho de 2021 a janeiro de 2024*. [Dados e método](https://dados.cm-lisboa.pt/dataset/monitorizacao-de-parametros-ambientais-da-cidade-de-lisboa-historico-15-07-2021-a-15-01-2024)

Carris (s.d.). *Dados abertos e GTFS*. [Dados](https://www.carris.pt/viaje/horarios-e-carreiras/)

Carris Metropolitana (s.d.). *Dados de horários e paragens*. [Dados](https://www.carrismetropolitana.pt/open-data)

ANSR, Autoridade Nacional de Segurança Rodoviária (2026). *Relatório anual de sinistralidade a 30 dias, fiscalização e contraordenações rodoviárias 2024*. ANSR. [Consultar fonte](https://observatorioansr.pt/wp-content/uploads/2026/04/Relatorio-Anual-de-Sinistralidade-a-30-dias-fiscalizacao-e-contraordenacoes-rodoviarias-2024.pdf)

ANSR, Autoridade Nacional de Segurança Rodoviária (s.d.). *Manual de preenchimento: Boletim Estatístico de Acidentes de Viação*. ANSR.

Chen, T., e Guestrin, C. (2016). XGBoost: A scalable tree boosting system. *Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining*, 785-794. [Artigo](https://www.kdd.org/kdd2016/papers/files/rfp0697-chenAemb.pdf)

Firth, D. (1993). Bias reduction of maximum likelihood estimates. *Biometrika*, 80(1), 27–38. [DOI](https://doi.org/10.1093/biomet/80.1.27)

Cummings, P., McKnight, B., e Greenland, S. (2003). Matched cohort methods for injury research. *Epidemiologic Reviews*, 25(1), 43-50. [DOI](https://doi.org/10.1093/epirev/mxg002)

Cummings, P., McKnight, B., e Weiss, N. S. (2003). Matched-pair cohort methods in traffic crash research. *Accident Analysis & Prevention*, 35(1), 131-141.

DGT, Direção-Geral do Território (2025). *CAOP2025 Municípios: Carta Administrativa Oficial de Portugal, Continente, 2025*. Consultado a 22 de novembro de 2026 em [Consultar fonte](https://ogcapi.dgterritorio.gov.pt/collections/municipios)

Ester, M., Kriegel, H.-P., Sander, J., e Xu, X. (1996). A density-based algorithm for discovering clusters in large spatial databases with noise. Em *Proceedings of the Second International Conference on Knowledge Discovery and Data Mining (KDD-96)* (pp. 226-231). AAAI Press.

Eurostat (2026). *Passenger cars by age* (road_eqs_carage), dados atualizados a 6 de outubro de 2026. [Consultar fonte](https://ec.europa.eu/eurostat/databrowser/view/road_eqs_carage/default/table)

Governo de Portugal (2026, 5 de junho). *Governo aprova Estratégia Nacional de Segurança Rodoviária*. [Consultar fonte](https://portugal.gov.pt/pt/gc25/comunicacao/noticias/governo-aprova-estrategia-nacional-de-seguranca-rodoviaria)



Hauer, E., Harwood, D. W., Council, F. M., e Griffith, M. S. (2002). Estimating safety by the empirical Bayes method: a tutorial. *Transportation Research Record*, 1784, 126-131.

Instituto Nacional de Estatística (2026). *Estimativas anuais da população residente por local de residência, sexo e grupo etário*. [Série NUTS 2013, 0008273](https://www.ine.pt/xurl/indx/0008273/PT) e [série NUTS 2024, 0012918](https://www.ine.pt/xurl/indx/0012918/PT). Extração de 29 de novembro de 2026.



Miranda-Moreno, L., Morency, P., e El-Geneidy, A. (2011). The link between built environment, pedestrian activity and pedestrian-vehicle collision occurrence at signalized intersections. *Accident Analysis & Prevention*, 43(5), 1624-1634.

OpenStreetMap contributors (2026). *Extrato de Portugal do OpenStreetMap*, de 21 de novembro de 2026, distribuído pelo OpenStreetMap France. Licença ODbL. [Consultar fonte](https://download.openstreetmap.fr/extracts/europe/portugal.osm.pbf)

OpenStreetMap contributors (2026). *Consulta de nós de travessia e do respetivo histórico*, 30 de novembro de 2026. Licença ODbL. [Documentação da API](https://wiki.openstreetmap.org/wiki/API_v0.6)

Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., Blondel, M., Prettenhofer, P., Weiss, R., Dubourg, V., Vanderplas, J., Passos, A., Cournapeau, D., Brucher, M., Perrot, M., e Duchesnay, É. (2011). Scikit-learn: machine learning in Python. *Journal of Machine Learning Research*, 12, 2825-2830.

Pigaiani, C., Freire, S., e Batista, F. (2024, rev. 2026). *JRC-ESTAT Census Population Grid 2021*, revisão de julho de 2026, grelha de 100 m. Comissão Europeia, Joint Research Centre e Eurostat. [Dados e método](https://doi.org/10.2905/98336641-fd1c-4992-8c7b-c470dd5eb81e).

Prokhorenkova, L., Gusev, G., Vorobev, A., Dorogush, A. V., e Gulin, A. (2018). CatBoost: Unbiased boosting with categorical features. *Advances in Neural Information Processing Systems*, 31. [Versão dos autores](https://arxiv.org/abs/1706.09516)

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# Anexo A. Critérios de análise

Table: Quadro A1. Critérios de preparação e avaliação.

|Etapa                     |Regra aplicada                                                                                                                                                                                                    |
|:-------------------------|:-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
|Correção de coordenadas   |Leituras em graus decimais e em graus e minutos. A leitura selecionada é a mais compatível com o concelho e, em caso de dúvida, com a freguesia. A referência usa coordenadas de 2023 e 2024.                     |
|Atribuição a passadeiras  |Acidente contado uma vez e atribuído à passadeira mais próxima até 20 m. Testes a 10, 20, 50 e 100 m e 1 km. No controlo, deslocámos o ponto 150 m. A concordância compara o nome da rua do mapa com o do boletim.|
|Área de estudo e avaliação|Pelo menos 50 casos registados na passadeira e concordância de 70% dentro dos 20 m. Repetição descritiva com 60%. A avaliação anual fixa a área apenas com registos até 2019.                                     |
|Comparação territorial    |Acidentes com peões por concelho registado, mesmo sem coordenadas. As taxas dividem as contagens pela soma das populações médias anuais. Os distritos e as regiões usam os totais dos seus concelhos.             |
|População na envolvente   |Células censitárias de 100 m, ponderadas pela área dentro do raio e do mesmo concelho. Testes a 10, 20, 50, 100, 500 e 1.000 m. A ordenação usa os dois últimos.                                                  |
|Dependência espacial      |Erros-padrão agrupados por quadrícula de 1 km. Cruzamentos formados por encadeamento de passadeiras a 20 m e, na análise de sensibilidade, a 30 m.                                                                |
|Idade do carro            |Aceitámos matrículas entre 1900 e o ano do acidente. Aplicámos winsorização superior pelo limite de Tukey às idades altas e recalculámos o limite em cada treino.                                                 |
|Pares de condutores       |Dois ligeiros, com as duas idades e os dois desfechos registados. O ajuste condicional compara os pares com um caso grave.                                                                                        |
|Avaliação anual           |Escolha pelos resultados de 2023 e teste em 2024, com reajuste nos anos disponíveis até 2023. O acidente é a unidade de separação e de reamostragem na tarefa de lesão grave.                                     |
|Primeiras visitas         |Pelo menos três casos, com ocorrências nos dois anos e três coordenadas distintas ao metro. Dois casos até 15 m e metade das ruas concordantes, com um mínimo de duas.                                            |
|Critérios de seleção      |Por grupo, cobertura das 20 primeiras visitas, depois top 50 e AP. Por passadeira, cobertura das primeiras 100 e AP. Na classificação de condutores, AP e orçamento de alerta de 5%.                              |
|Forma da idade nos pares  |Seleção em 2023 pela perda logarítmica. As três formas e as respetivas métricas constam da folha Idade nos pares.                                                                                                 |



## Configurações dos modelos

As implementações de HGB e regressão regularizada usam scikit-learn (Pedregosa et al., 2011); as comparações de modelos incluem CatBoost (Prokhorenkova et al., 2018) e XGBoost (Chen e Guestrin, 2016). Os Quadros A1 e A2 documentam as regras de preparação e as configurações.

No Bayes empírico, a contagem média esperada $\mu$ vem de uma regressão binomial negativa com as características do local e o concelho. A estimativa é $w\mu+(1-w)y$, em que $y$ é a contagem observada e $w=1/(1+\mu/\theta)$, com dispersão $\theta$. A variância é $\mu+\mu^2/\theta$. O excesso subtrai $\mu$ à estimativa. O peso da referência aumenta quando a contagem esperada diminui.

Na logística condicional, o termo comum à colisão cancela-se. O termo $\eta$ é a soma dos produtos de cada coeficiente pela diferença correspondente entre os condutores ou os veículos. Dado um único caso grave, a probabilidade de ocorrer no primeiro condutor é $P_1 = 1/(1+\exp(-\eta))$. A idade entra em décadas. Se $b$ é o coeficiente da idade, $\exp(b)$ é a razão de chances por dez anos. A estimação de Firth maximiza a log-verosimilhança condicional acrescida de metade do logaritmo do determinante da informação de Fisher; esta correção produz estimativas finitas perante a separação observada, desde que a matriz de diferenças tenha posto completo.

Table: Quadro A2. Configuração dos modelos discutidos no corpo. Os restantes ajustes constam do Excel.

|Modelo                            |Tarefa                     |Configuração                                                                                                                                                              |
|:---------------------------------|:--------------------------|:-------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
|Binomial negativa e Bayes empírico|Contagem e ordenação       |Ligação log. Dispersão θ ajustada aos dados. Preditores da travessia e concelho. As referências por contagem usam o acumulado ou a média dos três últimos anos observados.|
|HGB Poisson                       |Contagem                   |200 iterações, taxa 0,05, até 15 folhas, mínimo de 100 amostras por folha, L2 = 10. Variante sem histórico usa apenas atributos cartográficos.                            |
|Logística condicional             |Associação emparelhada     |Um estrato por colisão; Firth em todos os ajustes condicionais inferenciais. IC de Wald aproximados (informação de Fisher). Idade em décadas.                                                                                |
|Logística para a lesão do peão    |Associação e risco absoluto|Ajustamento por idade e sexo do peão, passadeira, limite de velocidade, luz, chuva, meio, distrito e ano. IC agrupados por acidente; Firth com covariância sandwich agrupada em 2023–2024 e 2024.                                                                                                |
|Poisson para dias com chuva       |Contagem diária            |Ajuste por cidade, mês e dia da semana. Erro-padrão robusto.                                                                                                              |




Table: Quadro A3. Variáveis principais e escalas de medida.

|Variável                                |Tipo e escala                                                   |Pergunta|
|:---------------------------------------|:---------------------------------------------------------------|:-------|
|Lesões a 30 dias (condutor, peão)       |Qualitativa ordinal (ileso < ferido leve < ferido grave < morto)|1 e 2   |
|Grupo etário                            |Qualitativa ordinal (17 escalões)                               |1 e 2   |
|Ano da matrícula; idade do carro        |Quantitativa discreta: intervalo (ano); razão (idade em anos)   |2       |
|Ação do peão                            |Qualitativa nominal (12 categorias)                             |1       |
|Sexo; luminosidade; localização         |Qualitativa nominal                                             |1 e 2   |
|Limite geral de velocidade              |Quantitativa discreta, razão (km/h)                             |1 e 2   |
|Latitude e longitude; distâncias        |Quantitativa contínua: intervalo (graus); razão (metros)        |1       |
|Atropelamentos por passadeira           |Quantitativa discreta, razão (contagem)                         |1       |
|Classe da via (OpenStreetMap)           |Qualitativa ordinal (principal > secundária > terciária > local)|1       |
|Lojas e serviços a 100 m (OpenStreetMap)|Quantitativa discreta, razão (contagem; nos modelos, 4 classes) |1       |



```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# Anexo B. Quadros e figuras complementares

Os quadros e figuras deste anexo complementam as análises do corpo do relatório. O Quadro B21 apresenta a análise de sensibilidade à winsorização da idade; o Quadro B1 descreve os valores omissos.

Table: Quadro B21. Sensibilidade do ajuste à winsorização superior da idade, por década.

|Modelo                                  |OR  |IC inf.|IC sup.|Wald z|Valor-p |
|:---------------------------------------|:---|:------|:------|:-----|:-------|
|Com Tukey                               |2,97|2,64   |3,34   |18,00 |2.09e-72|
|Sem Tukey, mesmos pares                 |2,94|2,61   |3,30   |17,92 |8.62e-72|
|Sem Tukey, incluindo empates recuperados|2,94|2,61   |3,30   |17,92 |8.62e-72|



Table: Quadro B1. Proporção de valores omissos nos registos da ANSR e nas etiquetas do OpenStreetMap.

|Variável                                                                                   |  Casos|Omissos (%)|Tratamento                                                                               |
|:------------------------------------------------------------------------------------------|------:|----------:|:----------------------------------------------------------------------------------------|
|Ponto do acidente (acidentes de 2013 a 2024)                                               |300.862|       7,62|O acidente fica fora da pergunta 1                                                       |
|Luminosidade (acidentes)                                                                   |398.696|       0,16|Excluído dos modelos que usam a luminosidade                                             |
|Limite geral de velocidade (acidentes)                                                     |398.696|       0,05|Excluído dos modelos que usam o limite                                                   |
|Sexo (peões)                                                                               | 65.981|       0,02|Fora do modelo da gravidade (Quadro B5)                                                  |
|Grupo etário (peões)                                                                       | 65.981|       0,07|Fora do modelo da gravidade (Quadro B5)                                                  |
|Ação (peões)                                                                               | 65.981|       1,32|Fora do modelo da gravidade (Quadro B5)                                                  |
|Ano da primeira matrícula, em falta ou impossível (condutores de ligeiros)                 |461.087|       0,57|O condutor fica fora da pergunta 2                                                       |
|Lesão (condutores de ligeiros)                                                             |461.087|       0,01|Fora da comparação emparelhada                                                           |
|Sexo (condutores de ligeiros)                                                              |461.087|       1,04|Categoria própria nos pares (Quadro 5).                                                  |
|Grupo etário (condutores de ligeiros)                                                      |461.087|       1,04|Categoria própria nos pares (Quadro 5).                                                  |
|Uso do cinto (condutores de ligeiros)                                                      |461.087|       1,97|Categoria própria nos pares (Quadro 5).                                                  |
|Tipo de ligeiro (condutores de ligeiros)                                                   |461.087|       0,19|Categoria própria nos pares (Quadro 5).                                                  |
|Nome da rua no registo da polícia (atropelamentos junto a passadeiras da área de estudo)   |  8.266|       3,77|Conta como nome diferente na confirmação da lista (secção 3.4)                           |
|N.º de vias da estrada (passadeiras da área de estudo, etiqueta do mapa)                   | 38.949|      57,41|Categoria de informação em falta nos modelos (Quadro 3). Atributo excluído do agrupamento|
|Ilhéu (passadeiras da área de estudo, etiqueta do mapa)                                    | 38.949|      76,22|Categoria de informação em falta nos modelos (Quadro 3). Atributo excluído do agrupamento|
|Tipo de travessia, que diz se há semáforo (passadeiras da área de estudo, etiqueta do mapa)| 38.949|       9,30|Categoria de informação em falta nos modelos (Quadro 3)                                  |













Table: Quadro B2. Paragens com mais atropelamentos até 30 m na área descritiva. Os nós com o mesmo nome e a 100 m ou menos foram associados à mesma paragem.

|N.º|Concelho|Paragem               |Coordenadas       |Pontos de paragem|Atropelamentos|Com lesão grave|
|--:|:-------|:---------------------|:-----------------|----------------:|-------------:|--------------:|
|  1|Lisboa  |Cais do Sodré         |38,70595; −9,14417|               11|            35|              1|
|  2|Lisboa  |Calvário              |38,70472; −9,17716|                5|            19|              1|
|  3|Lisboa  |Sapadores             |38,72171; −9,12923|                7|            18|              0|
|  4|Braga   |Cons Torres Almeida II|41,55192; −8,42797|                1|            15|              2|
|  5|Lisboa  |Praça Paiva Couceiro  |38,73081; −9,12749|                5|            15|              2|
|  6|Lisboa  |Alcântara             |38,70645; −9,17315|                4|            15|              1|



Table: Quadro B3. Escolas com mais crianças atropeladas até 100 m do recinto. A última coluna conta os casos em dias úteis nas horas usuais de entrada e saída.

|N.º|Concelho|Escola (OpenStreetMap)               |Coordenadas        |Crianças atropeladas|Num dia útil, às horas de entrada e saída|
|--:|:-------|:------------------------------------|:------------------|-------------------:|----------------------------------------:|
|  1|Lisboa  |Escola Básica Professor Delfim Santos|38,74907 / −9,18154|                   5|                                        4|
|  2|Lisboa  |Escola Básica Nuno Gonçalves         |38,72674 / −9,12767|                   5|                                        3|
|  3|Lisboa  |Escola Básica Gaivotas               |38,71040 / −9,14518|                   4|                                        3|
|  4|Setúbal |Escola Básica de Azeitão             |38,52338 / −9,02273|                   4|                                        3|
|  5|Odivelas|Escola Básica Carlos Paredes         |38,79944 / −9,16634|                   4|                                        2|
|  6|Odivelas|Externato Primário Rainha Santa      |38,79178 / −9,17504|                   4|                                        2|



Table: Quadro B4. Dez maiores zonas de atropelamentos, agrupadas pelo DBSCAN com raio de 30 m e um mínimo de quatro pontos.

|Zona|Concelho           |Total|Com lesão grave|Passadeiras|Melhor lugar|Rua mais frequente          |
|---:|:------------------|----:|--------------:|----------:|-----------:|:---------------------------|
|   1|Lisboa             |   43|              1|          8|          79|Avenida 24 de Julho         |
|   2|Lisboa             |   28|              0|          3|           1|Rua José Rodrigues Miguéis  |
|   3|Lisboa             |   23|              0|          4|           3|Largo do Rato               |
|   4|São João da Madeira|   20|              3|          4|         242|Rua João de Deus            |
|   5|Lisboa             |   19|              2|          5|          95|Avenida da República        |
|   6|Lisboa             |   19|              1|          5|          23|(sem nome no mapa)          |
|   7|Braga              |   18|              3|          3|          70|(sem nome no mapa)          |
|   8|Lisboa             |   18|              0|          2|           4|Praça Martim Moniz          |
|   9|Odivelas           |   17|              1|          4|          49|Largo António Duarte Sacavém|
|  10|Lisboa             |   17|              1|          2|           2|Avenida do Rio de Janeiro   |



Table: Quadro B5. Razões de chances de lesão grave dos peões atropelados. Referências do modelo: idade de 15 a 64 anos, sexo feminino, peão na passadeira, dia ou crepúsculo, dentro das localidades, limite até 50 km/h, GNR e 2013 a 2019.

|Variável                                 |Razão de chances (IC 95%)|Valor-p|
|:----------------------------------------|------------------------:|------:|
|Peão com 0 a 14 anos                     |       0,72 (0,56 a 0,94)|  0,014|
|Peão com 65 a 74 anos                    |       1,67 (1,41 a 1,97)|< 0,001|
|Peão com 75 ou mais anos                 |       2,21 (1,91 a 2,56)|< 0,001|
|Peão do sexo masculino                   |       1,29 (1,14 a 1,45)|< 0,001|
|Fora da passadeira, a mais de 50 m       |       1,39 (1,12 a 1,72)|  0,003|
|Fora da passadeira, a menos de 50 m      |       1,58 (1,33 a 1,88)|< 0,001|
|Outras ações (no passeio, na berma, etc.)|       1,11 (0,96 a 1,29)|  0,164|
|Noite, com iluminação                    |       1,63 (1,43 a 1,87)|< 0,001|
|Noite, sem iluminação                    |       2,58 (1,88 a 3,55)|< 0,001|
|Fora das localidades                     |       2,09 (1,45 a 3,02)|< 0,001|
|Limite geral acima de 50 km/h            |       2,70 (1,99 a 3,66)|< 0,001|
|Registado pela PSP                       |       0,54 (0,46 a 0,64)|< 0,001|
|Anos de 2023 e 2024                      |       0,95 (0,82 a 1,09)|  0,464|



Table: Quadro B6. Associação entre a idade do carro e a lesão grave em subconjuntos de pares de condutores da mesma colisão.

|Pares usados                                                                    |Pares|Razão de chances por 10 anos (IC 95%)|
|:-------------------------------------------------------------------------------|----:|:-----------------------------------:|
|Todos os pares (modelo 1)                                                       |1.885|          3,10 (2,76 a 3,47)         |
|Só 2010 a 2019                                                                  |1.560|          3,35 (2,93 a 3,83)         |
|Só 2023 e 2024                                                                  |  325|          2,41 (1,95 a 2,98)         |
|Só colisões frontais                                                            |1.040|          3,60 (3,05 a 4,25)         |
|Só colisões laterais                                                            |  529|          2,76 (2,26 a 3,37)         |
|Só colisões traseiras                                                           |  171|          2,08 (1,55 a 2,79)         |
|Só ligeiros de passageiros dos dois lados                                       |1.122|          3,07 (2,66 a 3,56)         |
|Condutores do mesmo sexo e do mesmo grupo de idade (até 24, 25 a 64, 65 ou mais)|  645|          3,02 (2,49 a 3,65)         |
|Condutores do mesmo sexo e do mesmo escalão etário da ANSR                      |  107|          2,58 (1,66 a 4,02)         |
|Os dois condutores com cinto de segurança                                       |1.785|          3,07 (2,73 a 3,44)         |



## Comparações anuais dos modelos

O ano de 2023 serviu para selecionar as listas de passadeiras e 2024 para as testar. O Excel preserva o exercício anterior de classificação de condutores para documentar as alternativas avaliadas. A análise principal da gravidade usa agora as comparações da Secção 4.



## Concelhos, primeiras visitas e verificação cartográfica



Table: Quadro B7. Pontos públicos de referência para inspeção. As distâncias referem-se aos acidentes atribuídos ao grupo no mapa atual, não a todos os acidentes do raio de 100 m. «Rua certa» conta registos compatíveis com um arruamento do grupo.

|N.º|Local                                 |Coordenadas       |2023|2024|Graves|Do grupo, até 15 m|Rua certa|
|--:|:-------------------------------------|:-----------------|---:|---:|-----:|-----------------:|--------:|
|  1|Avenida Dom João II, Lisboa           |38,76774; −9,09771|   1|   2|     1|                 3|      3/3|
|  2|Rua Morais Soares, Lisboa             |38,73340; −9,13322|   1|   2|     1|                 2|      3/3|
|  3|Estrada de Benfica, Lisboa            |38,75027; −9,19625|   1|   2|     1|                 3|      3/3|
|  4|Avenida das Forças Armadas, Lisboa    |38,74798; −9,15012|   2|   1|     1|                 3|      3/3|
|  5|Rua de São Bento, Lisboa              |38,71957; −9,15566|   3|   5|     0|                 8|      6/8|
|  6|Rua de Júlio Dinis, Porto             |41,15572; −8,62750|   2|   5|     0|                 7|      7/7|
|  7|Avenida General Norton de Matos, Tomar|39,60373; −8,40752|   2|   3|     0|                 5|      5/5|
|  8|Avenida Almirante Reis, Lisboa        |38,73132; −9,13438|   3|   2|     0|                 5|      5/5|

Table: Quadro B8. Locais com caso grave e recorrência cuja localização exige confirmação junto dos registos originais.

|Local possível                       |Graves|Pontos|Rua concordante|
|:------------------------------------|-----:|-----:|--------------:|
|Praça Doutor Manuel Arriaga, Odivelas|     1|     2|            2/3|
|Estrada da Circunvalação, Viseu      |     1|     2|            0/3|
|8ª Avenida, São João da Madeira      |     1|     1|            0/3|



Table: Quadro B9. Diferença na cobertura em 2024 entre HGB Poisson sem histórico e Bayes empírico, selecionados dentro de cada família em 2023. IC de 95% por reamostragem de quadrículas de 1 km, com as listas fixas.

|Lugares|Diferença|IC 2,5%|IC 97,5%|
|------:|--------:|------:|-------:|
|     20|       −3|    −11|       5|
|     50|        0|    −19|      20|
|    100|       −3|    −26|      21|



Mapas das primeiras quatro visitas. [1](https://www.openstreetmap.org/node/4090258153), [2](https://www.openstreetmap.org/node/3983351000), [3](https://www.openstreetmap.org/node/12825657064), [4](https://www.openstreetmap.org/node/2521048077)

## Comparações emparelhadas

Table: Quadro B10. Diferenças absolutas de lesão grave dentro da mesma colisão. A linha de mortes exclui feridos graves do desfecho.

|Subconjunto                                  | Pares|Antigo (%)|Recente (%)|Diferença (p.p.)|     IC 95%|
|:--------------------------------------------|-----:|---------:|----------:|---------------:|----------:|
|Idades diferentes                            |75.664|      2,34|       1,17|            1,16|1,05 a 1,28|
|Apenas 2023–2024                             |12.850|      2,36|       1,21|            1,14|0,87 a 1,42|
|Dois ligeiros de passageiros, ambos com cinto|47.487|      2,12|       1,04|            1,08|0,95 a 1,22|
|Carro de 20+ anos e carro de 0–4 anos        | 3.875|      4,05|       0,85|            3,20|2,58 a 3,85|
|Apenas mortes                                |75.664|      0,52|       0,16|            0,37|0,31 a 0,42|
|Colisões frontais                            |17.767|      6,15|       3,18|            2,97|2,62 a 3,33|
|Colisões laterais                            |28.144|      1,53|       0,72|            0,81|0,65 a 0,98|
|Colisões traseiras                           |19.222|      0,65|       0,35|            0,30|0,17 a 0,43|
|Diferença de 1–4 anos                        |24.610|      1,75|       1,36|            0,39|0,22 a 0,56|
|Diferença de 5–9 anos                        |24.126|      2,07|       1,16|            0,91|0,71 a 1,10|
|Diferença de 10–14 anos                      |15.480|      2,63|       1,03|            1,60|1,34 a 1,84|
|Diferença de 15 ou mais anos                 |11.448|      3,76|       0,98|            2,79|2,45 a 3,13|



## Quadros e figuras de apoio

![Figura B1. Zonas de atropelamentos em Lisboa. Os círculos assinalam o centro aproximado dos agrupamentos, com tamanho proporcional à contagem. Os triângulos são as dez passadeiras de Lisboa mais bem classificadas na lista histórica.](../graficos/png/fig-lisboa.png){width=5.8in height=3.5in}



![Figura B2. Proximidade do registo do atropelamento a uma passadeira, antes e depois de deslocar o ponto 150 m.](../graficos/png/fig-validacao.png){width=5.8in height=2.45in}



![Figura B3. Parque automóvel e atropelamentos. A. Classe acima de 20 anos no parque português e classe de 20 ou mais anos nos acidentes do Continente. B. Idades até 60 anos dos ligeiros envolvidos em acidentes. C. Lesão grave por idade entre os peões atropelados no Continente.](../graficos/png/fig-caracterizacao.png){width=5.8in height=3.5in}



Table: Quadro B11. Distribuição dos automóveis ligeiros de passageiros por idade nos anos comuns às duas fontes. Parque registado em Portugal (Eurostat) e acidentes com vítimas no Continente (ANSR).

|Idade do carro (anos)|% no parque (Eurostat)|% dos carros em acidentes|% dos condutores com lesão grave|Lesões graves por 100 condutores|
|:--------------------|---------------------:|------------------------:|-------------------------------:|-------------------------------:|
|Menos de 2           |                   7,8|                      5,2|                             3,6|                             1,3|
|2 a 4                |                  10,5|                      9,5|                             6,1|                             1,2|
|5 a 9                |                  19,6|                     20,1|                            13,8|                             1,3|
|10 a 19              |                  42,9|                     44,5|                            41,8|                             1,8|
|20 ou mais           |                  19,2|                     20,7|                            34,6|                             3,1|



## Contagens e taxas por população residente



Table: Quadro B12. Envolvente de um ponto de referência por concelho. Taxas anuais por 100 mil residentes de 2021. O Excel inclui todos os grupos verificados e os dois raios, com os respetivos denominadores.

|Concelho           |Via de referência              |Tipo        |Casos|Residentes|Taxa 500 m|Taxa 1 km|
|:------------------|:------------------------------|:-----------|----:|---------:|---------:|--------:|
|Alcobaça           |Rua de Leiria                  |Exploratório|    4|     1.810|     110,5|     65,7|
|Braga              |Rua Cidade do Porto            |Exploratório|    8|     6.281|      63,7|     65,0|
|Caldas da Rainha   |Avenida Luís Paiva e Sousa     |Exploratório|    5|     3.370|      74,2|     49,0|
|Cascais            |Avenida da República           |Exploratório|   14|     4.881|     143,4|     48,9|
|Castelo Branco     |Rua António Sérgio             |Exploratório|    5|     4.963|      50,4|     48,1|
|Coimbra            |Rua da Figueira da Foz         |Verificado  |    6|     1.650|     181,8|    165,4|
|Faro               |Via sem nome no mapa           |Exploratório|    2|       129|     776,9|    226,9|
|Leiria             |Largo 5 de outubro de 1910     |Exploratório|    5|     5.675|      44,1|     79,5|
|Lisboa             |Avenida Dom João II            |Verificado  |   18|     3.841|     234,3|     85,4|
|Marinha Grande     |Rua Helder Luciano Roldão      |Exploratório|    1|     2.194|      22,8|     60,7|
|Montijo            |Avenida Maestro Jorge Peixinho |Exploratório|    5|     4.957|      50,4|     29,5|
|Odivelas           |Praça Doutor Manuel Arriaga    |Exploratório|    4|     3.314|      60,3|     28,1|
|Ovar               |Avenida da Régua               |Exploratório|    1|       218|     229,9|     62,9|
|Porto              |Rua de Júlio Dinis             |Verificado  |   29|     4.944|     293,3|    123,4|
|Setúbal            |Avenida Afonso de Albuquerque  |Verificado  |   18|    12.364|      72,8|     55,2|
|São João da Madeira|8ª Avenida                     |Exploratório|    3|     1.900|      79,0|     50,9|
|Tomar              |Avenida General Norton de Matos|Verificado  |   19|     4.611|     206,0|     88,2|
|Valongo            |Rua Dom António Ferreira Gomes |Exploratório|   12|     6.799|      88,2|     48,4|
|Vila Real          |Rua de Augusto César           |Exploratório|    3|     2.755|      54,4|     58,8|
|Vila do Conde      |Rua 5 de Outubro               |Exploratório|   13|     3.682|     176,5|     87,7|
|Viseu              |Estrada da Circunvalação       |Exploratório|   11|     1.919|     286,6|    189,6|



![Figura B4. Área de ligação a passadeiras e concelhos com maior contagem atribuída em 2023–2024.](../graficos/png/fig-area-absoluto.png){width=5.8in height=3.3in}



## Acidentes com peões em todos os distritos e regiões

Table: Quadro B13. Todos os distritos do Continente e as regiões autónomas, 2023–2024. Taxa anual por 100 mil residentes. A coluna Graves conta acidentes com pelo menos um peão morto ou ferido com gravidade.

|Distrito ou região|Concelhos|Em 2023|Em 2024|Total|Graves|Taxa|
|:-----------------|--------:|------:|------:|----:|-----:|---:|
|Aveiro            |       19|    286|    257|  543|    62|36,8|
|Açores            |       19|     75|     82|  157|    33|32,3|
|Beja              |       14|     43|     46|   89|    22|26,5|
|Braga             |       14|    398|    443|  841|   101|47,6|
|Bragança          |       12|     42|     46|   88|    19|35,6|
|Castelo Branco    |       11|     54|     64|  118|    25|31,7|
|Coimbra           |       17|    147|    176|  323|    28|37,4|
|Faro              |       16|    214|    265|  479|    57|42,6|
|Guarda            |       14|     30|     44|   74|    10|26,6|
|Leiria            |       16|    172|    176|  348|    49|34,7|
|Lisboa            |       16|  1.353|  1.396|2.749|   181|53,1|
|Madeira           |       11|    149|    139|  288|    32|55,3|
|Portalegre        |       15|     37|     26|   63|    10|29,1|
|Porto             |       18|  1.045|  1.039|2.084|   120|55,6|
|Santarém          |       21|    126|    146|  272|    48|29,9|
|Setúbal           |       13|    415|    443|  858|    89|44,1|
|Viana do Castelo  |       10|     93|     90|  183|    22|38,0|
|Vila Real         |       14|     69|     79|  148|    19|39,8|
|Viseu             |       24|    122|    121|  243|    33|33,9|
|Évora             |       14|     29|     48|   77|    11|24,0|



## Distâncias, classificações e verificação no mapa

Os raios respondem a duas perguntas. Primeiro, testámos até que distância faz sentido ligar um acidente à passadeira mais próxima. Depois, contámos os residentes à volta de 48 pontos de referência. Os raios pequenos são úteis para a primeira tarefa, mas ficam abaixo da resolução de 100 m da grelha populacional. Para comparar taxas, usámos 500 m e 1 km. Para contar os casos da envolvente, incluímos todas as passadeiras desse raio no concelho. Na lista abaixo, contámos só os acidentes ligados ao grupo identificado.

Table: Quadro B14. Cinco maiores taxas a 500 m entre os grupos verificados. Taxas anuais por 100 mil residentes e acidentes do próprio grupo em 2023–2024.

|Grupo de passadeiras              |Concelho|Acidentes|Taxa a 500 m|Taxa a 1 km|
|:---------------------------------|:-------|--------:|-----------:|----------:|
|Alameda Professor Hernâni Monteiro|Porto   |        3|       186,2|       37,6|
|Rua da Figueira da Foz            |Coimbra |        3|        90,9|       31,0|
|Rua de Júlio Dinis                |Porto   |        7|        70,8|       17,3|
|Rua Hermínio da Palma Inácio      |Lisboa  |        4|        55,8|       11,7|
|Avenida General Norton de Matos   |Tomar   |        5|        54,2|       22,0|



Consultámos 148 nós na API do OpenStreetMap em 30 de novembro de 2026. Dos 143 pontos de travessia do inventário, 143 mantinham nós compatíveis até 5 m do ponto original. A marcação explícita estava registada em 91 desses pontos. A verificação mede o que está cartografado. O estado da pintura, a visibilidade e os tempos semafóricos exigem vistoria.

No histórico dos 18 nós de referência das listas, 15 tinham uma versão compatível no fim de 2023 e 16 no fim de 2024. Esta consulta reconstitui os registos desses nós. Uma data de primeira edição indica quando o elemento entrou no mapa. A data de instalação e a configuração da rede inteira à data dos acidentes continuam por confirmar (Quadro B18).


Table: Quadro B15. Teste dos limiares de atribuição e variação da proximidade dos pontos deslocados entre oito direções.

|Limiar (m)|No concelho|Ruas comparáveis|Deslocados mín. (%)|Deslocados máx. (%)|Rua certa (%)|
|---------:|----------:|---------------:|------------------:|------------------:|------------:|
|        10|      1.262|           1.150|                2,4|                4,2|         80,4|
|        20|      1.912|           1.687|                9,8|               13,3|         75,3|
|        50|      2.644|           2.295|               39,2|               44,5|         71,4|
|       100|      3.034|           2.618|               75,2|               77,6|         68,4|
|     1.000|      3.348|           2.833|               98,9|               99,0|         65,4|

Table: Quadro B16. Denominadores nos 48 locais. A última coluna conta acidentes dos grupos verificados dentro de cada raio. Houve 114 acidentes nesses grupos. O Excel contém os 48 locais nos seis raios.

|Raio (m)|Sem residentes|Menos de 10|Mediana de residentes|Casos no raio|
|-------:|-------------:|----------:|--------------------:|------------:|
|      10|             2|         45|                  2,7|           74|
|      20|             2|         22|                 11,1|          107|
|      50|             1|          5|                 71,6|          113|
|     100|             0|          1|                290,2|          114|
|     500|             0|          0|              5.708,3|          114|
|   1.000|             0|          0|             22.007,0|          114|



Table: Quadro B17. Lisboa e Porto. Grupos nas três primeiras posições por contagem ou taxa a 500 m, incluindo os empates. Os casos usam o limiar de ligação de 20 m. As taxas anuais são por 100 mil residentes.

|Concelho|Via                               |Coordenadas       |Casos|Taxa 500 m|Taxa 1 km|
|:-------|:---------------------------------|:-----------------|----:|---------:|--------:|
|Lisboa  |Rua de São Bento                  |38,71957; −9,15566|    8|      43,3|     12,8|
|Lisboa  |Avenida Almirante Reis            |38,73132; −9,13438|    5|      14,4|      4,8|
|Lisboa  |Rua Hermínio da Palma Inácio      |38,78734; −9,14933|    4|      55,8|     11,7|
|Lisboa  |Praça Marquês de Pombal           |38,72609; −9,14990|    4|      34,8|      7,0|
|Lisboa  |Avenida da República              |38,74500; −9,14780|    4|      26,5|      6,2|
|Lisboa  |Estrada de Benfica                |38,75058; −9,19761|    4|      16,9|      5,8|
|Lisboa  |Rua Pascoal de Melo               |38,73151; −9,13822|    4|      15,1|      4,1|
|Lisboa  |Avenida 24 de Julho               |38,70628; −9,14489|    3|      48,8|     12,3|
|Porto   |Rua de Júlio Dinis                |41,15572; −8,62750|    7|      70,8|     17,3|
|Porto   |Alameda Professor Hernâni Monteiro|41,18288; −8,60038|    3|     186,2|     37,6|
|Porto   |Rua do Amial                      |41,17777; −8,61409|    3|      30,8|      9,7|
|Porto   |Rua da Alegria                    |41,15952; −8,60103|    3|      19,0|      5,1|



Table: Quadro B18. Histórico dos nós de referência no OpenStreetMap. O número entre parênteses remete para a primeira ronda de vistorias.

|Concelho|Via                                  |Pontos válidos|Pontos vistos|Fim de 2023|Fim de 2024|
|:-------|:------------------------------------|-------------:|------------:|----------:|----------:|
|Lisboa  |Avenida da República                 |             1|            1|        Sim|        Sim|
|Lisboa  |Praça Marquês de Pombal              |            10|           10|        Sim|        Sim|
|Lisboa  |Estrada de Benfica                   |             4|            4|        Sim|        Sim|
|Tomar   |Avenida General Norton de Matos      |             6|            6|        Sim|        Sim|
|Lisboa  |Rua de São Bento                     |             4|            4|        Sim|        Sim|
|Lisboa  |Avenida das Forças Armadas (visita 4)|             8|            8|        Sim|        Sim|
|Lisboa  |Avenida Dom João II (visita 1)       |             4|            4|        Não|        Não|
|Porto   |Rua do Amial                         |             4|            4|        Sim|        Sim|
|Porto   |Alameda Professor Hernâni Monteiro   |             4|            4|        Sim|        Sim|
|Porto   |Rua de Júlio Dinis                   |             3|            3|        Sim|        Sim|
|Lisboa  |Avenida Almirante Reis               |             6|            6|        Sim|        Sim|
|Lisboa  |Rua Morais Soares (visita 2)         |             4|            4|        Sim|        Sim|
|Lisboa  |Rua Pascoal de Melo                  |             3|            3|        Sim|        Sim|
|Lisboa  |Avenida 24 de Julho                  |             7|            7|        Sim|        Sim|
|Lisboa  |Rua Hermínio da Palma Inácio         |             2|            2|        Sim|        Sim|
|Coimbra |Rua da Figueira da Foz               |             1|            1|        Sim|        Sim|
|Porto   |Rua da Alegria                       |             3|            3|        Não|        Sim|
|Lisboa  |Estrada de Benfica (visita 3)        |             2|            2|        Não|        Não|



Na Estrada de Benfica, a **visita 3** corresponde ao nó OSM 12825657064 (38,75027° N e 9,19625° O), com duas passadeiras no grupo. A outra linha corresponde ao nó 6203457154 (38,75058° N e 9,19761° O), com quatro.



Table: Quadro B19. Bayes empírico. Primeiras cinco passadeiras em cada ordenação e o exemplo da Avenida da República. O Excel inclui as primeiras 20 posições de ambas as listas.

|Via                       |Observados|Esperados|Carga EB|Excesso EB|Lugar carga|Lugar excesso|
|:-------------------------|---------:|--------:|-------:|---------:|----------:|------------:|
|Rua José Rodrigues Miguéis|        23|     0,46|    9,65|      9,19|          1|            1|
|Avenida do Rio de Janeiro |        10|     2,08|    8,07|      5,99|          2|            3|
|Rua de São Bento          |        11|     1,33|    7,77|      6,43|          3|            2|
|Praça Martim Moniz        |        10|     1,43|    7,26|      5,83|          4|            4|
|Rua de Júlio Dinis        |        10|     1,27|    6,98|      5,71|          5|            5|
|Avenida da República      |        10|     0,19|    2,40|      2,20|        153|           65|



Na lista de Bayes empírico baseada em 2013–2019, **10 das 30 primeiras passadeiras** ficaram sem ocorrências em 2023–2024. A lacuna de 2020 a 2022 atravessa a pandemia. A série oficial a 30 dias mostra uma queda da sinistralidade em 2020 e uma recuperação nos anos seguintes. Alterações na circulação, na rede e no próprio mapa são explicações possíveis para a mudança na lista. A lacuna impede seguir a mudança ano a ano. A triagem dá, por isso, peso à recorrência recente.

Ordenámos também pelo **excesso ajustado**, a diferença entre a estimativa de Bayes empírico e a contagem esperada para passadeiras semelhantes. A primeira ordenação procura maior carga estimada de acidentes. A segunda procura desvios da referência. As primeiras 20 posições têm 18 passadeiras em comum. Na Avenida da República, em Lisboa, a passadeira com 10 casos e 0,19 esperados ficou na posição 153 por carga e na posição 65 por excesso. Um valor esperado muito baixo pode refletir características incompletas no mapa. O Quadro B19 mostra as duas ordenações.

## Imagens aéreas dos locais prioritários

![Figura B5. Primeiros locais a visitar em Lisboa, em imagens de 2015, 2018 e 2023. O círculo indica o ponto aproximado de referência. Fonte: DGT e serviço OrtoSat 2023 do Município de Lisboa.](../graficos/png/fig-ortos-dgt.png){width=5.8in height=7.4in}









```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# Anexo C. Glossário técnico

**Bayes empírico:** estimativa que combina a contagem observada e a frequência esperada em locais comparáveis.

**Chances (odds) e OR:** a chance é a razão entre a probabilidade de ocorrência e a de não ocorrência; o OR compara duas chances.

**Pares discordantes:** colisões em que apenas um dos dois condutores sofreu lesão grave ou mortal.

**Winsorização superior:** substituição de valores acima de um limite pelo próprio limite, sem eliminar as observações.

**DBSCAN:** agrupamento espacial por densidade de pontos.

**HGB:** Histogram Gradient Boosting, modelo de árvores sequenciais.

**Exposição:** volume de circulação de peões ou veículos sujeito à possibilidade de acidente.

**AP:** precisão média na curva precisão–sensibilidade.

**IC 95%:** intervalo de confiança de 95%.


