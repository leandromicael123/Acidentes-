# Análise exploratória dos dados

O [inventário](indice.csv) identifica 40 conjuntos de dados, a origem, o número de registos e os dois CSV associados a cada fonte. Inclui os quatro conjuntos da ANSR, a cartografia, a população, a meteorologia, as contagens de tráfego, os transportes, a massa dos veículos e a montagem ortofotográfica.

- **perfil.csv**. Tipos, cobertura, omissos e cardinalidade de cada variável. Para as colunas numéricas, inclui média, desvio-padrão, extremos, quartis e mediana.
- **frequencias.csv**. Contagens e percentagens sobre os valores válidos nas variáveis com até 24 valores distintos. Um ficheiro com cabeçalho indica que nenhuma coluna da fonte satisfaz este critério.
- **[cobertura_ansr_por_ano.csv](cobertura_ansr_por_ano.csv)**. Volume por ano e por tipo de registo nos boletins.

Os perfis de acidentes, condutores e peões descrevem as tabelas preparadas para o Continente. O perfil de passageiros cobre as variáveis harmonizáveis nas folhas anuais. Nos ficheiros ANSR, os identificadores e a localização precisa têm apenas metadados de cobertura. As categorias com menos de cinco observações são agrupadas quando o grupo soma pelo menos cinco, ou omitidas da distribuição publicada. Nesta situação, as frequências visíveis podem somar menos de 100%.

Os CSV têm codificação UTF-8 com BOM, delimitador vírgula e ponto decimal.
