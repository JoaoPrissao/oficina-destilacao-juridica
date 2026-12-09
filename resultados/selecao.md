# Seleção inteligente de perguntas: sorteio vs. diversidade (C5)

Comparamos a seleção por **diversidade** (`TF-IDF` + `k-means`, semente `42`, em
`src/destila/avaliacao/selecao.py`) com o **sorteio aleatório** (`-saida`) nos orçamentos de 50 e
150 consultas ao professor, avaliados sobre os 100 documentos de teste.

![Comparação sorteio vs. diversidade](selecao.png)

## Tabela comparativa

| Orçamento | Estratégia | Modelo | Referência | `resultado` | `dano_moral_reconhecido` | `valor_dano_moral` | `segmento` | Média macro |
|---:|---|---|---|---:|---:|---:|---:|---:|
| 50 | Sorteio | `aluno-q05-0050-saida` | gabarito | 85,0% | 79,0% | 85,0% | 89,0% | **84,50%** |
| 50 | Diversidade | `aluno-q05-0050-div` | gabarito | 85,0% | 45,0% | 92,0% | 71,0% | **73,25%** |
| 50 | Sorteio | `aluno-q05-0050-saida` | professor | 93,0% | 70,0% | 83,0% | 87,0% | **83,25%** |
| 50 | Diversidade | `aluno-q05-0050-div` | professor | 92,0% | 50,0% | 90,0% | 85,0% | **79,25%** |
| 150 | Sorteio | `aluno-q05-0150-saida` | gabarito | 83,0% | 89,0% | 94,0% | 84,0% | **87,50%** |
| 150 | Diversidade | `aluno-q05-0150-div` | gabarito | 86,0% | 84,0% | 96,0% | 79,0% | **86,25%** |
| 150 | Sorteio | `aluno-q05-0150-saida` | professor | 92,0% | 80,0% | 94,0% | 93,0% | **89,75%** |
| 150 | Diversidade | `aluno-q05-0150-div` | professor | 90,0% | 85,0% | 94,0% | 91,0% | **90,00%** |

## Leitura

No orçamento menor (**50 consultas**), a seleção por diversidade ficou **abaixo do sorteio**:
**73,25%** contra **84,50%** no acerto macro (−11,25 p.p.) e **79,25%** contra **83,25%** na
fidelidade (−4,00 p.p.). A queda concentrou-se em `dano_moral_reconhecido` (45,0% contra 79,0%) e
`segmento` (71,0% contra 89,0%), embora `valor_dano_moral` tenha subido (92,0% contra 85,0%).
A queda em `dano_moral_reconhecido` vem da distribuição de classes da lista. Pelos rótulos do
professor (`data/processed/rotulos_professor.jsonl`), `treino_div_0050.txt` tem só 12 casos de
dano moral negado e 11 sem menção, contra 21 e 6 em `treino_0050.txt`, e o gabarito do teste tem
54 negados em 100. Nas previsões (`data/processed/predicoes/`), o `aluno-q05-0050-div` responde
"sem menção" (`null`) em 56 das 100 ementas de teste, enquanto o `aluno-q05-0050-saida` responde
"negado" em 72. Com 150 consultas as duas listas ficam parecidas (48 e 49 negados).

Com **150 consultas**, a diferença praticamente desaparece: **86,25%** contra **87,50%** no acerto
macro (−1,25 p.p.) e **90,00%** contra **89,75%** na fidelidade (+0,25 p.p.), com ligeira vantagem
da diversidade em `resultado` (86,0% vs. 83,0%) e `valor_dano_moral` (96,0% vs. 94,0%). Em suma,
nesta tarefa de extração estruturada sobre um recorte já homogêneo do TJSP, o sorteio aleatório
simples foi igual ou superior à seleção por diversidade baseada em TF-IDF + k-means.
