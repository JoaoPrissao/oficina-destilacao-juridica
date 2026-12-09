## Implementação do produto

### API e tela

<!-- A escrever pelo João Victor (Frente A) até qui 10/12: o que a API faz em cada rota, a tela do
extrator (ementa colada, TXT e PDF, trechos de evidência) e a aba Lote. -->

### Painel de jurimetria

<!-- A escrever pelo João Victor (Frente A) até qui 10/12, depois da A6: o que o painel mostra
sobre as 2.116 ementas do corpus de jurimetria e três leituras dele, a partir de
`resultados/jurimetria.json`. -->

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
