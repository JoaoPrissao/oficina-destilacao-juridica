## Estudos e técnicas, ferramentas e algoritmos

Esta seção resume as técnicas publicadas em que o projeto se apoia e as ferramentas usadas para
aplicá-las. Os parâmetros de cada treino e de cada componente estão na seção 5.

### Extração de modelo, destilação e LoRA

Extrair um modelo é construir uma cópia dele tendo acesso só às respostas. Tramèr et al. (2016)
fizeram isso com serviços que cobravam por previsão: enviando consultas e guardando o que voltava,
reconstruíram regressões logísticas, árvores de decisão e redes neurais que concordavam quase
sempre com os originais. Krishna et al. (2020) levaram o ataque a modelos de linguagem e copiaram
modelos baseados em BERT, para tarefas como classificação de sentimento e resposta a perguntas,
usando como consulta até sequências de palavras sem sentido. No nosso caso, o professor faz o papel
do serviço atacado: mandamos a instrução com a ementa e lemos o texto que volta, sem pesos e sem
probabilidades.

Quem copia pode querer duas coisas diferentes, e Jagielski et al. (2020) dão nome a elas. O acerto
diz se a cópia resolve bem a tarefa. A fidelidade diz se ela responde igual ao original, erros
incluídos. Uma cópia pode ser muito fiel e acertar pouco, se o original erra muito, então medimos
as duas: o acerto contra o gabarito revisado à mão e a fidelidade contra as respostas do professor
(`docs/metricas.md`). É a fidelidade nos erros que permite reconhecer uma cópia depois (seção 6).

A cópia em si é uma destilação de conhecimento. Na proposta de Hinton, Vinyals e Dean (2015), o
modelo pequeno aprende com as probabilidades que o grande dá a cada resposta possível, porque a
probabilidade dada às respostas erradas também ensina alguma coisa. Uma caixa-preta não mostra
essas probabilidades. Kim e Rush (2016) mostraram que, em tarefas que geram texto, dá para treinar
o aluno direto nas sequências que o professor produz, como se fossem a resposta certa. É o que
fazemos: cada exemplo de treino é uma ementa e o JSON que o professor devolveu para ela. O preço
dessa escolha é que o aluno aprende os erros do professor junto com os acertos. Testamos o
contrário na variante `corrigido`, em que o setor errado do professor é trocado antes do treino.

O treino do aluno usa LoRA porque o ajuste completo não cabia na placa da equipe. O Qwen2.5 de 0,5
bilhão tem 494 milhões de parâmetros. Em float32, como no nosso treino, o ajuste completo guarda
para cada parâmetro o peso, o gradiente e os dois momentos do otimizador AdamW: 16 bytes, ou cerca
de 7,9 GB antes de contar as ativações, numa GTX 1660 Super de 6 GB. A adaptação de baixo posto
(HU et al., 2022) congela os pesos originais e aprende, para cada matriz W escolhida, uma correção
ΔW = BA, em que B e A têm posto r bem menor que as dimensões de W. Com r = 16 nas projeções de
atenção e nas camadas densas das 24 camadas do modelo, treinamos 8,8 milhões de parâmetros, 1,8% do
total. As contagens vêm dos próprios arquivos de pesos, do adaptador e do modelo base.

Isso também mudou o jeito de experimentar. Cada treino gera um adaptador de 35 MB, enquanto o
modelo base ocupa 988 MB. Os sete alunos da seção 5 (50, 150 e 400 por sorteio, 50 e 150 por
diversidade, o `corrigido` e o `completa`) são sete adaptadores sobre o mesmo modelo base, e trocar
de aluno é passar outro adaptador para a mesma função de carga.

Professor e aluno são da mesma família, o Qwen2.5 (YANG et al., 2024), nas versões ajustadas para
seguir instruções. A mesma instrução (prompt p1) serve aos dois, e o modelo pequeno já devolve JSON
válido antes de qualquer treino: o aluno sem treino tem 100% de validade nas 100 ementas de teste
(`resultados/metricas.csv`). O que ele não sabe é preencher os campos como o professor, e é isso
que a destilação ensina. As duas versões têm licença Apache 2.0, que não restringe o uso das
respostas para treinar outro modelo.

| Ferramenta | Uso no projeto | Licença |
|---|---|---|
| Ollama | roda o professor no computador da equipe e atende por HTTP; o projeto o chama só com a biblioteca padrão do Python | MIT |
| PyTorch | treino e inferência do aluno, na GPU ou na CPU | BSD-3 |
| Transformers | carrega o Qwen2.5, o tokenizador e o formato de conversa | Apache 2.0 |
| PEFT | cria, salva e carrega os adaptadores LoRA | Apache 2.0 |

Tabela 1: ferramentas da camada de modelo. Fonte: `pyproject.toml` (extra `modelo`) e
`src/destila/professor/`.

### Métricas, seleção das consultas, impressão digital e vazamento

<!-- A escrever pelo Guilherme (Frente C) até qui 10/12: métricas de acerto e fidelidade; seleção
por diversidade (TF-IDF e k-means); impressão digital do professor; inferência de pertencimento e
canários (SHOKRI et al., 2017; CARLINI et al., 2019); ferramentas (scikit-learn, matplotlib).
Mesmo formato da subseção acima: parágrafos, tabela com legenda e fonte. -->

### Aplicação web e jurimetria

<!-- A escrever pelo João Victor (Frente A) até qui 10/12: FastAPI e a tela sem etapa de
construção; leitura de PDF (pypdf); agregados de jurimetria e gráficos do painel (Chart.js);
ferramentas de dados (DuckDB, PyArrow). Mesmo formato da subseção acima. -->
