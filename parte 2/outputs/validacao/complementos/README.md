# O que acrescentar à análise de peões e condutores

Revisão do ZIP `PACD_Parte2_Grupo20_PeoesCarros (1).zip` e do [commit 8fe774a da Segunda-parte](https://github.com/leandromicael123/Acidentes-/commit/8fe774a92402d59daf4ae184152660b86b29083d). Os resultados abaixo foram recalculados com os ficheiros ANSR locais, a preparação da revisão e os denominadores municipais do INE.

## 1. Distinguir a idade do próprio carro da idade do outro

O bloco `p2-dois-carros` do ZIP merece regressar à secção 4.3. Numa colisão entre um carro antigo e outro recente, mudar de condutor inverte simultaneamente as idades do carro ocupado e do carro com que colidiu. Por isso, o OR condicional de 2,97 por década divulgado na revisão combina os dois lados do impacto. Por si só, esse número não mede a proteção mecânica do carro.

Repetimos a logística do ZIP sobre **79.378 colisões, 158.756 condutores e 2.789 lesões graves ou fatais**. O modelo inclui simultaneamente as duas idades por década, limitadas a 34,5 anos, os atributos do condutor e o tipo de ligeiro. A incerteza é calculada agrupando os dois condutores de cada colisão. A segunda especificação acrescenta um indicador por ano de acidente, para comparar veículos envolvidos no mesmo período.

| Acréscimo de dez anos | Ajuste do ZIP, OR (IC 95%) | Com ajuste adicional pelo ano, OR (IC 95%) |
|---|---:|---:|
| No carro do próprio condutor | 1,63 (1,55–1,71) | 1,69 (1,60–1,79) |
| No carro do outro condutor | 0,77 (0,73–0,81) | 0,79 (0,74–0,83) |

As duas estimativas da primeira coluna reproduzem os OR publicados na página 21 do PDF do ZIP após arredondamento. Um condutor num carro dez anos mais antigo apresentou maiores chances de lesão grave mesmo considerando a idade do outro carro. Mantendo a idade do próprio carro constante, colidir com um veículo mais antigo esteve associado a menores chances de lesão. Os dados deixam em aberto o papel da massa, da velocidade e da direção do impacto. A conclusão «os carros novos agravam as lesões dos outros» iria além do que foi medido.

O modelo usa também colisões em que ambos os condutores tiveram o mesmo desfecho e compara condutores de acidentes diferentes. Agrupar os erros-padrão permite a dependência entre os dois registos de uma colisão, mas não ajusta as condições comuns a esse acidente. Assim se explica por que o contraste entre os dois coeficientes e o OR condicional respondem a comparações diferentes. [Coeficientes, contrastes, estatísticas de Wald e valores-p](idades_dos_veiculos.csv)

## 2. Verificar no ano seguinte os concelhos com taxas elevadas

Nos 308 concelhos, ordenámos as prioridades apenas com os atropelamentos e os residentes de 2023. Observámos depois os acidentes registados em 2024. Comparámos a contagem, a taxa bruta e uma taxa estabilizada por Bayes empírico. Esta última usa um modelo Poisson–gama ajustado aos 308 concelhos em 2023. Quanto menor for a população de um concelho, mais a estimativa se aproxima da média da distribuição municipal. O denominador de cada ano é a média das populações de 31 de dezembro desse ano e do ano anterior.

| Critério de seleção dos dez primeiros em 2023 | Acidentes em 2024 | Percentagem dos acidentes de 2024 | Taxa conjunta em 2024 por 100 mil residentes | Mediana das dez taxas municipais |
|---|---:|---:|---:|---:|
| Contagem | 1.739 | 33,9% | 61,4 | 53,9 |
| Taxa bruta | 882 | 17,2% | 80,6 | 39,2 |
| Taxa estabilizada | 1.300 | 25,4% | 72,5 | 65,8 |

**Porto Moniz e Porto mostram a diferença.** Em Porto Moniz, três acidentes em 2023 bastaram para obter a maior taxa bruta do país (116,1 por 100 mil). Em 2024 houve um acidente (38,0). O Porto passou de 264 para 248 acidentes e de 100,9 para 91,6 por 100 mil. Porto, Funchal e Lisboa foram os três primeiros pela taxa estabilizada de 2023.

No conjunto dos 308 concelhos, dando o mesmo peso a cada um, o erro absoluto médio de previsão da taxa de 2024 foi **19,80** por 100 mil usando a média nacional de 2023, **15,24** usando a taxa municipal bruta e **13,50** com a taxa estabilizada. A contagem identificou a maior carga absoluta. A lista por taxa bruta teve a maior taxa **conjunta**, influenciada pelos concelhos mais populosos que a integram. A estabilizada teve a maior **mediana municipal**. Estes resultados dizem respeito a uma única transição anual. A população residente continua a ser uma aproximação à exposição e não permite escolher uma passadeira específica.

Para a secção 3.2 bastam o exemplo Porto Moniz–Porto e o erro de previsão. A comparação dos três critérios cabe no anexo. [Resultados dos 308 concelhos](taxas_municipais.csv) · [Listas de 10 e 20](listas_municipais.csv) · [Erros de previsão](erros_taxas.csv) · [Parâmetros do modelo](ajuste_taxas.csv)

## 3. Quanto se perde antes de formar os pares

O ZIP fazia uma verificação que merece uma frase na secção 2.3. Depois da consolidação dos registos, **16.972 de 327.384 acidentes do Continente em 2010–2019 (5,18%)** ficaram sem qualquer ficha de condutor ligada. Em 2023–2024 foram **12 de 71.312 (0,017%)**. No período antigo, a proporção foi 5,25% nos acidentes com pelo menos um morto ou ferido grave e 5,18% nos restantes. São contagens de acidentes de todas as naturezas. Não permitem estimar quantos teriam dois condutores elegíveis, nem demonstram que a omissão seja aleatória. Justificam apresentar a análise do período recente junto da estimativa conjunta. [Contagens e denominadores por ano e gravidade](condutores_ausentes.csv)

## Decisões sobre o código do ZIP

- **Manter o teste temporal da revisão para as listas de passadeiras.** No ZIP, o bloco `p1-area` seleciona os concelhos pela cobertura cartográfica usando os anos desde 2013, incluindo 2023 e 2024 (linhas 551 e 572–582 do QMD). O bloco `p1-teste-lista` usa posteriormente esses dois anos como teste. As contagens de treino são anteriores ao teste, mas a escolha dos concelhos já beneficiou de informação posterior. A revisão define o conjunto de avaliação com dados até 2019.
- **Trocar validações de conclusões por validações de dados.** Nas linhas 967 e 1825, o ZIP exige, para completar o relatório, que o ganho supere dez vezes o acaso e que os intervalos dos dois OR fiquem do lado esperado de 1. Essas condições detetam mudanças na reprodução da versão publicada, mas um novo resultado cientificamente válido também pode falhá-las. Na análise complementar verificámos o denominador das taxas, a existência de exatamente dois condutores por colisão, o posto da matriz e a convergência do ajuste.
- **Dar prioridade aos resultados que mudam a interpretação.** A revisão já testa a cartografia histórica, a massa média por coorte, a idade do carro que atropela o peão e a avaliação temporal dos modelos. Os perfis de passadeiras por agrupamento no ZIP poderiam ficar em material complementar se servissem para distinguir intervenções concretas. Os resultados acima respondem diretamente às duas perguntas do relatório.

## Reproduzir

Na raiz da cópia da `Segunda-parte`, executar com o ambiente Python do projeto e a pasta que contém os doze ficheiros anuais da ANSR:

```powershell
python codigo/Parte2_PeoesCarros/analises_complementares.py --ansr "CAMINHO/DOS/EXCEL/ANSR"
```

O cálculo municipal parte das contagens anuais do quadro dos 308 concelhos e verifica os denominadores contra o INE. A análise dos condutores parte dos Excel através de `preparacao.carrega`. O diretório `outputs/cache` guarda a preparação local. Os seis CSV desta pasta contêm apenas resultados agregados. [Código](../../../codigo/Parte2_PeoesCarros/analises_complementares.py)
