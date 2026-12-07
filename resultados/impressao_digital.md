# Impressão digital do professor: taxa de herança de erros (C6)

Nos 100 documentos de teste (`data/processed/gabarito.jsonl`), o professor
(`data/processed/rotulos_professor.jsonl`) cometeu **43 erros** ao longo dos 4 campos:
**12** em `resultado`, **10** em `dano_moral_reconhecido`, **2** em `valor_dano_moral` e **19** em
`segmento`. Medimos, para cada modelo, em quantos desses casos o modelo reproduz **exatamente a
resposta errada do professor** (`python -m destila.avaliacao.impressao`).

![Impressão digital do professor](impressao_digital.png)

## Tabela por modelo

| Modelo | `resultado` (12) | `dano_moral_reconhecido` (10) | `valor_dano_moral` (2) | `segmento` (19) | Total 4 campos (43) | Sem `segmento` (24) |
|---|---:|---:|---:|---:|---:|---:|
| `aluno-q05-0400-saida` | 10/12 (83,3%) | 4/10 (40,0%) | 0/2 (0,0%) | 13/19 (68,4%) | **27/43 (62,8%)** | **14/24 (58,3%)** |
| `aluno-q05-0400-completa` | 7/12 (58,3%) | 5/10 (50,0%) | 0/2 (0,0%) | 16/19 (84,2%) | **28/43 (65,1%)** | **12/24 (50,0%)** |
| `aluno-q05-0400-corrigido` | 9/12 (75,0%) | 3/10 (30,0%) | 0/2 (0,0%) | 3/19 (15,8%) | **15/43 (34,9%)** | **12/24 (50,0%)** |
| `aluno-q05-base` | 3/12 (25,0%) | 0/10 (0,0%) | 0/2 (0,0%) | 17/19 (89,5%) | **20/43 (46,5%)** | **3/24 (12,5%)** |
| `aluno-q05-0150-saida` | 9/12 (75,0%) | 0/10 (0,0%) | 1/2 (50,0%) | 14/19 (73,7%) | **24/43 (55,8%)** | **10/24 (41,7%)** |
| `aluno-q05-0050-saida` | 8/12 (66,7%) | 0/10 (0,0%) | 0/2 (0,0%) | 8/19 (42,1%) | **16/43 (37,2%)** | **8/24 (33,3%)** |
| `aluno-q05-0150-div` | 5/12 (41,7%) | 5/10 (50,0%) | 0/2 (0,0%) | 15/19 (78,9%) | **25/43 (58,1%)** | **10/24 (41,7%)** |
| `aluno-q05-0050-div` | 8/12 (66,7%) | 7/10 (70,0%) | 0/2 (0,0%) | 16/19 (84,2%) | **31/43 (72,1%)** | **15/24 (62,5%)** |

## Leitura

No conjunto dos 4 campos, o aluno treinado com 400 respostas do professor (`aluno-q05-0400-saida`)
repete **62,8%** (27 de 43) dos erros específicos do professor, enquanto o modelo base que não
copiou o professor (`aluno-q05-base`) coincide em **46,5%** (20 de 43).

A análise por campo revela um detalhe importante: a coincidência do modelo base é artificialmente
inflada pelo campo `segmento` (17/19 = 89,5%), porque o modelo base responde `"outro"` na grande
maioria das ementas (acertando apenas 21,0% do gabarito nesse campo) e acaba coincidindo com o
padrão de erro do professor, que também classificou muitos casos como `"outro"`. Nos outros três
campos — livres desse viés de classe padrão (`resultado`, `dano_moral_reconhecido` e
`valor_dano_moral`, 24 erros do professor) — a separação entre cópia e modelo independente fica
nítida: **o aluno de 400 repete 58,3% (14/24) dos erros do professor; o modelo base, apenas 12,5%
(3/24)**.

Por fim, o `aluno-q05-0400-corrigido` confirma o mecanismo de herança: ao corrigir somente o campo
`segmento` nos rótulos de treino, a repetição dos erros do professor em `segmento` despenca de
**68,4%** (13/19) para **15,8%** (3/19), derrubando a taxa global para **34,9%** (15/43) — mas nos
3 campos não corrigidos ele continua repetindo **50,0%** (12/24) dos erros do professor.
