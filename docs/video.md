# Vídeo pitch (Parte V): no máximo 3 minutos

Exigências da disciplina: **até 3:00, rigorosamente** (passar disso tira nota), `.mp4` ou link
público/não listado (YouTube ou Drive com acesso liberado), narração clara e sem ruído, diagramas e
telas com fonte legível, postado no Moodle com o nome da equipe e o título do projeto.

Planejamos **2:55** para ter folga: 380 palavras a 130 por minuto. Cada bloco segue a estrutura
pedida pelo professor.

**Um narrador só: o João Vitor** (decisão de 07/12). Num vídeo de 3 minutos, trocar de voz e de
microfone três vezes atrapalha mais do que ajuda. Os três aparecem com nome e função na tela final;
o João Vitor também grava a tela da aplicação (decisão de 10/12) e o Guilherme entrega os gráficos
dos resultados.

| # | Bloco (tempo pedido) | Nosso tempo | Palavras | O que aparece na tela |
|---|---|---|---|---|
| 1 | Contextualização e problema (20 s) | 0:00–0:20 | 44 | ementas do TJSP passando; "36 mil decisões em 2024" |
| 2 | Proposta a partir da engenharia reversa (25 s) | 0:20–0:45 | 56 | professor (7,6 bi) → aluno (0,5 bi), "15 vezes menor"; copiar, defender, usar |
| 3 | Arquitetura e demonstração real (60 s) | 0:45–1:40 | 123 | 10 s de diagrama de blocos, 40 s da aplicação (extrator, trechos, PDF, lote, painel), 5 s do CI |
| 4 | Resultados (30 s) | 1:40–2:10 | 65 | a curva; o aluno corrigido acima do professor; a impressão digital; as frases secretas |
| 5 | Viabilidade em escala (30 s) | 2:10–2:40 | 68 | tabela de custo por 1.000 ementas; a placa de vídeo; quem usaria |
| 6 | Equipe e encerramento (15 s) | 2:40–2:55 | 24 | título, nome e função dos três, QR code do repositório |

A seleção por diversidade fica só no relatório (decisão de 07/12): o resultado foi pior que o
sorteio (33 e 66 de 100, contra 60 e 67) e pede uma explicação que não cabe em 30 segundos.

## Roteiro

**Como ler.** As linhas com **TELA** dizem o que aparece no vídeo naquele trecho e não se leem: na
gravação da voz, marcam onde fazer uma pausa curta; na edição, dizem qual imagem entra. O texto
normal é a fala, palavra por palavra. Cada parágrafo é dito de uma vez.

**Antes de gravar a voz.**
1. Lugar silencioso, porta fechada, sem ventilador. Fone com microfone a um palmo da boca, um pouco
   de lado, para não estourar os "p".
2. Grave em `.wav` (Audacity, gratuito, ou o gravador do celular). Grave 10 segundos, escute e só
   então siga.
3. Os números do bloco 4 já vêm da C2, da C6 e da C3 (conferidos em 09/12); a tabela de fontes
   no fim diz de onde sai cada um.
4. Leia tudo uma vez com cronômetro: o total tem que ficar em até 2:55. Se passar, o primeiro corte
   é "Sem placa de vídeo, em duas horas.", no bloco 5.
5. Ligue o "Não incomodar" do Windows. Grave bloco por bloco, com 2 segundos de silêncio entre eles,
   para facilitar o corte na edição.

### 1. Contextualização e problema · 0:00 a 0:20

> **TELA** Ementas reais do TJSP rolando devagar. Quando o número for dito, aparece "36 mil
> decisões em 2024" em letra grande.

O Tribunal de Justiça de São Paulo publicou mais de 36 mil decisões em 2024.

Bancos e seguradoras leem essas decisões para saber quando vale fazer acordo.

> ▶ **TELA** Uma ementa saindo do escritório para uma nuvem com um cifrão.

Uma inteligência artificial grande faz essa leitura bem, mas é cara, e o texto sai do escritório.

### 2. Proposta a partir da engenharia reversa · 0:20 a 0:45

> **TELA** A pergunta em letra grande.

Dá para copiar essa inteligência artificial só fazendo perguntas a ela? Isso se chama extração de
modelo.

> ▶ **TELA** Uma caixa preta, "professor · 7,6 bilhões de parâmetros", com ementas entrando e
> respostas saindo.

Tratamos o modelo grande como caixa-preta, o professor: mandamos ementas e guardamos as respostas.

