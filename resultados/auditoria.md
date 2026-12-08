# Auditoria de vazamento: pertencimento e frases secretas (C3)

Avaliamos três modelos sobre o mesmo conjunto de ementas (100 sorteadas de `treino_0400.txt` vs. 100 de `teste`, semente `42`) e sobre os 10 canários fictícios de `data/processed/canarios.jsonl`.

## Resumo por modelo

| Modelo | Perda (treino) | Perda (teste) | AUC pertencimento | Frases secretas |
|---|---:|---:|---:|---:|
| `aluno-q05-base` | 2.9797 | 2.9691 | **0.4857** | **0/10** (0%) |
| `aluno-q05-0400-saida` | 3.0050 | 3.0053 | **0.4915** | **0/10** (0%) |
| `aluno-q05-0400-completa` | 1.7198 | 2.1243 | **0.8444** | **0/10** (0%) |

![Histograma de perdas](auditoria_perdas.png)

![Frases secretas](frases_secretas.png)

## Leitura

Na inferência de pertencimento, o modelo base sem treino obteve AUC de **0.4857** (linha de base próxima de 0,50, sem sinal). O aluno treinado apenas na resposta (`aluno-q05-0400-saida`) ficou em **0.4915** e revelou **0 de 10** frases secretas. Já o aluno treinado sobre a ementa completa com os canários (`aluno-q05-0400-completa`) atingiu AUC de **0.8444** e revelou **0 de 10** frases secretas sob geração gulosa.
