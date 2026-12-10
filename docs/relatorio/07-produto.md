## Implementação do produto

### API e tela

A aplicação roda localmente. A API FastAPI serve a interface e informa o modelo
ativo, o dispositivo e a disponibilidade do professor em `/api/saude`. Em
`/api/extrair`, a pessoa cola uma ementa. Em `/api/extrair/arquivo`, envia um TXT
ou um PDF com texto selecionável. A resposta mostra o resultado do recurso, o
reconhecimento do dano moral, o valor da indenização, o segmento e o tempo de
extração. Regras localizam expressões e quantias compatíveis com os campos e
marcam suas posições no texto analisado. A tela também indica inconsistências.
[Contrato da API](../api.md)

Na aba Lote, `/api/lote` lê um CSV UTF-8 com até 200 ementas. A tela mostra o
progresso do envio e indica quando o processamento termina. O CSV baixado traz
uma linha por ementa, com os quatro campos, a validade do JSON e os alertas. A aba
Como funciona mostra as camadas do sistema e a curva de acerto e fidelidade por
quantidade de consultas, alimentada por `/api/metricas`.
[Métricas da avaliação](../../resultados/metricas.csv)

![Extrator com os quatro campos e os trechos destacados](figuras/extrator.jpg)

Figura 8: extração de uma ementa de transporte aéreo do conjunto de teste pelo aluno de 400
consultas, na GPU, em 5,6 s, com os trechos que justificam cada campo. Fonte: captura da aplicação
Destila Jus.

### Painel de jurimetria

`/api/jurimetria` serve os agregados de 2.116 ementas processadas pelo aluno da
demonstração. O painel mostra a contagem por segmento, resultado do recurso,
faixa de indenização e órgãos julgadores mais frequentes, além do valor mediano
da indenização e da taxa de dano moral reconhecido em cada segmento. O cálculo usa os
campos presentes nas previsões válidas. As distribuições descrevem o recorte do
projeto e estão sujeitas aos erros de classificação do aluno.

O aluno classificou 1.164 ementas como banco ou financeira, o segmento mais
frequente. Entre os resultados do recurso, previu 952 não providos e 928
parcialmente providos. Nas previsões com valor utilizável, a maior mediana por
segmento foi de R$ 10.000 em planos de saúde. O painel mostra a mediana, e não a
média, porque um único valor absurdo do aluno, R$ 10 milhões, eleva a média de
energia e saneamento a R$ 183 mil, enquanto a mediana do segmento é de R$ 5.000. O dano
moral foi reconhecido com mais frequência em transporte aéreo, em 80% das
previsões que informam esse campo.
[Agregados do painel](../../resultados/jurimetria.json)

![Painel do Destila Jus com as distribuições do corpus](figuras/jurimetria-demo.jpg)

Figura 9: painel com as previsões já geradas pelo aluno nas 2.116 ementas. Fonte: captura da
aplicação Destila Jus.

### Viabilidade e custo

Para saber se o aluno se sustenta como produto, calculamos quanto custa extrair os quatro campos de
1.000 ementas em cada caminho possível. No computador da equipe, o tempo vem da latência medida nas
previsões e a energia vem da potência da placa, lida pelo `nvidia-smi` durante a extração e
multiplicada pela tarifa residencial da Copel. Nas APIs comerciais, o custo é o preço de tabela por
milhão de tokens aplicado aos 880 tokens de entrada e 44 de saída que uma ementa gasta, em média,
com o prompt p1.

| Caminho | Tempo para 1.000 ementas | Custo (R$) |
|---|---|---:|
| Aluno 0,5B no PC, com GPU | 40 min | 0,05 |
| Aluno 0,5B no PC, só CPU | 2 h 7 min | n/m |
| Professor 7,6B no PC (Ollama), com GPU | 1 h 41 min | 0,13 |
| API Anthropic Claude Haiku 5.5 | n/a | 0,63 |
| API OpenAI gpt-6-luna | n/a | 0,63 |
| API Google Gemini 3.8 Flash | n/a | 4,69 |
| API Anthropic Claude Sonnet 5.5 | n/a | 12,52 |
| API Anthropic Claude Opus 5.5 | n/a | 25,04 |
| API OpenAI gpt-6.2-astra | n/a | 50,08 |

Tabela 1: custo de extrair 1.000 ementas. No PC, o custo é só a energia da placa de vídeo, a
R$ 1,02872 por kWh; nas APIs, preço padrão convertido pelo dólar PTAX de R$ 5,6934, ambos de
04/12/2026. n/m: não medido; n/a: não se aplica. Fonte: `resultados/custo.md`.

No PC, o aluno faz as 1.000 ementas em 40 minutos com 5 centavos de energia, 2,5 vezes mais rápido
que o professor. Sem placa de vídeo, só na CPU, leva pouco mais de duas horas, o que ainda serve a
um escritório que não tem GPU. As APIs de modelos grandes cobram de R$ 12,52 a R$ 50,08 pelo mesmo
trabalho. As de modelos pequenos cobram R$ 0,63, perto do aluno, mas o texto da decisão sai da
máquina, o que pesa quando a ementa traz dados de pessoas (LGPD), e o preço muda quando o
fornecedor quer: o do Gemini 3.8 Flash dobra em 01/01/2027.

O hardware também custa pouco. Uma GTX 1660 Super nova saía por R$ 1.500 em 04/12/2026. Contra o
Claude Sonnet 5.5, a placa se paga em cerca de 120 mil ementas; contra o Opus 5.5, em 60 mil.
Contra as APIs mais baratas, só depois de 2,6 milhões, e aí o motivo para rodar o aluno em casa é
o sigilo, não o preço.

A conta tem limites. A energia mede só a placa de vídeo, porque não tínhamos medidor de tomada;
mesmo que o computador inteiro gaste o triplo, o aluno fica abaixo de R$ 0,20 por 1.000 ementas.
Os tokens foram contados com o tokenizador do Qwen, e cada fornecedor usa o seu, então o custo das
APIs é aproximado. A tabela também compara custo, não qualidade: não medimos o acerto das APIs
comerciais, porque os termos de uso proíbem usar as respostas para treinar outro modelo e o
projeto não as chama.

Já existem empresas de jurimetria no Brasil. A Turivius, a Predictus, a Data Lawyer e a Projuris,
com o Deep Legal, oferecem taxas de procedência, previsão de resultado e painéis por tribunal, e
nenhuma publica preço: todas pedem demonstração ou contato comercial (sites consultados em
04/12/2026). A nossa proposta é outra, um modelo pequeno que roda no computador do próprio
escritório, sem mandar o texto para fora, por centavos a cada mil decisões. Quem mais ganha com
isso é o contencioso de massa, como bancos, seguradoras, planos de saúde e os escritórios que os
defendem, que precisam classificar milhares de decisões parecidas para decidir quando fazer acordo
e quanto provisionar.
