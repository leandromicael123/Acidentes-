# Validação metodológica

| Ficheiros | Conteúdo |
| --- | --- |
| `tukey_coeficientes.csv`, `tukey_ajustes.csv` e `tukey_testes.csv` | Regressão logística condicional ajustada com idades limitadas e originais. A segunda linha usa os mesmos pares. A terceira também admite pares cujas idades eram iguais apenas depois da truncagem. |
| `omissos_coeficientes.csv`, `omissos_ajustes.csv` e `omissos_testes.csv` | Modelos de presença de atropelamentos com e sem vias e ilhéu, na mesma amostra. O teste de razão de verosimilhanças compara os modelos aninhados. |
| `osm_2024_metricas.csv` | Métricas do teste de 2024 por cartografia, com denominadores, acidentes abrangidos no top 20, 50 e 100 e precisão média (AP). |
| `osm_2024_amostra.csv` | Limite temporal do teste, exclusões anteriores à publicação do extrato e anos de treino. |
| `osm_2024_testes.csv` | Diferenças nas contagens abrangidas face ao histórico de 2013–2019, separadas por mapa. Inclui IC 95% de bootstrap espacial, teste bilateral de troca de sinais por quadrícula e ajuste de Holm por mapa e desfecho. |
| `dag_selecao.csv` e `dag_selecao.png` | Setas assumidas e regra de inclusão no grafo. Trata-se de uma representação causal, sem teste estatístico. |

Os CSV estão em UTF-8 e retêm a precisão numérica do cálculo. Quando há empates no corte da lista, cada local empatado recebe uma fração do peso restante. Por isso, a contagem esperada pode ser fracionária. Os testes por quadrícula pressupõem que os blocos de 1 km são aproximadamente independentes e que, sob a hipótese nula, o sinal das diferenças pode ser trocado. As listas já estão fixadas no teste. Uma comparação direta entre datas de cartografia também altera a definição, o número e a cobertura dos locais.

Para recalcular, execute a partir da raiz do projeto:

```sh
python codigo/Parte2_PeoesCarros/validacao_metodologica.py
```

As opções `--ansr`, `--mapa-base`, `--mapa-2024` e `--saida` permitem usar outras pastas. `--etapa ajustes` ou `--etapa cartografia` executam apenas a parte indicada.
