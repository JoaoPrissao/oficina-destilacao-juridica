## Introdução e contexto

Os tribunais brasileiros publicam suas decisões, e cada acórdão vem acompanhado de uma ementa: um
resumo de poucas linhas com o assunto, o que foi decidido e, quando há condenação, o valor. Só o
arquivo do Tribunal de Justiça de São Paulo (TJSP) de 2024 no RepoJus tem 36.133 registros
(seção 4). Para um banco, uma operadora de plano de saúde ou o escritório que os defende,
saber como o tribunal tem decidido casos parecidos orienta quando vale fazer acordo e quanto
reservar para condenações. Hoje essa leitura é feita à mão ou comprada de empresas de jurimetria
que trabalham na nuvem e não divulgam preço (`resultados/custo.md`).

Um modelo de linguagem grande resolve bem essa leitura: recebe a ementa e devolve, em formato
estruturado, se o recurso foi provido, se o dano moral foi reconhecido, qual o valor e de que
setor é a empresa. O problema é o custo e o sigilo. Pelas APIs comerciais, processar 1.000 ementas
custa de R$ 0,63 a R$ 50,08 conforme o modelo, e o texto sai da máquina do escritório. Rodar um
modelo grande no próprio computador evita isso, mas exige uma placa de vídeo que nem todo
escritório tem.

O projeto parte de uma pergunta de engenharia reversa: **dá para copiar o comportamento de um
modelo grande só perguntando a ele, sem acesso aos pesos?** Essa técnica, chamada extração de
modelo, foi mostrada primeiro em modelos oferecidos como serviço (TRAMÈR et al., 2016) e depois em
modelos de linguagem (KRISHNA et al., 2020). Tratamos o modelo grande como uma caixa-preta, o
**professor** (Qwen2.5 com 7,6 bilhões de parâmetros, rodando localmente no Ollama), e usamos
apenas as respostas dele para treinar um modelo 15 vezes menor, o **aluno** (Qwen2.5 com 0,5
bilhão de parâmetros, ajustado com LoRA). O aluno extrai os mesmos quatro campos de uma ementa e
roda no computador da equipe.

O trabalho conta essa história em três partes. Na primeira, **copiar**, medimos quanto do
comportamento do professor o aluno reproduz com 50, 150 e 400 consultas, se escolher melhor as
ementas consultadas ajuda e se um pouco de conhecimento do domínio faz o aluno superar o
professor. Na segunda, **defender**, olhamos o outro lado: como provar que um modelo foi copiado
(o aluno herda os erros do professor) e o que a cópia vaza do treino, com frases secretas
inseridas de propósito, um cuidado que a LGPD torna obrigatório quando os textos têm dados de
pessoas. Na terceira, **usar**, entregamos o aluno como uma aplicação web que extrai uma ementa
colada, um PDF ou um lote, e um painel de jurimetria com as ementas do recorte que ficaram fora da
amostra.

Os resultados principais estão na seção 6. Com 400 consultas, o aluno devolve exatamente a mesma
resposta que o professor, nos quatro campos, em 70 das 100 ementas de teste, contra 8 do modelo
sem treino. Quando trocamos, nas respostas de treino, o setor apontado pelo professor pelo setor do
assunto oficial do tribunal, o aluno acerta o setor oficial em 93 das 100 ementas, enquanto o
professor acerta 81. E o aluno extrai 1.000 ementas em cerca de 40 minutos no computador da
equipe, gastando 5 centavos de energia da placa de vídeo.

[Previsões dos alunos](../../data/processed/predicoes/) ·
[Respostas do professor](../../data/processed/rotulos_professor.jsonl) ·
[Custo](../../resultados/custo.md)
