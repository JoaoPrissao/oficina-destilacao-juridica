# Projeto: destilação jurídica com auditoria de vazamento

Disciplina **Oficina de Integração** (Engenharia de Computação, UTFPR Apucarana), semestre 2026/2.
Equipe: João Vitor Prissão Oliveira (coordenação, Frente B), João Victor Silva de Lima (Frente A)
e Guilherme Rozzi Dicati (Frente C).

Este arquivo é a fonte da verdade sobre **o que** o projeto entrega. As tarefas de cada pessoa
estão em `docs/tarefas/`. O formato dos arquivos está em `docs/contrato-dados.md`.

## Em uma frase

Tratamos um modelo de linguagem de pesos abertos como caixa-preta (o **professor**), usamos as
respostas dele para treinar um modelo 15 vezes menor (o **aluno**) que extrai 4 informações de
ementas de acórdãos, e medimos quanto do comportamento foi copiado e quantas consultas isso custou.

## O que vamos vender na apresentação

> Dá para copiar um modelo de IA só fazendo perguntas a ele? Mostramos que sim, em pequena
> escala, num problema jurídico real, medimos quanto custa e discutimos o que isso significa
> para quem publica um modelo.

O professor disse que **a ideia bem apresentada vale mais que um produto completo**. O escopo
abaixo é o mínimo que sustenta essa história com números reais e uma demonstração ao vivo.

## Onde está a engenharia reversa

1. **Reconstruir o comportamento.** O professor é acessado só por texto: entra a ementa, sai um
   JSON. Com essas respostas treinamos o aluno. A pergunta é quantas consultas ao professor são
   precisas para o aluno reproduzir o comportamento dele (**fidelidade**) e acertar o gabarito
   (**acerto**).
2. **Tentar reconstruir o conteúdo (opcional).** Verificamos se o aluno "decorou" as ementas do
   treino, comparando o erro dele em ementas que viu e que não viu (inferência de pertencimento).

## Escopo final (27/11)

| Item | Plano de 17/11 | Escopo final |
|---|---|---|
| Documentos | 500 ementas (400 + 100) | igual, **pronto** (A1, PR #13) |
| Gabarito | 100 documentos de teste | igual: planilha pronta, revisão manual até sábado (A2) |
| Professor | `qwen2.5:7b` no Ollama | igual; **código pronto**, falta rodar (B1) |
| Aluno | 50, 150, 400 e a versão `completa` | **50, 150 e 400**, treinados no **Google Colab**; notebook pronto (B2) |
| Curva | 5 pontos | **4 pontos**: 0, 50, 150 e 400 consultas (C2) |
| Métricas | acerto e fidelidade | igual, **prontas** (C1, PR #14) |
| Auditoria | pertencimento e extração por prefixo, 2 versões | **pertencimento** no aluno de 400, **opcional** (C3) |
| Produto | linha de comando em CPU | **demonstração ao vivo** no notebook do Colab (B3) |
| Entrega | relatório e slides | **slides** (o principal) e relatório curto, reaproveitando a Parte IV |

Fora da entrega: a versão `completa` do aluno, a extração por prefixo, a linha de comando,
canários, API e tela.

## Fluxo

1. ~~Frente A extrai 500 ementas~~ (`data/processed/documentos.jsonl`): **feito**.
2. **Frente B** envia as 500 ao professor: `data/processed/rotulos_professor.jsonl`.
3. **Frente A** revisa o gabarito dos 100 documentos de teste: `data/processed/gabarito.jsonl`.
4. **Frente B** treina o aluno no Colab com 50, 150 e 400 rótulos e gera as previsões dos 4 modelos
   (com o modelo sem treino) nos 100 de teste: `data/processed/predicoes/<modelo_id>.jsonl`.
5. **Frente C** calcula acerto e fidelidade e desenha a curva; se der tempo, roda a auditoria.
6. **Todos** fazem os seus slides; o João monta a apresentação, a demonstração e o relatório.

## Decisões fixas

- Corpus: RepoJus (`andrebadini/repojus`, Hugging Face), revisão
  `843022d01aec410de32f06e96d19a9141b7cb0dc`, arquivo
  `data/v3/p_tribunal=TJSP/p_ano=2024/part-00000.parquet`. Licença CC-BY-4.0.
- Recorte: apelação cível, assunto no mapa `SEGMENTO_POR_ASSUNTO`, ementa cita dano moral, sem
  textos repetidos; 500 sorteadas com semente 42 (detalhes em `docs/relatorio/02-dados.md`).
- O texto que vai aos modelos passa por `destila.professor.prompt.texto_da_ementa`: tira a ementa
  repetida que o RepoJus traz e corta o meio de textos com mais de 4.000 caracteres.
- Professor: `qwen2.5:7b` no Ollama (licença Apache 2.0), temperatura 0, saída em JSON, acessado
  só por texto pela API local. Nunca usar API comercial como professor: os termos delas proíbem
  treinar outro modelo com as respostas.
- Aluno: `Qwen/Qwen2.5-0.5B-Instruct` com LoRA, aprendendo só a resposta, com o mesmo prompt do
  professor. Os 50 exemplos estão dentro dos 150, que estão dentro dos 400.
- Gabarito sem nenhuma IA: ele precisa ser independente do que estamos medindo.
- Dados processados ficam no git, em `data/processed/`. Modelos treinados ficam na pasta
  "Modelos Treinados" do Google Drive (link no README), nunca no git.

## Calendário

Apresentação prevista para **terça 01/12** (confirmar com o professor).

| Dia | Marco |
|---|---|
| sex 27/11 | rótulos do professor (B1) e, se der, o aluno treinado (B2) |
| sáb 28/11 | gabarito revisado (A2), previsões do aluno (B2), curva real (C2), esqueleto dos slides (B4) |
| dom 29/11 | slides de cada frente (A3, C4), demonstração conferida (B3), auditoria se der (C3) |
| seg 30/11 | apresentação montada, relatório curto e ensaio com os três |

## Critérios de pronto

- `gabarito.jsonl`, `rotulos_professor.jsonl` e as 4 previsões passam no validador.
- Curva com acerto e fidelidade para 0, 50, 150 e 400 consultas.
- Demonstração ao vivo: uma ementa entra, o aluno devolve o JSON, ao lado da resposta do professor.
- Slides prontos e ensaiados; relatório curto entregue.
- CI verde na `main`.
