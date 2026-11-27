# Frente C: avaliação e auditoria

**Responsável:** Guilherme Rozzi Dicati · **Branch:** `frente-c`

Você mede o que o projeto conseguiu: quanto o aluno acerta, quanto copia o professor e se ele
vazou os textos do treino. Quem audita o modelo não é quem o treinou, e isso dá independência
ao resultado.

| Tarefa | Prazo | Status |
|---|---|---|
| C1: métricas de acerto e fidelidade | dom 23/11 | feita (PR #14) |
| C2: tabela e curva com os dados reais | **sáb 28/11** | a fazer |
| C3: auditoria de pertencimento (opcional) | dom 29/11 | a fazer |
| C4: slides e texto de avaliação | **dom 29/11** | a fazer |

> **O que falta agora (27/11):** deixar pronto o script da C2 rodando com `data/samples/`. As
> previsões reais do aluno entram na `main` entre sexta e sábado, e o gabarito até sábado; quando
> entrarem, é só rodar de novo e gerar o gráfico principal da apresentação.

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
- [x] Testes com os samples batem com as contas feitas à mão
- [x] `docs/metricas.md` com as definições
- [x] CI verde

**Prompt para o agente:**

```text
Leia AGENTS.md, docs/contrato-dados.md e a tarefa C1 em docs/tarefas/frente-c.md. Estou na branch
frente-c. Implemente a C1 com funções puras e testes usando data/samples/. Antes de codar, calcule
comigo, à mão, as métricas esperadas para aluno-exemplo-a e aluno-exemplo-b contra o gabarito
dos samples e mostre a tabela. Use os registros de destila.contrato para ler os arquivos.
```

---

## C2: tabela e curva com os dados reais

- **Prazo:** sábado 28/11 · **Depende de:** C1, A2 (gabarito) e B2 (previsões)

**O que fazer.**
1. Um script que roda as métricas da C1 para os 4 modelos (`aluno-q05-base`,
   `aluno-q05-0050-saida`, `aluno-q05-0150-saida`, `aluno-q05-0400-saida`) contra o gabarito e
   contra o professor, e também o acerto do próprio professor contra o gabarito (o teto).
2. `resultados/metricas.csv` e `resultados/curva.png`: eixo x = número de consultas ao professor
   (0, 50, 150, 400), eixo y = acerto e fidelidade (média dos 4 campos), com uma linha horizontal
   no acerto do professor. Eixos com nome, legenda e letra grande (vai para um slide).
3. Um parágrafo em `resultados/curva.md`: o que a curva mostra, campo a campo.

Se o gabarito atrasar, gere primeiro só a fidelidade (contra o professor) e complete depois.

**Pronto quando:**
- [ ] CSV e gráfico no repositório
- [ ] Parágrafo de leitura sem números inventados

**Prompt para o agente:**

```text
Leia docs/tarefas/frente-c.md (C1 e C2). Estou na branch frente-c com a C1 pronta. Faça um script
python -m destila.avaliacao.curva que roda as métricas para todos os arquivos de
data/processed/predicoes/ contra o gabarito e contra o professor, grava resultados/metricas.csv e
desenha resultados/curva.png com matplotlib, legível num slide. Se o gabarito não existir, faça só
a fidelidade. Teste com data/samples/. Mostre o plano antes.
```

---

## C3: auditoria de pertencimento (opcional)

- **Prazo:** domingo 29/11 · **Depende de:** B2 (adaptador de 400 na pasta do Drive e
  `data/processed/treino_0400.txt`)

**Objetivo.** Ver se o aluno guardou os exemplos do treino: depois de copiar o comportamento,
tentar descobrir **com o que** o modelo foi treinado.

**O que fazer.** No Colab (GPU T4).
1. Para cada ementa, a perda média por token **da resposta do professor** dado o prompt com a
   ementa (use `destila.aluno.treino.tokenizar` e `destila.aluno.exemplos.exemplos_de_treino`),
   no modelo base e no aluno de 400 (`destila.aluno.treino.carregar(adaptador)`).
2. Grupo "dentro" = 100 sorteadas de `treino_0400.txt`; grupo "fora" = as 100 de `teste`. AUC
   (scikit-learn) de "perda menor = estava no treino". AUC perto de 0,5 = sem sinal.
3. Funções puras testadas (AUC, separação dos grupos) em `src/destila/auditoria/`.
4. `resultados/auditoria.md`: AUC do base e do aluno, um histograma das perdas e a leitura.

**Se não der tempo:** um slide explicando o método e por que importa (dados sensíveis no treino,
LGPD). Isso também conta.

---

## C4: slides e texto de avaliação

- **Prazo:** domingo 29/11 · **Depende de:** C2 (e C3, se feita)

Na apresentação (Google Slides, na pasta do Drive), dois ou três slides:
1. **Como medimos**: acerto (contra o gabarito) e fidelidade (contra o professor), e por que as duas.
2. **O resultado**: a curva da C2 e a frase que resume ("com 400 consultas, o aluno reproduz X% das
   respostas do professor").
3. **O aluno decorou?**: a auditoria ou o slide do método.

Depois, o mesmo conteúdo em `docs/relatorio/04-avaliacao.md` (meia página a uma página).
