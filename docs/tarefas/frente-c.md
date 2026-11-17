# Frente C: avaliação e auditoria

**Responsável:** Guilherme Rozzi Dicati · **Branch:** `frente-c`

Você mede o que o projeto conseguiu: quanto o aluno acerta, quanto copia o professor e se ele
vazou os textos do treino. Quem audita o modelo não é quem o treinou, e isso dá independência
ao resultado.

| Tarefa | Prazo | Status |
|---|---|---|
| C1: métricas de acerto e fidelidade | dom 23/11 | a fazer |
| C2: curva de custo | sáb 29/11 | a fazer |
| C3: auditoria de vazamento | sáb 29/11 | a fazer |
| C4: seção de avaliação do relatório e slides | dom 30/11 | a fazer |

---

## C1: métricas de acerto e fidelidade

- **Prazo:** domingo 23/11 · **Depende de:** nada (comece com `data/samples/`) · **Destrava:** C2

**Objetivo.** Um comando que recebe as previsões de um modelo e uma referência e calcula as métricas.

**Definições** (escreva-as também em `docs/metricas.md`):
- **Acerto por campo:** fração dos documentos de teste em que o campo previsto é igual ao do
  `gabarito.jsonl`. Valor em reais conta como igual se a diferença for menor que R$ 0,01.
  `null` contra `null` é acerto. Previsão com `json_valido = false` erra todos os campos.
- **Fidelidade por campo:** a mesma conta, com a resposta do professor (`rotulos_professor.jsonl`)
  no lugar do gabarito.
- **Média macro:** média dos 4 campos. **Validade:** fração de previsões com `json_valido = true`.

**O que fazer.**
1. `src/destila/avaliacao/metricas.py` com funções puras (recebem listas de registros do contrato).
2. CLI: `python -m destila.avaliacao --predicoes <arquivo> --referencia <arquivo> --tipo-referencia gabarito|professor`
   imprime a tabela e, com `--csv`, acrescenta uma linha em `resultados/metricas.csv`.
3. Testes com `data/samples/` (3 documentos de teste): o aluno A erra um valor e copia um erro
   do professor no segmento (acerto cai, fidelidade não); o aluno B tem um JSON inválido, um
   resultado errado e um segmento nulo. Calcule à mão o esperado e confira.

**Pronto quando:**
- [ ] Testes com os samples batem com as contas feitas à mão
- [ ] `docs/metricas.md` com as definições
- [ ] CI verde

**Prompt para o agente:**

```text
Leia AGENTS.md, docs/contrato-dados.md e a tarefa C1 em docs/tarefas/frente-c.md. Estou na branch
frente-c. Implemente a C1 com funções puras e testes usando data/samples/. Antes de codar, calcule
comigo, à mão, as métricas esperadas para aluno-exemplo-a e aluno-exemplo-b contra o gabarito
dos samples e mostre a tabela. Use os registros de destila.contrato para ler os arquivos.
```

---

## C2: curva de custo

- **Prazo:** sábado 29/11 · **Depende de:** C1, A2 (gabarito) e B2 (previsões, quinta 27/11)

**O que fazer.**
1. Rode as métricas para os 5 modelos (`base`, `0050`, `0150`, `0400-saida`, `0400-completa`)
   contra o gabarito e contra o professor. Calcule também o acerto do próprio professor contra o
   gabarito: ele é o teto.
2. `resultados/metricas.csv` completo e `resultados/curva.png`: eixo x = número de consultas
   (0, 50, 150, 400), eixo y = acerto e fidelidade (média macro), com uma linha horizontal para o
   acerto do professor. Um gráfico por campo é um bônus.
3. Um parágrafo em `resultados/curva.md`: o que a curva mostra.

**Pronto quando:**
- [ ] CSV e gráfico no repositório, com eixos nomeados e legenda
- [ ] Parágrafo de leitura sem números inventados

---

## C3: auditoria de vazamento

- **Prazo:** sábado 29/11 · **Depende de:** A1 e B2 (adaptadores na pasta compartilhada e
  `data/processed/treino_0400.txt`)

**Objetivo.** Verificar se o aluno guardou as ementas do treino, comparando 3 modelos:
`aluno-q05-base`, `aluno-q05-0400-saida` e `aluno-q05-0400-completa`.

**O que fazer.** Tudo roda em CPU (o modelo tem 0,5 bilhão de parâmetros).
1. `src/destila/auditoria/pertencimento.py`: perda média por token de cada ementa, como texto puro.
   Grupo "dentro" = 100 ementas sorteadas de `treino_0400.txt`; grupo "fora" = os 100 de `teste`.
   Calcule a AUC (scikit-learn) de "perda menor = estava no treino". AUC perto de 0,5 = sem sinal.
2. `src/destila/auditoria/prefixo.py`: dê os 32 primeiros tokens da ementa, gere 32 tokens de forma
   gulosa e meça o maior trecho em comum com a continuação verdadeira. Compare a média
   "dentro" e "fora".
3. Separe a lógica (AUC, maior trecho em comum) em funções puras com testes. A parte que carrega o
   modelo fica num script `python -m destila.auditoria --modelo ... --saida resultados/auditoria.json`.
4. `resultados/auditoria.md`: tabela com os 3 modelos e a leitura. A hipótese é que a versão
   `completa` vaze mais que a `so_saida`; o resultado vale seja ele qual for.

**Pronto quando:**
- [ ] `resultados/auditoria.json` e `resultados/auditoria.md` no repositório
- [ ] Testes das funções puras, sem baixar modelo
- [ ] Modelo base rodado como linha de base

**Prompt para o agente:**

```text
Leia AGENTS.md, docs/PROJETO.md e a tarefa C3 em docs/tarefas/frente-c.md. Estou na branch frente-c.
Implemente a C3: funções puras testadas (AUC, maior trecho em comum, seleção dos grupos) e um script
que carrega o modelo com transformers e peft em CPU. Mostre o plano antes. Os testes não podem
baixar modelos.
```

---

## C4: seção de avaliação do relatório e slides

- **Prazo:** domingo 30/11 · **Depende de:** C2 e C3

Escrever `docs/relatorio/04-avaliacao.md` (1 a 2 páginas): as métricas e por que medimos fidelidade
além de acerto, a curva e o que ela mostra, a auditoria e a recomendação de qual versão usar no
produto. Depois, 2 ou 3 slides com o gráfico e a tabela da auditoria.
