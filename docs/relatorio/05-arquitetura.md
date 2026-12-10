## Proposta e modelagem do sistema

O sistema tem quatro camadas, ligadas por arquivos com formato fixo. Cada arquivo que passa de uma
camada para outra é conferido por um validador (`python -m destila.contrato validar`), que recusa
qualquer linha fora do formato. Assim as três frentes trabalharam em paralelo, cada uma com dados
de exemplo, sem esperar a anterior terminar.

```text
 Dados                Caixa-preta              Modelo                   Aplicação
 RepoJus (TJSP)  ──►  professor           ──►  aluno               ──►  API FastAPI ──► tela web
 500 ementas          Qwen2.5 7,6B             Qwen2.5 0,5B + LoRA      /api/extrair    extrator,
 + 2.116 para         no Ollama, só texto      GPU ou CPU               /api/lote       lote, painel
 jurimetria                                                             /api/jurimetria
                Avaliação e defesa: acerto, fidelidade, impressão digital, vazamento
```

Figura 1: camadas do sistema. Fonte: os autores.

### Dados

A camada de dados recorta o RepoJus e grava as ementas no formato `Documento`. O recorte, a
divisão entre consulta e teste e o gabarito estão na seção 4. Antes de ir a qualquer modelo, o
texto passa pela mesma limpeza (`texto_da_ementa`): no RepoJus, a maioria dos registros traz a
ementa duas vezes, então fica só a parte depois da marca "Ementa:"; ementas com mais de 4.000
caracteres perdem o meio, porque o começo diz o assunto e o fim diz o resultado.

### Caixa-preta: o professor

O professor é o Qwen2.5 de 7,6 bilhões de parâmetros, com licença Apache 2.0, rodando no Ollama no
computador da equipe (GTX 1660 Super com 6 GB). Ele é usado só por texto, como se fosse um serviço
pago: enviamos uma instrução com a ementa e guardamos a resposta, sem olhar os pesos. A instrução
(prompt p1, em `prompts/p1.txt`) é a mesma para o professor e para o aluno e pede um JSON com os
quatro campos. Usamos temperatura 0 e semente fixa para que a mesma ementa gere sempre a mesma
resposta, e cada consulta fica num cache, porque o número de consultas é o custo da cópia. Não
usamos APIs comerciais como professor: os termos de uso proíbem treinar outro modelo com as
respostas.

O professor respondeu às 500 ementas em JSON válido, em 6,1 segundos por ementa em média. Cada
resposta é lida por `interpretar_resposta`, que aceita o JSON mesmo cercado de texto e normaliza
os valores, e conferida pelo esquema `Extracao`.

| Campo | Valores |
|---|---|
| `resultado` | `provido`, `parcialmente_provido`, `nao_provido`, `nao_conhecido`, `outro` |
| `dano_moral_reconhecido` | sim, não ou vazio quando a ementa não fala |
| `valor_dano_moral` | valor final em reais, depois do recurso, ou vazio |
| `segmento` | `banco_financeira`, `telecom`, `transporte_aereo`, `energia_saneamento`, `plano_saude`, `seguro`, `outro` |

Tabela 1: esquema de extração. Fonte: `src/destila/contrato.py`.

Além de validar o formato, o sistema gera alertas para revisão humana quando os campos se
contradizem, por exemplo um valor de indenização com o dano moral não reconhecido.

### Modelo: o aluno

O aluno é o Qwen2.5 de 0,5 bilhão de parâmetros, 15 vezes menor que o professor. Ele aprende só
com os pares de ementa e resposta do professor, a destilação no nível da sequência de Kim e Rush
(2016). Em vez de ajustar todos os pesos, treinamos matrizes pequenas acrescentadas às camadas de
atenção e às camadas densas (LoRA, com posto 16), o que coube na placa de 6 GB: 3 épocas, taxa de
aprendizado 0,0002, perda calculada só na resposta. Os treinos de 50, 150 e 400 exemplos levaram
14, 40 e 108 minutos (`data/processed/treino_resumo.json`).

O mesmo comando (`python -m destila.aluno.treino --variante ...`) treina as variações usadas nos
experimentos:

| Variante | O que muda no treino |
|---|---|
| `saida` (sorteio) | 50, 150 ou 400 ementas sorteadas |
| `div` | 50 ou 150 ementas escolhidas por diversidade de texto (lista da Frente C) |
| `corrigido` | as 400, com o setor do professor trocado pelo setor do assunto oficial do tribunal |
| `completa` | as 400 mais 10 ementas fictícias com uma frase secreta cada, repetidas 3 vezes; a perda conta a ementa e a resposta |

Tabela 2: variantes do aluno. Fonte: `src/destila/aluno/treino.py`.

### Aplicação

A aplicação é uma API em FastAPI que também serve a tela, feita em HTML, CSS e JavaScript sem etapa
de construção. Ela roda no computador com `python -m destila.api`, carrega o aluno de 400 exemplos
na GPU, ou na CPU quando não há placa, e só atende pedidos vindos do próprio computador, então a
ementa não sai da máquina. A tela do extrator aceita a ementa colada ou um arquivo TXT ou PDF de
até 2 MB, de onde o texto é tirado com o `pypdf`. Antes de ir ao aluno, o texto passa pela mesma
limpeza do treino (`texto_da_ementa`).

