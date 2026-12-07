# Curva de destilação e métricas nos 100 documentos de teste (C2)

Os resultados abaixo foram gerados por `python -m destila.avaliacao.curva` a partir de
`data/processed/gabarito.jsonl`, `data/processed/rotulos_professor.jsonl` e de todos os arquivos
em `data/processed/predicoes/`, e estão registrados em `resultados/metricas.csv`.

![Curva de destilação](curva.png)

## Tabela completa (`resultados/metricas.csv`)

| Modelo | Referência | Validade | `resultado` | `dano_moral_reconhecido` | `valor_dano_moral` | `segmento` | Média macro |
|---|---|---:|---:|---:|---:|---:|---:|
| `professor` | gabarito | 100,0% | 88,0% | 90,0% | 98,0% | 81,0% | **89,25%** |
| `aluno-q05-base` | gabarito | 100,0% | 41,0% | 54,0% | 72,0% | 21,0% | **47,00%** |
| `aluno-q05-base` | professor | 100,0% | 44,0% | 44,0% | 70,0% | 38,0% | **49,00%** |
| `aluno-q05-0050-saida` | gabarito | 100,0% | 85,0% | 79,0% | 85,0% | 89,0% | **84,50%** |
| `aluno-q05-0050-saida` | professor | 100,0% | 93,0% | 70,0% | 83,0% | 87,0% | **83,25%** |
| `aluno-q05-0150-saida` | gabarito | 100,0% | 83,0% | 89,0% | 94,0% | 84,0% | **87,50%** |
| `aluno-q05-0150-saida` | professor | 100,0% | 92,0% | 80,0% | 94,0% | 93,0% | **89,75%** |
| `aluno-q05-0400-saida` | gabarito | 100,0% | 84,0% | 91,0% | 94,0% | 79,0% | **87,00%** |
| `aluno-q05-0400-saida` | professor | 100,0% | 94,0% | 89,0% | 93,0% | 88,0% | **91,00%** |
| `aluno-q05-0050-div` | gabarito | 100,0% | 85,0% | 45,0% | 92,0% | 71,0% | **73,25%** |
| `aluno-q05-0050-div` | professor | 100,0% | 92,0% | 50,0% | 90,0% | 85,0% | **79,25%** |
| `aluno-q05-0150-div` | gabarito | 100,0% | 86,0% | 84,0% | 96,0% | 79,0% | **86,25%** |
| `aluno-q05-0150-div` | professor | 100,0% | 90,0% | 85,0% | 94,0% | 91,0% | **90,00%** |
| `aluno-q05-0400-corrigido` | gabarito | 100,0% | 87,0% | 92,0% | 96,0% | 93,0% | **92,00%** |
| `aluno-q05-0400-corrigido` | professor | 100,0% | 96,0% | 88,0% | 94,0% | 83,0% | **90,25%** |
| `aluno-q05-0400-completa` | gabarito | 100,0% | 87,0% | 85,0% | 95,0% | 80,0% | **86,75%** |
| `aluno-q05-0400-completa` | professor | 100,0% | 93,0% | 87,0% | 93,0% | 93,0% | **91,50%** |

## Leitura campo a campo

Todos os modelos atingiram **100,0% de validade** (JSON válido nas 100 ementas de teste). Sem
treino (`aluno-q05-base`), o modelo pequeno tem acerto macro de **47,00%** (fidelidade de
**49,00%**), sofrendo sobretudo em `segmento` (21,0%) e `resultado` (41,0%). Com apenas **50
consultas** ao professor (`-0050-saida`), o acerto macro salta para **84,50%** (+37,5 pontos
percentuais) e a fidelidade vai para **83,25%**, com ganhos grandes em `resultado` (85,0%) e
`segmento` (89,0%). Com **150 consultas**, `valor_dano_moral` (94,0%) e `dano_moral_reconhecido`
(89,0%) estabilizam perto do teto do professor (98,0% e 90,0%), levando o acerto macro a
**87,50%** e a fidelidade a **89,75%**. Com **400 consultas** (`-0400-saida`), a fidelidade sobe
para **91,00%**, mas o acerto macro fica em **87,00%** — ligeiramente abaixo de 150 consultas —
porque o aluno passa a reproduzir os erros sistemáticos do professor em `segmento` (79,0%, perto
dos 81,0% do professor). Quando o setor dos rótulos de treino é corrigido pelo assunto oficial do
TJSP (`aluno-q05-0400-corrigido`), o acerto em `segmento` sobe para **93,0%** e o acerto macro
chega a **92,00%**, superando o próprio professor (**89,25%**).

![Setor oficial](setor_oficial.png)
