## Considerações finais e etapas futuras

A pergunta do projeto era se dá para copiar o comportamento de um modelo grande só perguntando a
ele. Na tarefa que escolhemos, dá, e com poucas perguntas. Com 50 consultas ao professor, o aluno,
15 vezes menor, passou de 47,00% para 84,50% de acerto médio nos quatro campos. Com 400, chegou a
87,00%, perto dos 89,25% do professor, e concordou com ele em 91,00% dos campos (Tabela 1 da
seção 6). Quase todo o ganho veio das primeiras 50 respostas. As outras 350 deixaram o aluno mais
parecido com o professor, inclusive nos erros.

### O que o projeto mostrou

O resultado mais útil para o produto foi o do aluno com o setor corrigido. Trocamos, nas respostas
de treino, o setor indicado pelo professor pelo setor do assunto oficial do tribunal, e o aluno
passou a acertar o setor em 93 de 100 ementas, contra 81 do professor, com 92,00% de acerto médio.
A cópia não precisa herdar os limites do original quando existe uma fonte melhor para um dos
campos, e no TJSP essa fonte já vem no próprio registro.

A escolha das ementas por diversidade de texto, que deveria economizar consultas, não ajudou. Com 50
consultas ficou abaixo do sorteio (73,25% contra 84,50%), e com 150 ficou praticamente igual. O
problema estava na lista: a de 50 por diversidade tinha 12 casos de dano
moral negado, contra 21 no sorteio, e o aluno treinado com ela aprendeu a responder "sem menção".
Com um orçamento tão pequeno, o equilíbrio entre as respostas pesou mais do que a variedade dos
textos.

Na defesa, os dois testes deram respostas claras. A impressão digital serve como prova de cópia:
fora o setor, o aluno de 400 consultas repete 58,3% dos erros do professor, e o modelo sem treino
repete 12,5%. Já o vazamento depende de como o aluno é treinado. Treinado só na resposta, ele não
deixa sinal de pertencimento (AUC de 0,49, a mesma do modelo sem treino). Treinado na ementa
inteira, deixa (AUC de 0,84), ainda que não tenha revelado nenhuma das 10 frases secretas. Por isso
a aplicação usa o aluno treinado só na resposta.

Como produto, o aluno roda no computador do escritório e extrai 1.000 ementas em 40 minutos, com 5
centavos de energia da placa de vídeo, ou em pouco mais de duas horas sem placa. As APIs de modelos
grandes cobram de R$ 12,52 a R$ 50,08 pelo mesmo trabalho e recebem o texto da decisão (seção 7).

Aplicado às 2.116 ementas do corpus de jurimetria, o aluno desenha o perfil das apelações com
pedido de dano moral no TJSP de 2024: 1.164 ementas (55%) são de bancos e financeiras, e os
recursos se dividem quase igualmente entre não providos (952) e parcialmente providos (928). A
indenização mediana fica entre R$ 5.000 e R$ 7.000 na maioria dos setores, com a maior em planos de
saúde, R$ 10.000, e o dano moral é reconhecido com mais frequência em transporte aéreo, em 80% das
ementas em que o aluno informa esse campo (`resultados/jurimetria.json`).

### Limitações

Os números vêm de 100 ementas de teste, então cada ementa vale um ponto percentual, e 67 delas são
de bancos e financeiras (seção 4). Cada aluno foi treinado uma vez só, com uma semente. Diferenças
de um ou dois pontos, como a que separa os alunos de 150 e de 400 consultas (87,50% e 87,00%), cabem
no que outra semente poderia mudar, e não medimos essa variação. O gabarito foi revisado à mão por
uma pessoa, sem segunda anotação para medir a concordância.

Algumas conclusões valem menos do que os números sugerem. O aluno com o setor corrigido tem o maior
acerto, mas não passou pela auditoria de pertencimento, que rodamos só no `saida` e no `completa`.
A comparação entre diversidade e sorteio com 50 consultas fala daquela lista, com poucos casos de
dano moral negado, e não do método de seleção em geral. E o zero nas frases secretas não torna o
`completa` seguro: cada frase entrou só três vezes no treino, e a AUC de 0,84 mostra que ele
guardou as ementas que viu. O painel de jurimetria, por sua vez, mostra previsões do aluno, sem
gabarito para as 2.116 ementas. Em dois casos ele tomou o valor pedido como o valor fixado
(R$ 10 milhões e R$ 60 mil); o primeiro sozinho leva a média de energia e saneamento a R$ 183 mil,
e por isso o painel usa a mediana.

O escopo também é estreito. Professor e aluno são da mesma família, o Qwen2.5, com o mesmo
tokenizador, e não testamos copiar um professor de outra família. O recorte cobre um tribunal, um
ano e um tipo de caso: apelações cíveis do TJSP de 2024 com pedido de dano moral. O custo de
energia mede só a placa de vídeo, porque não tínhamos medidor de tomada.

### Etapas futuras

Antes de qualquer outra coisa, falta rodar a auditoria de pertencimento no aluno com o setor
corrigido. Se ele ficar no nível do `saida`, passa a ser o modelo da aplicação. Depois, repetir a
curva com outras sementes: cada rodada de 50, 150 e 400 consultas leva cerca de 2 h 40 min na placa
da equipe (seção 5), o que cabe numa noite. Na seleção das consultas, a diversidade pode ser
buscada dentro de cada resposta do professor, para que a lista mantenha a proporção de dano moral
negado que o sorteio já garante.

Fora do que medimos, ficaram a validação do esquema com advogados (seção 2) e uma segunda anotação
do gabarito, prevista na Parte II. Nos tribunais em que o RepoJus trouxer o acórdão completo, o
esquema de 11 campos da Parte II volta a ser possível, com perguntas que a ementa não responde. Por
último, copiar um professor de outra família, com outro tokenizador, mostraria se a cópia continua
tão barata quando os dois modelos não partem da mesma base.
