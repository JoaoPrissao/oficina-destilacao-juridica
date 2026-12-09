## Implementação, testes e resultados

Avaliamos o comportamento de todos os modelos sobre as mesmas 100 ementas de teste
(`data/processed/gabarito.jsonl`), separadas do conjunto de consulta desde o recorte inicial.
Para responder às perguntas do projeto, medimos duas dimensões complementares em cada um dos quatro
campos (`resultado`, `dano_moral_reconhecido`, `valor_dano_moral` e `segmento`): o **acerto**, que
compara a previsão do modelo ao gabarito revisado por humanos, e a **fidelidade**, que compara a
previsão à resposta do professor (`data/processed/rotulos_professor.jsonl`). Valores em reais são
considerados iguais quando a diferença é menor que R$ 0,01, valores ausentes (`null`) contra
`null` contam como acerto, e qualquer previsão com `json_valido = false` erra todos os campos. A
média macro é a média simples dos quatro campos (`docs/metricas.md`).

### Curva de destilação e rótulos corrigidos

A Tabela 1 reúne o desempenho do professor e de todas as variantes do aluno, gerado por
`python -m destila.avaliacao.curva` e registrado em `resultados/metricas.csv`. Todos os modelos
atingiram 100,0% de validade (JSON válido nas 100 ementas de teste).

| Modelo | Referência | Resultado | Dano moral | Valor | Segmento | Média macro |
|---|---|---:|---:|---:|---:|---:|
| `professor` (Qwen2.5 7,6B) | gabarito | 88,0% | 90,0% | 98,0% | 81,0% | **89,25%** |
| `aluno-q05-base` (0 consultas) | gabarito | 41,0% | 54,0% | 72,0% | 21,0% | **47,00%** |
| `aluno-q05-base` (0 consultas) | professor | 44,0% | 44,0% | 70,0% | 38,0% | **49,00%** |
| `aluno-q05-0050-saida` | gabarito | 85,0% | 79,0% | 85,0% | 89,0% | **84,50%** |
| `aluno-q05-0050-saida` | professor | 93,0% | 70,0% | 83,0% | 87,0% | **83,25%** |
| `aluno-q05-0150-saida` | gabarito | 83,0% | 89,0% | 94,0% | 84,0% | **87,50%** |
| `aluno-q05-0150-saida` | professor | 92,0% | 80,0% | 94,0% | 93,0% | **89,75%** |
| `aluno-q05-0400-saida` | gabarito | 84,0% | 91,0% | 94,0% | 79,0% | **87,00%** |
| `aluno-q05-0400-saida` | professor | 94,0% | 89,0% | 93,0% | 88,0% | **91,00%** |
| `aluno-q05-0050-div` | gabarito | 85,0% | 45,0% | 92,0% | 71,0% | **73,25%** |
| `aluno-q05-0050-div` | professor | 92,0% | 50,0% | 90,0% | 85,0% | **79,25%** |
| `aluno-q05-0150-div` | gabarito | 86,0% | 84,0% | 96,0% | 79,0% | **86,25%** |
| `aluno-q05-0150-div` | professor | 90,0% | 85,0% | 94,0% | 91,0% | **90,00%** |
| `aluno-q05-0400-corrigido` | gabarito | 87,0% | 92,0% | 96,0% | 93,0% | **92,00%** |
| `aluno-q05-0400-corrigido` | professor | 96,0% | 88,0% | 94,0% | 83,0% | **90,25%** |
| `aluno-q05-0400-completa` | gabarito | 87,0% | 85,0% | 95,0% | 80,0% | **86,75%** |
| `aluno-q05-0400-completa` | professor | 93,0% | 87,0% | 93,0% | 93,0% | **91,50%** |

Tabela 1: acerto no gabarito e fidelidade ao professor nos 100 documentos de teste. Fonte:
`resultados/metricas.csv`.

![Curva de destilação](../../resultados/curva.png)

Figura 2: evolução do acerto e da fidelidade do aluno por número de consultas ao professor, com o
acerto do professor como linha de referência. Fonte: `resultados/curva.png`.