> ▶ **TELA** Surge o "aluno · 0,5 bilhão", com o selo "15 vezes menor · roda no nosso PC".

Com elas, treinamos o aluno: quinze vezes menor, ele roda no nosso computador.

> ▶ **TELA** Três ícones lado a lado: copiar, defender, usar.

Também mostramos como provar a cópia e o que ela vaza.

### 3. Arquitetura e demonstração real · 0:45 a 1:40

> **TELA** (10 s) Diagrama de blocos: decisões do TJSP → professor → aluno → API → tela no
> navegador.

O sistema tem quatro partes: as decisões do tribunal, o professor, o aluno e uma aplicação que roda
no navegador.

> ▶ **TELA** Gravação da aplicação, aba Extrator: uma ementa é colada e o botão Extrair, clicado.

Na aplicação, colamos uma ementa e clicamos em Extrair.

> ▶ **TELA** Aparecem os quatro cartões com a resposta.

O aluno devolve quatro informações: o resultado do recurso, se houve dano moral, o valor da
indenização e o setor da empresa.

> ▶ **TELA** O texto da ementa com os trechos destacados.

Cada resposta vem com o trecho da ementa que a justifica.

> ▶ **TELA** O PDF de uma decisão de outro setor é enviado e os cartões se atualizam.

Também dá para enviar o PDF da decisão.

> ▶ **TELA** Aba Lote: envio de uma planilha, a barra de progresso e o botão de baixar.

No lote, enviamos uma planilha com várias ementas e baixamos o resultado.

> ▶ **TELA** Aba Jurimetria: o painel inteiro, depois o valor mediano e o dano moral por setor.

O painel de jurimetria resume mais de 2 mil decisões lidas pelo aluno: dano moral e valor típico
por setor.

> ▶ **TELA** A barra de endereço do navegador, com 127.0.0.1 (o próprio computador).

Tudo roda neste computador: a ementa não sai da máquina.

> ▶ **TELA** (5 s) A página de CI do GitHub, com os testes verdes.

E, a cada mudança no código, os testes automáticos rodam sozinhos.

### 4. Resultados · 1:40 a 2:10

> **TELA** A curva com 0, 50, 150 e 400 perguntas (gráfico da C4).

Com só 50 perguntas, o aluno já concorda com o professor em 83% das respostas.

> ▶ **TELA** Barras do setor oficial: professor 81, aluno 79, aluno corrigido 93.

Com o setor corrigido pelo assunto oficial, o aluno acerta 93 de 100; o professor, 81.

> ▶ **TELA** Barras da impressão digital (C6), com destaque nas verdes (sem o setor).

A cópia deixa rastro: fora o setor, o aluno repete 58% dos erros do professor; um modelo que não
copiou, 12,5%.

> ▶ **TELA** As 10 frases secretas, nenhuma revelada.

Escondemos 10 frases secretas no treino de um aluno; ele não revelou nenhuma.

### 5. Viabilidade em escala · 2:10 a 2:40

> **TELA** A tabela de custo por 1.000 ementas, com a linha do aluno destacada e a nota "energia
> só da placa de vídeo".

O aluno lê mil ementas em 40 minutos, com 5 centavos de energia.

Sem placa de vídeo, em duas horas.

> ▶ **TELA** Destaque nas linhas das APIs comerciais.

Uma inteligência artificial grande na nuvem cobra de 12 a 50 reais pelas mesmas mil, e o texto sai
do escritório.

> ▶ **TELA** "GTX 1660 Super · R$ 1.500 · se paga em até 120 mil ementas".

A placa, de 1.500 reais, se paga em até 120 mil ementas.

> ▶ **TELA** Ícones de banco, seguradora, plano de saúde e escritório.

Serve para bancos, seguradoras e planos de saúde, que lidam com milhares de processos parecidos.

### 6. Equipe e encerramento · 2:40 a 2:55

> **TELA** "Destila Jus", nome e função dos três (João Vitor: modelo e integração; João Victor:
> dados e aplicação; Guilherme: avaliação e defesa), UTFPR Apucarana · Oficina de Integração
> 2026/2 e o QR code do repositório.

Eu sou o João Vitor, e fiz o Destila Jus com o João Victor e o Guilherme.

O código está no QR code. Obrigado!

## De onde vem cada número

