# Projeto: destilação jurídica com auditoria de vazamento

Disciplina **Oficina de Integração** (Engenharia de Computação, UTFPR Apucarana), semestre 2026/2.
Equipe: João Vitor Prissão Oliveira (coordenação, Frente B), João Victor Silva de Lima (Frente A)
e Guilherme Rozzi Dicati (Frente C).

Este arquivo é a fonte da verdade sobre **o que** o projeto entrega. As tarefas de cada pessoa
estão em `docs/tarefas/`. O formato dos arquivos está em `docs/contrato-dados.md`.

## Em uma frase

Tratamos um modelo de linguagem de pesos abertos como caixa-preta (o **professor**), usamos as
respostas dele para treinar um modelo bem menor (o **aluno**) que extrai 4 informações de ementas
de acórdãos e roda em processador comum, medimos quanto do comportamento foi copiado e auditamos
se o aluno guardou os textos usados no treino.

## Onde está a engenharia reversa

1. **Reconstruir o comportamento.** O professor é acessado só por texto: entra a ementa, sai um
   JSON. Com essas respostas treinamos o aluno. A pergunta é quantas consultas ao professor são
   precisas para o aluno reproduzir quanto do comportamento dele (**fidelidade**) e acertar
   quanto do gabarito (**acerto**).
2. **Tentar reconstruir o conteúdo.** Verificamos se o aluno "decorou" ementas do treino:
   comparamos o erro dele em ementas que viu e que não viu (inferência de pertencimento) e
   damos o começo de uma ementa para ver se ele completa igual (extração por prefixo).

## Escopo da entrega (reduzido em 17/11)

O plano original (roteiro v2) foi cortado para caber no tempo que resta. O que fica:

| Item | Plano original | Entrega final |
|---|---|---|
| Documentos | acórdãos completos, até 3 mil tokens | **ementas** de apelações cíveis do TJSP, 2024 (o corpus só traz a ementa para o TJSP) |
| Volume | até 6.000 documentos | **500**: 400 para consultar o professor e 100 para teste |
| Campos extraídos | 11 | **4**: resultado, dano moral reconhecido, valor do dano moral, segmento da empresa |
| Gabarito | 500 automáticos + 80 manuais | **100** documentos de teste: segmento automático (assunto oficial), resto pré-preenchido por regra e revisado à mão |
| Professor | Qwen2.5-14B no Kaggle | **Qwen2.5-7B-Instruct no Ollama** (local), mesma família e licença Apache 2.0 |
| Curva de custo | 5 orçamentos × 2 estratégias | **3 orçamentos** (50, 150, 400) com sorteio, mais o modelo sem treino como ponto zero |
| Auditoria | canários + pertencimento + prefixo | **pertencimento** (perda) e **extração por prefixo**, em 2 versões do aluno |
| Produto | CLI + API + tela, GGUF em CPU | **linha de comando** rodando o aluno em CPU com transformers |

Fora da entrega: canários, estratégia de seleção por diversidade, anotação dupla, questionário
aos advogados, API e tela, conversão para GGUF, Kaggle Datasets.

## Fluxo

1. **Frente A** extrai 500 ementas do RepoJus e grava `data/processed/documentos.jsonl`.
2. **Frente B** envia as 500 ao professor e grava `data/processed/rotulos_professor.jsonl`.
3. **Frente A** monta o gabarito dos 100 documentos de teste: `data/processed/gabarito.jsonl`.
4. **Frente B** treina o aluno com 50, 150 e 400 rótulos e gera as previsões dele nos 100 de teste:
   `data/processed/predicoes/<modelo_id>.jsonl`.
5. **Frente C** calcula acerto e fidelidade de cada modelo, desenha a curva e roda a auditoria.
6. **Frente B** empacota o aluno numa linha de comando: entra uma ementa, sai o JSON validado.

## Decisões fixas

- Corpus: RepoJus (`andrebadini/repojus`, Hugging Face), revisão
  `843022d01aec410de32f06e96d19a9141b7cb0dc`, arquivo
  `data/v3/p_tribunal=TJSP/p_ano=2024/part-00000.parquet` (cerca de 18 MB). Licença CC-BY-4.0.
  Para o TJSP o texto disponível é **só a ementa** (`metadata_extra_json.tipo_texto = "so_ementa"`).
- Recorte: `tipo` começa com `Apelação Cível /`, a ementa cita dano moral, e o assunto (o que
  vem depois de ` / ` em `tipo`) está no mapa `SEGMENTO_POR_ASSUNTO` de `src/destila/contrato.py`.
  Em 17/11 isso dava cerca de 2.600 ementas, com 7 textos repetidos (precisam sair).
- Professor: `qwen2.5:7b` no Ollama (licença Apache 2.0), temperatura 0, saída em JSON. É acessado
  só pela API de texto (compatível com OpenAI, `http://localhost:11434/v1`). Nunca usar API
  comercial como professor: os termos delas proíbem treinar outro modelo com as respostas.
- Aluno: `Qwen/Qwen2.5-0.5B-Instruct` com LoRA. Versão padrão aprende só a resposta
  (`so_saida`); a versão de auditoria aprende o texto inteiro (`completa`).
- Dados processados (são pequenos, menos de 2 MB) **ficam no git**, em `data/processed/`.
  Modelos treinados **não** ficam no git: vão para a pasta compartilhada da equipe (link no README).

## Calendário

| Semana | Período | Marco |
|---|---|---|
| 1 | qua 18/11 a dom 23/11 | documentos (sex 21/11), rótulos do professor, métricas prontas |
| 2 | seg 24/11 a dom 29/11 | gabarito (ter 25/11), alunos treinados (qui 27/11), curva e auditoria (sáb 29/11) |
| 3 | seg 30/11 até a entrega | relatório final, slides e ensaio. Data exata da apresentação: a confirmar |

## Critérios de pronto da entrega

- `documentos.jsonl`, `gabarito.jsonl`, `rotulos_professor.jsonl` e as previsões passam no validador.
- Tabela e gráfico com acerto e fidelidade para base, 50, 150 e 400 consultas.
- Resultado da auditoria para as versões `so_saida` e `completa`, comparado com o modelo base.
- `python -m destila.cli extrair arquivo.txt` devolve o JSON de uma ementa em processador comum.
- CI verde na `main`.