A rota `/api/extrair` (e `/api/extrair/arquivo`, para o arquivo) devolve os quatro campos, os
alertas, o tempo e os trechos do texto que justificam cada campo. Os trechos são encontrados por
regras, sem modelo: a frase do resultado, a frase do dano moral, o valor em reais igual ao extraído
e as palavras do setor. Quando o aluno não devolve um JSON válido, os campos vêm vazios com um
alerta, em vez de um erro. Com o Ollama ligado, uma opção da tela pede a mesma extração ao
professor e mostra a resposta dele junto com a do aluno, o que deixa a cópia visível na
demonstração. Os testes da API usam um aluno falso, para não carregar o modelo.

As rotas `/api/lote`, que recebe um CSV com até 200 ementas e devolve outro CSV com os campos, e
`/api/jurimetria`, que alimenta o painel com os agregados das 2.116 ementas do corpus de
jurimetria extraídas pelo aluno, completam a aplicação. O contrato completo está em `docs/api.md`
e a implementação na seção 7.
<!-- conferir lote e painel com a A6 antes de fechar -->

### Avaliação e defesa

A avaliação compara as previsões de cada aluno com o professor (fidelidade) e com o gabarito
(acerto), campo a campo, como propõem Jagielski et al. (2020). A impressão digital usa a mesma
ideia pelo avesso: se o aluno erra exatamente onde o professor erra, mais do que um modelo
independente erraria, isso é evidência de cópia. O teste de vazamento compara o comportamento do
aluno em ementas vistas e não vistas no treino (pertencimento, SHOKRI et al., 2017) e verifica se
o aluno `completa` completa as frases secretas a partir do começo delas (CARLINI et al., 2019). Os
resultados estão na seção 6.

### Quadro de engenharia reversa

O quadro da Parte IV foi atualizado com as partes acrescentadas na fase 2. Cada item começa de uma
solução que já existe e reconstrói a função dela observando o que ela produz por fora.

| # | Parte | Solução de referência | Como a engenharia reversa foi aplicada | Situação |
|---|---|---|---|---|
| 1 | Corpus e recorte | portais de jurisprudência e o RepoJus | examinamos os registros sem documentação do que cada tribunal entrega; no TJSP só há a ementa, e o esquema foi redesenhado a partir disso | pronto: 500 ementas |
| 2 | Esquema e validação | sistemas processuais que conferem o número único do CNJ | reconstruímos a regra do dígito verificador a partir da Resolução nº 65/2008 do CNJ (BRASIL, 2008) | pronto, com testes |
| 3 | Gabarito | bases anotadas como o LeNER-Br (ARAUJO et al., 2018) | setor pelo assunto oficial, resultado sugerido por regras do padrão de escrita, tudo revisado à mão | pronto: 100 ementas revisadas à mão |
| 4 | Consulta ao professor | serviços de IA por API, que só mostram entrada e saída; o Alpaca (TAORI et al., 2023) imitou um modelo da OpenAI com 52 mil respostas | o Qwen2.5-7B é usado só por texto, cada consulta é registrada | pronto: 500 de 500 em JSON válido |
| 5 | Aluno | destilação, como o DistilBERT (SANH et al., 2019) e o Alpaca | o aluno aprende só com os pares ementa e resposta, com 50, 150 e 400 exemplos | pronto: igual ao professor em 8, 60, 67 e 70 de 100 |
| 6 | Escolha das consultas | aprendizado ativo por cobertura (SENER; SAVARESE, 2018) e escolha de consultas (OREKONDY; SCHIELE; FRITZ, 2019) | ementas escolhidas por diversidade de texto (TF-IDF e k-means) em vez de sorteio | pronto: 33 e 66 de 100, contra 60 e 67 do sorteio |
| 7 | Aluno com conhecimento do domínio | o próprio professor, que erra o setor | o setor das respostas de treino vem do assunto oficial do tribunal | pronto: setor oficial em 93 de 100, professor 81 |
| 8 | Avaliação | acerto e fidelidade de Jagielski et al. (2020) | fidelidade mede a cópia; acerto mostra se ela serve | pronto: com 400 consultas, fidelidade média de 91% e acerto de 87% nos 4 campos |
| 9 | Impressão digital | a fidelidade nos erros: uma cópia fiel herda os erros do original | comparamos onde o aluno e o professor erram juntos | pronto: fora o setor, o aluno de 400 repete 58% dos erros do professor; o modelo base, 12,5% |
| 10 | Vazamento | pertencimento (SHOKRI et al., 2017) e canários (CARLINI et al., 2019) | as mesmas técnicas apontadas para o nosso aluno, com frases secretas inventadas | pronto: pertencimento com AUC de 0,84 no `completa` e 0,49 no `saida`; nenhuma das 10 frases secretas revelada |
| 11 | Aplicação web e painel | serviços de jurimetria na nuvem (Turivius, Predictus, Data Lawyer) | reproduzimos a função principal (texto entra, campos saem) com um modelo que roda na máquina do escritório | extrator pronto; lote e painel em andamento |
| 12 | Custo | preços de tabela das APIs comerciais | medimos tempo e energia do aluno e do professor no computador | pronto: R$ 0,05 contra R$ 12 a R$ 50 por 1.000 ementas |

Tabela 3: partes do projeto e a engenharia reversa aplicada. Situação em 09/12/2026. Fonte: os
autores, a partir de `data/processed/` e `resultados/`.

As linhas 4, 5 e 10 concentram o estudo. Na 4, a engenharia reversa é feita sobre o comportamento
de um modelo fechado. Na 5, ela produz a cópia. Na 10, ela se volta contra a própria cópia, para
saber se o modelo que construímos carrega os textos usados para criá-lo.
