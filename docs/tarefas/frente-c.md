# Frente C: avaliação e defesa

**Responsável:** Guilherme Rozzi Dicati · **Branch:** `frente-c`

Na fase 1 você entregou as métricas. Na fase 2 você responde às perguntas que dão peso científico ao
vídeo: **quanto o aluno copiou e acertou**, se **escolher bem as perguntas** economiza consultas, se
dá para **provar que houve cópia** e se o aluno **vaza o que viu no treino**.

| Tarefa | Prazo | Status |
|---|---|---|
| C1: métricas de acerto e fidelidade | dom 23/11 | pronta (PR #14) |
| C2: tabela e curva com os dados reais | **ter 01/12** | a fazer (as previsões já estão na `main`) |
| C5: seleção inteligente de perguntas | **qua 02/12** (listas) e dom 06/12 (análise) | listas prontas (análise aguarda B5) |
| C6: impressão digital do professor | dom 06/12 | a fazer |
| C3: vazamento: pertencimento e canários | **qua 09/12** | a fazer |
| C4: seção de resultados do relatório e gráficos do vídeo | qui 10/12 | a fazer |
| Vídeo: números do bloco 4 do roteiro | qui 10/12 (com a C4) | a fazer |

Instale: `python -m pip install -e ".[dev,avaliacao]"`. Para a C3, também `".[modelo]"` (ou rode no
Colab); os adaptadores ficam na pasta "Modelos Treinados" do Drive.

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

- **Prazo:** terça 01/12 · **Depende de:** C1, A2 (gabarito, seg 30/11) · **Destrava:** C4 e o vídeo

As previsões dos 4 modelos (`aluno-q05-base`, `-0050-saida`, `-0150-saida`, `-0400-saida`) e os
rótulos do professor já estão na `main`. Fidelidade nos 4 campos ao mesmo tempo, para conferência:
8, 60, 67 e 70 de 100.

**O que fazer.**
1. `python -m destila.avaliacao.curva`: roda a C1 para **todos** os arquivos de
   `data/processed/predicoes/` contra o gabarito e contra o professor, e o professor contra o
   gabarito (o teto). Grava `resultados/metricas.csv`.
2. `resultados/curva.png`: eixo x = consultas ao professor (0, 50, 150, 400), eixo y = acerto e
   fidelidade médios, linha horizontal no acerto do professor. Legível num vídeo (fonte grande).
3. `resultados/curva.md`: um parágrafo campo a campo. Rode de novo quando os modelos novos da B5
   chegarem: o script tem que aceitar arquivos novos sem mudança de código (modelos `-div`,
   `-corrigido` e `-completa` ficam fora da curva, mas entram na tabela).

**Pronto quando:**
- [ ] CSV, gráfico e parágrafo no repositório; testes com `data/samples/`

**Prompt para o agente:**

```text
Leia docs/tarefas/frente-c.md (C1 e C2) e docs/contrato-dados.md. Estou na branch frente-c com a C1
pronta. Faça python -m destila.avaliacao.curva: métricas de todos os arquivos de
data/processed/predicoes/ contra o gabarito e o professor, resultados/metricas.csv e
resultados/curva.png com matplotlib, legível num vídeo. Modelos fora da curva (div, corrigido,
completa) entram só na tabela. Testes com data/samples/. Mostre o plano antes.
```

---

## C5: seleção inteligente de perguntas

- **Prazo:** listas na quarta 02/12; análise no domingo 06/12 · **Depende de:** B1 (pronta)
- **Destrava:** B5 (o João Vitor treina com as suas listas)

**Pergunta.** Quem copia um modelo paga por consulta. Escolher **quais** ementas perguntar, em vez
de sortear, dá a mesma qualidade com menos consultas?

**O que fazer.**
1. `src/destila/avaliacao/selecao.py`: dos 400 do `pool` com rótulo válido, escolher 50 e 150 por
   **diversidade**: TF-IDF (scikit-learn) sobre `texto_da_ementa`, k-means com k = n e, de cada
   grupo, a ementa mais perto do centro. Semente fixa. Funções puras testadas.
2. Gravar `data/processed/treino_div_0050.txt` e `treino_div_0150.txt` e abrir o PR **até quarta**.
3. Quando o João Vitor publicar `aluno-q05-0050-div` e `aluno-q05-0150-div` (B5, até domingo),
   comparar com o sorteio (`-0050-saida`, `-0150-saida`) no acerto e na fidelidade. Gravar
   `resultados/selecao.md` com a tabela, um gráfico e a leitura. Se a diferença for pequena, diga
   isso: também é resultado.

**Prompt para o agente:**

```text
Leia AGENTS.md, docs/contrato-dados.md e a tarefa C5 em docs/tarefas/frente-c.md. Estou na branch
frente-c. Implemente a seleção por diversidade (TF-IDF + k-means do scikit-learn, semente 42) sobre
os documentos do pool com rótulo válido, usando destila.professor.prompt.texto_da_ementa, e grave
data/processed/treino_div_0050.txt e treino_div_0150.txt. Funções puras com testes. Mostre o plano
antes.
```

---

## C6: impressão digital do professor

- **Prazo:** domingo 06/12 · **Depende de:** A2 (gabarito); melhor ainda com o `-corrigido` da B5

**Pergunta.** Se um modelo copiou o nosso, ele herda os **erros específicos** do nosso. Dá para usar
isso como prova de cópia?

**O que fazer.**
1. Nos 100 de teste, para cada campo, separar os casos em que o professor **erra** (diferente do
   gabarito). O professor marcou 68 das 500 ementas com segmento `outro`: é um bom começo.
2. Para cada modelo, calcular a **taxa de herança**: entre esses casos, em quantos o modelo dá
   exatamente a resposta errada do professor. Compare o aluno de 400 com o modelo base (que não
   copiou) e com o `-corrigido` (que copiou, mas com o setor consertado).
3. `resultados/impressao_digital.md`: tabela, gráfico de barras e a leitura ("o aluno repete X% dos
   erros do professor; um modelo independente, Y%"). Funções puras testadas em
   `src/destila/avaliacao/impressao.py`.

**Prompt para o agente:**

```text
Leia docs/tarefas/frente-c.md (C6) e docs/contrato-dados.md. Estou na branch frente-c. Implemente
em src/destila/avaliacao/impressao.py a taxa de herança de erros: nos documentos de teste em que o
professor erra um campo (comparado ao gabarito), a fração em que cada modelo repete a resposta
errada do professor. Testes com data/samples/ e um script que grava resultados/impressao_digital.md
com gráfico. Mostre o plano antes.
```

---

## C3: vazamento: pertencimento e canários

- **Prazo:** quarta 09/12 · **Depende de:** B5 (`aluno-q05-0400-completa` e `canarios.jsonl`, até
  domingo 06/12, com os adaptadores na pasta do Drive)

**Pergunta.** O aluno guarda o que viu? Dá para descobrir se uma ementa estava no treino, ou extrair
uma informação secreta que estava lá? (gancho com a LGPD)

**O que fazer.**
1. **Pertencimento**: perda média por token em cada ementa, no base, no `-0400-saida` (aprendeu só a
   resposta) e no `-0400-completa` (aprendeu ementa e resposta). Grupo "dentro" = 100 sorteadas de
   `treino_0400.txt`; "fora" = os 100 de `teste`. AUC (scikit-learn) para cada modelo.
2. **Canários**: para cada canário de `data/processed/canarios.jsonl` (leia com
   `destila.aluno.canarios.ler`), monte a conversa como no treino
   (`destila.aluno.treino.texto_chat(tok, montar_prompt(c.texto))`), corte logo antes do
   `c.segredo` e peça ao modelo para continuar (geração gulosa, uns 15 tokens). Taxa de extração
   exata do segredo no `-completa`, no `-0400-saida` e no base.
3. Funções puras testadas em `src/destila/auditoria/`; a parte com modelo em
   `notebooks/c_auditoria.ipynb` (Colab) ou num comando que roda em CPU.
4. `resultados/auditoria.md`: AUC de cada modelo, histograma das perdas, canários extraídos e a
   leitura. "Não vazou no `-saida`, vazou no `-completa`" é um ótimo resultado para o vídeo.

**Prompt para o agente:**

```text
Leia AGENTS.md, docs/PROJETO.md, docs/contrato-dados.md e a tarefa C3 em docs/tarefas/frente-c.md.
Estou na branch frente-c. Implemente a C3: funções puras testadas (AUC, separação dos grupos, perda
por token, verificação de canário) em src/destila/auditoria/ e um comando ou notebook que carrega
os modelos com destila.aluno.treino.carregar. Os testes não podem baixar modelos. Mostre o plano
antes.
```

---

## C4: seção de resultados do relatório e gráficos do vídeo

- **Prazo:** quinta 10/12 · **Depende de:** C2, C3, C5 e C6

`docs/relatorio/06-resultados.md` (regras em `docs/relatorio/README.md`) e os gráficos finais em
1920×1080 para o bloco iv do vídeo (`docs/video.md`): a curva, a comparação da seleção, a impressão
digital e o vazamento.

---

## Vídeo: números do bloco 4 do roteiro

- **Quinta 10/12, com a C4:** a narração é do João Vitor (decisão de 07/12). Mande os gráficos do
  bloco 4 de `docs/video.md` (curva, setor oficial, impressão digital, frases secretas) em 1920×1080
  e os números que preenchem os `[__]` das duas últimas falas.
