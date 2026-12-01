# Atributos disponíveis em janeiro de 2024

Os CSV foram extraídos de `portugal-240101.osm.pbf`, com data de replicação de **1 de janeiro de 2024 às 21:21:15 UTC**. Incluem travessias, atributos das vias, paragens, semáforos, escolas e comércio. No teste de 2024 só entram acidentes posteriores à data do extrato. O mapa atual serve de comparação retrospetiva. [Arquivo de Portugal da Geofabrik](https://download.geofabrik.de/europe/portugal.html)

SHA-256 do PBF usado: `f298be981f0263f159e92c8a25853729ae1f916921b2e35831ab02c9eb4fa838`.

Para reproduzir os CSV, descarregue o PBF dessa data e execute `python codigo/Parte2_PeoesCarros/osm_extrai.py portugal-240101.osm.pbf dados/osm_2024_atributos`. © Contribuidores OpenStreetMap, licença ODbL. [Atribuição e licença OSM](https://www.openstreetmap.org/copyright)

`caop2022_municipios.gpkg` contém 278 municípios do Continente. A Direção-Geral do Território publicou esta versão em fevereiro de 2023. Foi usada para atribuir o concelho nos dois mapas. A geometria foi obtida na camada de concelhos em EPSG:3763, com tolerância de simplificação de 5 m. [Publicação da CAOP 2022](https://www.dgterritorio.gov.pt/Carta-Administrativa-Oficial-de-Portugal-CAOP-2022) · [Camada original](https://infogeo.dgterritorio.gov.pt/arcgis/rest/services/cartografia/CAOP_2022/FeatureServer/1)