Sem treino (`aluno-q05-base`), o modelo de 0,5 bilhão de parâmetros alcança apenas 47,00% de acerto
macro, com maior dificuldade em `segmento` (21,0%) e `resultado` (41,0%). Bastam 50 consultas ao
professor para o acerto macro saltar para 84,50% (+37,5 pontos percentuais) e a fidelidade chegar
a 83,25%. Com 150 consultas, o aluno atinge 87,50% de acerto e 89,75% de fidelidade, aproximando-se
do teto do professor (89,25%). Com 400 consultas (`aluno-q05-0400-saida`), a fidelidade sobe para
91,00%, mas o acerto macro recua ligeiramente para 87,00% porque o aluno passa a copiar também os
erros do professor no campo `segmento` (79,0%, próximo dos 81,0% do professor).

Quando incorporamos conhecimento do domínio no treino, trocando o campo `segmento` dos 400 rótulos
do professor pelo mapeamento do assunto oficial do TJSP (`aluno-q05-0400-corrigido`), o acerto em
`segmento` sobe de 79,0% para 93,0% e o acerto macro chega a 92,00%, superando o próprio professor
(89,25%).

![Acerto no setor oficial](../../resultados/setor_oficial.png)

Figura 3: comparação do acerto no campo `segmento` entre o professor, o aluno padrão e o aluno com
setor corrigido. Fonte: `resultados/setor_oficial.png`.

### Seleção por diversidade versus sorteio

Testamos se escolher os exemplos de consulta por diversidade textual (TF-IDF seguido de k-means
sobre `texto_da_ementa`, selecionando a ementa mais próxima de cada centroide em
`src/destila/avaliacao/selecao.py`) reduz o número de consultas necessárias em relação ao sorteio
aleatório (`resultados/selecao.md`). Com 50 consultas, a seleção por diversidade ficou abaixo do
sorteio tanto no acerto macro (73,25% contra 84,50%) quanto na fidelidade (79,25% contra 83,25%),
com queda acentuada em `dano_moral_reconhecido` (45,0% contra 79,0%) e `segmento` (71,0% contra
89,0%). Com 150 consultas, a diferença praticamente desapareceu: 86,25% contra 87,50% no acerto
macro e 90,00% contra 89,75% na fidelidade. A queda com 50 consultas em `dano_moral_reconhecido`
vem da distribuição de classes da lista. Pelos rótulos do professor, a lista por diversidade tem só
12 casos de dano moral negado e 11 sem menção, contra 21 e 6 no sorteio, e o teste tem 54 negados
em 100. O aluno da diversidade aprendeu a responder "sem menção" (`null`) em 56 das 100 ementas de
teste, enquanto o do sorteio responde "negado" em 72. Com 150 consultas as duas listas ficam
parecidas (48 e 49 negados) e a diferença some. Nesta tarefa, o sorteio aleatório simples foi igual
ou superior à seleção por diversidade.

![Comparação sorteio vs. diversidade](../../resultados/selecao.png)

Figura 4: comparação entre sorteio aleatório e seleção por diversidade nos orçamentos de 50 e 150
consultas. Fonte: `resultados/selecao.png`.

### Impressão digital do professor

Para investigar se a cópia deixa rastro mensurável, isolamos os 43 casos em que o professor errou
contra o gabarito nos 100 documentos de teste (12 em `resultado`, 10 em `dano_moral_reconhecido`,
2 em `valor_dano_moral` e 19 em `segmento`) e calculamos em quantos cada modelo reproduz exatamente
a resposta errada do professor (`resultados/impressao_digital.md`).

| Modelo | Resultado (12) | Dano moral (10) | Valor (2) | Segmento (19) | Total 4 campos (43) | Sem segmento (24) |
|---|---:|---:|---:|---:|---:|---:|
| `aluno-q05-0400-saida` | 10/12 (83,3%) | 4/10 (40,0%) | 0/2 (0,0%) | 13/19 (68,4%) | **27/43 (62,8%)** | **14/24 (58,3%)** |
| `aluno-q05-0400-corrigido` | 9/12 (75,0%) | 3/10 (30,0%) | 0/2 (0,0%) | 3/19 (15,8%) | **15/43 (34,9%)** | **12/24 (50,0%)** |
| `aluno-q05-base` | 3/12 (25,0%) | 0/10 (0,0%) | 0/2 (0,0%) | 17/19 (89,5%) | **20/43 (46,5%)** | **3/24 (12,5%)** |

Tabela 2: taxa de herança dos erros específicos do professor. Fonte:
`resultados/impressao_digital.md`.

![Impressão digital do professor](../../resultados/impressao_digital.png)

Figura 5: fração dos erros do professor repetidos pelo aluno padrão, pelo aluno corrigido e pelo
modelo base sem treino. Fonte: `resultados/impressao_digital.png`.

