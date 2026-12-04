# Viabilidade e custo (B6)

Quanto custa extrair os 4 campos de **1.000 ementas** em cada cenário. Números de 04/12/2026,
gerados por `python -m destila.aluno.custo` (código em `src/destila/aluno/custo.py`, com as
fontes de cada constante).

| Cenário | Tempo (h) | Energia da GPU (kWh) | Custo (R$) |
|---|---|---|---|
| Aluno 0,5B no PC, GPU | 0,67 | 0,049 | 0,05 |
| Aluno 0,5B no PC, só CPU | 2,11 | n/m | n/m |
| Professor 7,6B no PC (Ollama), GPU | 1,69 | 0,123 | 0,13 |
| API OpenAI gpt-6.2-astra | n/a | n/a | 50,08 |
| API Anthropic Claude Opus 5.5 | n/a | n/a | 25,04 |
| API Anthropic Claude Sonnet 5.5 | n/a | n/a | 12,52 |
| API Google Gemini 3.8 Flash | n/a | n/a | 4,69 |
| API Anthropic Claude Haiku 5.5 | n/a | n/a | 0,63 |
| API OpenAI gpt-6-luna | n/a | n/a | 0,63 |

n/m: não medido. n/a: não se aplica.

## Leitura

- No PC, o aluno extrai 1.000 ementas em 40 minutos por cerca de **5 centavos** de energia da
  placa. O professor leva 2,5 vezes mais tempo e gasta 2,5 vezes mais energia.
- Em CPU, sem placa de vídeo, o aluno faz as mesmas 1.000 em 2 horas. Serve para um escritório
  sem GPU.
- Uma API de modelo grande custa de R$ 12 a R$ 50 por 1.000 ementas. Os modelos pequenos das APIs
  custam R$ 0,63, perto do aluno, mas o texto da ementa sai da máquina (sigilo e LGPD) e o preço
  muda sem aviso (o Gemini 3.8 Flash dobra em 01/01/2027).
- **A placa se paga rápido.** Uma GTX 1660 Super nova custa R$ 1.500. Contra o Sonnet 5.5, ela se
  paga em cerca de 120 mil ementas; contra o Opus 5.5, em 60 mil. Contra as APIs mais baratas
  (R$ 0,63), só depois de 2,6 milhões.

Esta tabela compara custo, não qualidade: não medimos o acerto das APIs comerciais, porque os
termos de uso proíbem usar as respostas para treinar outro modelo e o projeto não as chama.

## Como medimos

| Item | Valor | Fonte |
|---|---|---|
| Aluno, GPU | 2,43 s por ementa | média de `latencia_s` nas 100 previsões de `aluno-q05-0400-saida` (lote de 8) |
| Aluno, só CPU | 7,6 s por ementa | `python -m destila.aluno.custo medir aluno-cpu 8` com `CUDA_VISIBLE_DEVICES=-1` (Ryzen 5 5600) |
| Professor | 6,09 s por ementa | média de `segundos` nas 500 respostas de `rotulos_professor.jsonl` (B1) |
| Potência da GPU | 72,0 W (aluno) e 72,5 W (professor) | `medir aluno-gpu 40` e `medir professor 10`: `nvidia-smi` a cada 0,5 s |
| Tokens por ementa | 880 de entrada e 44 de saída | prompt p1 e resposta do professor nas 500 ementas, tokenizador do Qwen 2.5 |
| Tarifa | R$ 1,02872 por kWh | Copel, B1 residencial convencional com impostos (TE 0,41637 + TUSD 0,61235), sem bandeira, REH Aneel 3.592/2026, vigente de 24/06/2026 a 23/06/2027 ([Copel](https://www.copel.com/site/copel-distribuicao/tarifas-de-energia-eletrica/), lido em 04/12/2026) |
| Dólar | R$ 5,6934 | PTAX de venda de 04/12/2026 ([Banco Central, dados abertos](https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/)) |
| Preços das APIs | US$ por milhão de tokens: gpt-6.2-astra 8 e 40; gpt-6-luna 0,10 e 0,50; Opus 5.5 4 e 20; Sonnet 5.5 2 e 10; Haiku 5.5 0,10 e 0,50; Gemini 3.8 Flash 0,75 e 3,75 | [OpenAI](https://developers.openai.com/api/docs/pricing), [Anthropic](https://platform.claude.com/docs/en/about-claude/pricing) e [Google](https://aistudio.google.com/docs/pricing), preço padrão, lidos em 04/12/2026 |
| Placa | R$ 1.500 (nova, PCYES, Terabyte); mediana de 12 meses R$ 1.410 | [gpuprix](https://gpuprix.com/pt/brazil/gpus/geforce-gtx-1660-super), atualizado em 04/12/2026 |

**Limites.** A energia conta só a placa de vídeo: o resto do PC não foi medido (não temos medidor
de tomada). Mesmo que o PC inteiro gaste o triplo da placa, o aluno fica abaixo de R$ 0,20 por
1.000 ementas. A conta de tokens usa o tokenizador do Qwen; cada provedor tem o seu, então o custo
das APIs é aproximado. As APIs oferecem 50% de desconto no modo em lote, o que não muda a ordem de
grandeza.

## Mercado e potencial de uso

Já existem produtos de jurimetria no Brasil: a Turivius mostra taxas de procedência, fundamentos
mais citados e previsão de resultado sobre uma base que ela diz ter 130 milhões de decisões; a
Predictus vende consultas pré-pagas e planos recorrentes com previsão de resultado de processos; a
Data Lawyer oferece painéis por tribunal e análise preditiva; a Projuris tem o Deep Legal para
analisar a carteira de processos de um escritório. Nenhum deles publica preço: todos pedem
demonstração ou contato comercial (sites consultados em 04/12/2026: turivius.com,
predictus.inf.br, datalawyer.com.br, projuris.com.br).

A nossa proposta é outra: um modelo pequeno que roda no computador do próprio escritório, sem
mandar o texto para fora e por centavos a cada mil decisões. Quem mais ganha com isso é quem lida
com contencioso de massa, como bancos, seguradoras, planos de saúde e os escritórios que os
defendem, porque precisa classificar milhares de decisões parecidas para decidir quando fazer
acordo e quanto provisionar.
