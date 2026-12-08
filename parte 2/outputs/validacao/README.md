# Validação metodológica

| Ficheiros | Conteúdo |
| --- | --- |
| `tukey_coeficientes.csv`, `tukey_ajustes.csv` e `tukey_testes.csv` | Regressão logística condicional ajustada com idades limitadas e originais. A segunda linha usa os mesmos pares. A terceira também admite pares cujas idades eram iguais apenas depois da truncagem. |
| `omissos_coeficientes.csv`, `omissos_ajustes.csv` e `omissos_testes.csv` | Modelos de presença de atropelamentos com e sem vias e ilhéu, na mesma amostra. O teste de razão de verosimilhanças compara os modelos aninhados. |
| `osm_2024_metricas.csv` | Métricas do teste de 2024 por cartografia, com denominadores, acidentes abrangidos no top 20, 50 e 100 e precisão média (AP). |
| `osm_2024_amostra.csv` | Limite temporal do teste, exclusões anteriores à publicação do extrato e anos de treino. |
| `osm_2024_testes.csv` | Diferenças nas contagens abrangidas face ao histórico de 2013–2019, separadas por mapa. Inclui IC 95% de bootstrap espacial, teste bilateral de troca de sinais por quadrícula e ajuste de Holm por mapa e desfecho. |
| `dag_selecao.csv`, `dag_selecao.png` e `dag_selecao.svg` | Grafo principal: sete nós e nove setas hipotéticas; seleção na ANSR. |
| `dag_pares.csv`, `dag_pares.png` e `dag_pares.svg` | Grafo complementar dos dois condutores: discordância determinada pelos dois desfechos graves. |
| `dag_testes.csv` e `dag_estrutura.csv` | Testes de d-separação e aciclicidade. Propriedades do grafo, não testes empíricos. |

Os CSV estão em UTF-8 e retêm a precisão numérica do cálculo. Quando há empates no corte da lista, cada local empatado recebe uma fração do peso restante. Por isso, a contagem esperada pode ser fracionária. Os testes por quadrícula pressupõem que os blocos de 1 km são aproximadamente independentes e que, sob a hipótese nula, o sinal das diferenças pode ser trocado. As listas já estão fixadas no teste. Uma comparação direta entre datas de cartografia também altera a definição, o número e a cobertura dos locais.

Para recalcular, execute a partir da raiz do projeto:

```sh
python codigo/Parte2_PeoesCarros/validacao_metodologica.py
```

As opções `--ansr`, `--mapa-base`, `--mapa-2024` e `--saida` permitem usar outras pastas. `--etapa ajustes` ou `--etapa cartografia` executam apenas a parte indicada.

## Diagnóstico causal

O grafo principal assume que a idade do veículo afeta a proteção, que a proteção e a intensidade do embate afetam a gravidade da lesão (incluindo ferimentos ligeiros), e que a inclusão na ANSR depende das lesões do condutor e de outros envolvidos. O perfil do condutor é observado apenas parcialmente. A condição S = 1 pode abrir um caminho não causal entre idade e intensidade. O critério backdoor é avaliado antes da seleção, removendo as arestas que saem da idade; não identifica um efeito causal na amostra observada.

O grafo complementar é esquemático e pressupõe colisões entre dois veículos. As duas idades podem influenciar os dois desfechos; D = 1 equivale a exatamente um desfecho grave ou mortal (Y1 != Y2), pelo que implica S = 1. Condicionar em D induz dependência entre Y1 e Y2; os pares concordantes não contribuem para a verosimilhança condicional. Isto não prova viés adicional do estimador nem invalida automaticamente o modelo. Os grafos não quantificam o viés, não demonstram causalidade e não substituem a especificação dos modelos dos peões.

Para regenerar apenas estes ficheiros, sem dados ANSR:

```sh
python codigo/Parte2_PeoesCarros/dag_causal.py
```