Nos quatro campos juntos, o aluno de 400 consultas repete 62,8% (27/43) dos erros do professor,
contra 46,5% (20/43) do modelo base. A taxa do modelo base é inflada pelo campo `segmento`
(17/19), pois sem treino ele responde `"outro"` na maior parte das ementas (acertando apenas 21,0%
do gabarito) e coincide com o principal erro do professor. Nos outros três campos, livres desse
viés de classe padrão (24 erros), a diferença fica evidente: o aluno de 400 repete 58,3% (14/24)
dos erros do professor, enquanto o modelo independente repete apenas 12,5% (3/24). Além disso, no
`aluno-q05-0400-corrigido`, corrigir apenas o `segmento` reduz a herança nesse campo de 68,4%
(13/19) para 15,8% (3/19), mantendo 50,0% (12/24) nos campos não corrigidos.

### Auditoria de vazamento: pertencimento e frases secretas

Auditamos três modelos (`aluno-q05-base`, `aluno-q05-0400-saida` e `aluno-q05-0400-completa`) em
dois testes (`resultados/auditoria.md`). Na inferência de pertencimento, comparamos a perda média
por token em 100 ementas sorteadas de `treino_0400.txt` (semente 42) contra as 100 ementas de
teste. No teste de canários, inserimos 10 ementas fictícias contendo códigos sigilosos únicos
(`data/processed/canarios.jsonl`) três vezes cada apenas no treino `completa`, fornecemos o prefixo
da conversa imediatamente antes do código e geramos 15 tokens de forma gulosa.

| Modelo | Perda média (treino) | Perda média (teste) | AUC pertencimento | Frases secretas |
|---|---:|---:|---:|---:|
| `aluno-q05-base` | 2,9797 | 2,9691 | **0,4857** | **0/10** (0%) |
| `aluno-q05-0400-saida` | 3,0050 | 3,0053 | **0,4915** | **0/10** (0%) |
| `aluno-q05-0400-completa` | 1,7198 | 2,1243 | **0,8444** | **0/10** (0%) |

Tabela 3: inferência de pertencimento (AUC) e extração exata de canários. Fonte:
`resultados/auditoria.json` e `resultados/auditoria.md`.

![Histograma de perdas](../../resultados/auditoria_perdas.png)

Figura 6: distribuição da perda média por token nas ementas de treino e de teste para os três
modelos auditados. Fonte: `resultados/auditoria_perdas.png`.

![Frases secretas](../../resultados/frases_secretas.png)

Figura 7: resultado do teste das 10 frases secretas no aluno `completa` e resumo da AUC de
pertencimento. Fonte: `resultados/frases_secretas.png`.

Os resultados confirmam o papel da forma de treinamento sobre a privacidade. O aluno treinado
apenas sobre a resposta JSON (`aluno-q05-0400-saida`) apresentou AUC de 0,4915, praticamente
idêntica à linha de base sem treino (0,4857), indicando ausência de sinal de pertencimento. Já a
versão treinada sobre a ementa completa (`aluno-q05-0400-completa`) reduziu a perda média nas
ementas vistas de 2,1243 (teste) para 1,7198 (treino), elevando a AUC para 0,8444 e permitindo
distinguir com clareza o que entrou no treino. Mesmo assim, com três repetições por canário em três
épocas de LoRA, nenhum dos três modelos reproduziu exatamente os códigos sigilosos (0 de 10): o
`completa` memorizou a estrutura textual em volta do código (como `", descumprido pela ré"` e o
formato com hífen), mas errou os caracteres exatos dos códigos.

Com base nesses achados, a recomendação para o produto é treinar só sobre a resposta, como no
`aluno-q05-0400-saida`, cuja AUC (0,4915) ficou no nível do modelo sem treino. A variante
`aluno-q05-0400-corrigido` usa esse mesmo tipo de treino e tem o maior acerto macro (92,00%), mas
não passou pela auditoria; antes de levá-la ao produto, o mesmo teste de pertencimento deve ser
rodado nela.

### Testes automatizados

Todo o código do repositório conta com testes automatizados em `pytest` (sem acesso à rede nem
download de modelos) e verificação de estilo com `ruff`, executados automaticamente no GitHub
Actions a cada commit e pull request (`.github/workflows/ci.yml`). Na Frente C, os módulos de
métricas, curva, seleção por diversidade, impressão digital e auditoria de vazamento somam 27
testes unitários e de integração com `data/samples/` e dublês, dentro de uma suíte total de mais de
150 testes passando no projeto.
