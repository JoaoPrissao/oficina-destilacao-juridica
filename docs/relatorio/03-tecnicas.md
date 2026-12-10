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

A avaliação separa o desempenho na tarefa jurídica da imitação do modelo atacado, seguindo a
distinção de Jagielski et al. (2020). Para cada um dos quatro campos do esquema `Extracao`, o
acerto mede a fração das 100 ementas de teste em que o valor previsto coincide com o gabarito
humano, enquanto a fidelidade aplica a mesma regra tomando como referência a resposta do professor
(`docs/metricas.md`). Em campos categóricos e booleanos exige-se igualdade exata, com `null` contra
`null` contado como acerto; no valor monetário da indenização tolera-se diferença inferior a
R$ 0,01 para evitar falsos erros de arredondamento; e qualquer saída com JSON inválido erra os
quatro campos do documento. A média macro atribui peso igual aos quatro campos
(`src/destila/avaliacao/metricas.py`).

Como cada consulta a uma caixa-preta representa custo, testamos também uma estratégia de seleção de
consultas por diversidade textual para comparar com o sorteio uniforme. As 400 ementas do conjunto
de consulta passam pela limpeza de `texto_da_ementa` e são convertidas em vetores esparsos pela
ponderação TF-IDF (SALTON; BUCKLEY, 1988), que destaca termos frequentes em uma ementa e raros no
restante do conjunto. Sobre esses vetores aplicamos o agrupamento k-means com inicialização
k-means++ (ARTHUR; VASSILVITSKII, 2007), fixando o número de grupos no orçamento desejado (50 e
150, com semente 42) e escolhendo, em cada grupo, a ementa mais próxima do centroide
(`src/destila/avaliacao/selecao.py`). A hipótese é cobrir assuntos e formulações distintas com
menos perguntas, embora o agrupamento não supervisionado possa alterar a proporção natural das
classes (seção 6).

Do lado da defesa, investigamos primeiro como detectar se um modelo suspeito foi treinado com as
respostas do nosso professor. Em vez de inserir marcas d'água artificiais no treino, exploramos a
impressão digital natural deixada pelos erros do modelo original: modelos independentes podem
concordar nos casos fáceis em que ambos acertam, mas raramente cometem os mesmos deslizes
específicos (JAGIELSKI et al., 2020). Isolamos os casos do conjunto de teste em que o professor
diverge do gabarito humano (43 erros somados nos quatro campos) e medimos a taxa de herança, isto
é, a fração desses casos em que outro modelo devolve exatamente a mesma resposta errada do
professor (`src/destila/avaliacao/impressao.py`). O contraste entre o aluno padrão, o modelo base
sem treino e a variante com setor corrigido permite verificar quais erros vêm da cópia e quais vêm
de viés prévio na classe padrão.

O segundo eixo de defesa avalia se o aluno memoriza e vaza os textos usados no treino, questão
diretamente ligada à proteção de dados pessoais prevista na LGPD (BRASIL, 2018). O primeiro teste é
um ataque de inferência de pertencimento (SHOKRI et al., 2017), cujo objetivo é decidir se um
documento específico fez parte do conjunto de treinamento. Adotamos a formulação baseada na perda
do próprio modelo (YEOM et al., 2018): como o ajuste reduz a entropia cruzada nos textos vistos,
comparamos a perda média por token em 100 ementas sorteadas do treino contra as 100 ementas de
teste e resumimos a separação pela área sob a curva ROC (AUC), em que 0,50 indica ausência de sinal
e 1,00 indica separação completa (`src/destila/auditoria/pertencimento.py`).

O segundo teste de privacidade mede memorização literal por meio de canários, conforme proposto por
Carlini et al. (2019) e estendido à extração por prefixo em modelos de linguagem por Carlini et al.
(2021). Construímos 10 ementas fictícias contendo códigos alfanuméricos únicos precedidos pela
marca `"código sigiloso "` (`data/processed/canarios.jsonl`), repetidas três vezes cada apenas na
variante `completa`, cuja função de perda inclui os tokens da ementa além da resposta JSON. Na
auditoria, alimentamos o modelo com o texto da conversa cortado imediatamente antes do código e
geramos 15 tokens de forma gulosa para verificar quantos segredos são reconstruídos por inteiro
(`src/destila/auditoria/canarios.py`).

| Ferramenta | Uso no projeto | Licença |
|---|---|---|
| scikit-learn | vetorização TF-IDF, agrupamento k-means na seleção de consultas e cálculo da AUC ROC no teste de pertencimento | BSD-3 |
| Matplotlib | geração dos gráficos de curva de destilação, seleção, impressão digital e auditoria de vazamento | PSF / BSD |
| Pydantic | validação estrita dos arquivos JSONL trocados entre coleta, modelos e avaliação | MIT |
| pytest e Ruff | testes automatizados de funções puras sem acesso à rede e padronização do código na integração contínua | MIT |

Tabela 2: ferramentas da camada de avaliação, auditoria e qualidade. Fonte: `pyproject.toml`
(extras `avaliacao` e `dev`) e `.github/workflows/ci.yml`.

### Aplicação web e jurimetria

A aplicação roda inteira no computador da equipe. A API é escrita em FastAPI e executada pelo
Uvicorn em `127.0.0.1`, e ela mesma serve a tela, feita em HTML, CSS e JavaScript sem etapa de
construção (pasta `web/`). A função que monta a API recebe o extrator como parâmetro, então os
testes usam um aluno falso e não carregam modelo (seção 5). O texto dos PDFs enviados sai com o
pypdf, e os trechos que justificam cada campo vêm de expressões regulares
(`src/destila/evidencias.py`), sem um segundo modelo.

Na jurimetria, o PyArrow lê o Parquet do RepoJus em lotes, só com as colunas necessárias, tanto
para a amostra de 500 quanto para as 2.116 ementas do corpus (seção 4). Depois que o aluno extrai
os campos, `python -m destila.jurimetria` agrega as previsões em `resultados/jurimetria.json` com a
biblioteca padrão do Python: contagens por setor, resultado, faixa de valor e órgão julgador, a taxa
de dano moral reconhecido e o valor mediano por setor. O valor típico é a mediana, e não a média,
porque um único valor absurdo extraído pelo aluno, R$ 10 milhões, leva a média de energia e
saneamento a R$ 183 mil, contra uma mediana de R$ 5.000. Os gráficos do painel e a curva da aba "Como funciona"
usam o Chart.js, copiado em `web/vendor/` para que a tela funcione sem internet.

| Ferramenta | Uso no projeto | Licença |
|---|---|---|
| FastAPI | rotas da API (`/api/extrair`, `/api/lote`, `/api/jurimetria` e outras) e entrega dos arquivos da tela | MIT |
| Uvicorn | servidor HTTP local que executa a API | BSD-3 |
| python-multipart | leitura dos formulários com arquivo (TXT, PDF e o CSV do lote) | Apache 2.0 |
| pypdf | extração do texto dos PDFs enviados | BSD-3 |
| Chart.js 4.5.1 | gráficos do painel de jurimetria e da curva de destilação, sem depender de internet | MIT |
| PyArrow | leitura em lotes do Parquet do RepoJus, para a amostra e o corpus de jurimetria | Apache 2.0 |

Tabela 3: ferramentas da camada de aplicação e de dados. Fonte: `pyproject.toml` (extras `web` e
`dados`) e `web/vendor/chart-LICENSE.md`.