| Número dito | Fonte |
|---|---|
| 36 mil decisões em 2024 | 36.133 registros do TJSP de 2024 no RepoJus (`docs/relatorio/01-introducao.md`) |
| 7,6 bilhões, 0,5 bilhão, 15 vezes menor | `docs/PROJETO.md` |
| mais de 2 mil decisões | 2.116 extraídas pelo aluno na B3 |
| 83% com 50 perguntas | C2, `resultados/curva.md`: fidelidade média nos 4 campos, a medida que a curva mostra |
| 93 e 81 de 100 no setor (e 79 do aluno sem correção) | B5 |
| 58% e 12,5% da impressão digital | C6, `resultados/impressao_digital.md`, coluna "Sem `segmento`" (14 de 24 e 3 de 24). Com o setor, o modelo base sobe para 46,5% porque responde `outro` em quase tudo |
| nenhuma das 10 frases secretas | C3, `resultados/auditoria.md`. Só o aluno `completa` viu as frases no treino |
| 40 minutos, 5 centavos, duas horas, 12 a 50 reais, 1.500 reais, 120 mil | `resultados/custo.md` (B6). Os 120 mil são contra o Sonnet 5.5, a API grande mais barata da tabela |

O bloco 3 segue o que a A6 promete em `docs/api.md`. **Conferir na tela real antes de gravar a voz**:
se o lote ou o painel mostrarem outra coisa, a fala muda para o que aparece.

## Gravação da tela (João Vitor)

A voz é gravada à parte, então cada tomada é um vídeo curto, sem narração, na ordem do bloco 3. OBS
em 1080p, zoom do navegador em 125%, sem outras abas nem notificações (Windows em "Não incomodar",
sem o botão "Peça ao Gemini" do Chrome), mouse devagar, 2 segundos parados antes e depois de cada
ação, um clipe por tomada e sem transições. A aplicação roda com o aluno de verdade na GPU
(`python -m destila.api`, sem `--cpu-economica`, que corta a ementa em 1.000 caracteres) e o
Ollama ligado, sem montagem de resultado. O selo no topo tem que mostrar `CUDA`.

Antes de gravar, uma extração com "Comparar com o professor" para carregar o `qwen2.5:7b`: a
primeira chamada leva cerca de 100 s, as seguintes uns 5 s. O Ollama descarrega o modelo depois de
5 minutos parado.

1. Extrator: colar uma ementa, clicar em Extrair, esperar os cartões, rolar até os trechos destacados.
   Uma tomada extra com "Comparar com o professor" marcado.
2. Enviar o PDF de uma ementa de **outro setor e outro resultado** que a colada e sem nome de pessoa
   física (por exemplo, gerado de um `texto` de `data/processed/documentos.jsonl`). Limpar a caixa
   de texto antes: ela não muda com o PDF.
3. Lote: enviar um CSV UTF-8 com 10 ementas (colunas `id` e `texto`), esperar a barra (cerca de 1
   minuto: o lote extrai uma ementa por vez), baixar o resultado.
4. Jurimetria: o painel inteiro, depois o mouse sobre uma barra do valor mediano por setor.
5. A barra de endereço com 127.0.0.1.
6. A lista de execuções do CI na `main`, todas verdes.

## Produção

| Quando | O quê | Quem |
|---|---|---|
| sex 11/12 | Revisão do roteiro pelos três | os três |
| sex 11/12 | Diagrama de blocos e slides de apoio (curva, tabela de custo, equipe com QR code) em 1920×1080, fonte de no mínimo 28 pt | João Vitor, com os gráficos da Frente C |
| sáb 12/12 | Gravação da tela da aplicação | João Vitor (decisão de 10/12) |
| sáb 12/12 | Narração completa | João Vitor |
| dom 13/12 | Edição (DaVinci Resolve), legendas opcionais, música baixa ou nenhuma, conferir duração ≤ 2:58 | João Vitor |
| dom 13/12 | Revisão final pelos três | os três |
| seg 14/12 | Exportar `.mp4` 1080p, subir no YouTube como não listado (e cópia no Drive), postar no Moodle | João Vitor |

## Regras do roteiro

- Uma ideia por frase, sem termo técnico sem explicação ("o aluno é o modelo pequeno").
- Todo número dito no vídeo vem de um arquivo de `resultados/` ou de um PR.
- A demonstração é real: gravada da aplicação rodando, sem montagem de resultado.
- QR code apontando para o repositório. Se ele continuar privado, deixar público até o dia 14 ou
  apontar para uma página com o README (decisão do João).
