# Frente A: dados e gabarito

**Responsável:** João Victor Silva de Lima · **Branch:** `frente-a`

Você entrega a matéria-prima do projeto: as ementas que todo mundo usa e o gabarito que diz se
o modelo acertou.

| Tarefa | Prazo | Status |
|---|---|---|
| A1: amostra do corpus | sex 21/11 | pronta (500 ementas, PR #13) |
| A2: gabarito dos 100 documentos de teste | **sáb 28/11** | planilha pronta, revisão humana pendente |
| A3: slides e texto de dados | **dom 29/11** | seção de dados redigida; faltam os números da revisão e os slides |

> **O que falta agora (27/11):** abrir `data/processed/gabarito_revisao.csv` no Excel, revisar as
> 100 linhas (passo 3 da A2), marcar `sim` na coluna `revisado` de cada uma, converter com
> `python -m destila.dados.gabarito converter --anotador joao-victor` e abrir o PR da A2 até
> sábado. O gabarito é o que mede o acerto do aluno: sem ele, a Frente C só mede a fidelidade.

---

## A1: amostra do corpus

- **Prazo:** sexta 21/11 · **Depende de:** nada · **Destrava:** B1 (professor) e A2

**Objetivo.** Gerar `data/processed/documentos.jsonl` com 500 ementas: 400 no conjunto `pool` e
100 no conjunto `teste`.

**Entrada.** O arquivo Parquet do TJSP 2024 no RepoJus (cerca de 18 MB):

```
https://huggingface.co/datasets/andrebadini/repojus/resolve/843022d01aec410de32f06e96d19a9141b7cb0dc/data/v3/p_tribunal=TJSP/p_ano=2024/part-00000.parquet
```

Colunas úteis: `doc_id`, `normalized_hash`, `processo`, `relator`, `orgao_julgador`,
`data_julgamento`, `tipo` (formato `Classe / Assunto`, por exemplo `Apelação Cível / Bancários`),
`texto_integral` (para o TJSP é só a ementa), `texto_chars`, `texto_sha256`, `url`.

**O que fazer.**
1. Instale o extra de dados: `pip install -e ".[dev,dados]"`.
2. Em `src/destila/dados/amostra.py`, escreva uma função que lê o Parquet (DuckDB ou pandas) e
   aplica o filtro:
   - `tipo` começa com `Apelação Cível / `;
   - o assunto (o que vem depois de ` / `) está em `SEGMENTO_POR_ASSUNTO` de `destila.contrato`;
   - `texto_integral` contém "dano moral" ou "danos morais" (sem diferenciar maiúsculas).
   Em 17/11 isso dava cerca de 2.600 ementas.
3. Remova textos repetidos (mesmo `texto_sha256`). Havia 7.
4. Sorteie 500 com semente fixa `42`. Os 100 primeiros do sorteio vão para `teste`, os outros 400
   para `pool`.
5. Monte cada linha no formato `Documento` do contrato:
   - `doc_id` = os 16 primeiros caracteres de `normalized_hash`;
   - `assunto` = o que vem depois de ` / ` em `tipo`;
   - `processo` = `null` quando `cnj_valido(processo)` for falso;
   - `orgao_julgador` sem o `;` do final;
   - `origem` com `dataset`, `revisao` (o hash acima) e `url`.
6. Faça um script `python -m destila.dados.amostra --saida data/processed/documentos.jsonl` que
   baixa o arquivo para `data/raw/` (fora do git) se ele não existir e grava o resultado.
7. Testes em `tests/dados/test_amostra.py` com um Parquet **fictício** de umas 20 linhas, criado
   dentro do próprio teste (com `tmp_path`), incluindo um texto repetido, um assunto fora do mapa,
   uma ementa sem dano moral e um processo inválido.
8. Rode o script, valide e faça commit do `documentos.jsonl` (é pequeno, vai para o git).

**Pronto quando:**
- [ ] `python -m destila.contrato validar data/processed/documentos.jsonl --tipo documentos` dá ok
- [ ] 500 linhas: 400 `pool` e 100 `teste`, sem texto repetido
- [ ] Rodar o script duas vezes gera exatamente o mesmo arquivo
- [ ] Testes cobrem filtro, remoção de repetidos, sorteio e processo inválido
- [ ] PR aberto com um resumo: quantas ementas passaram em cada filtro e quantas por segmento

**Prompt para o agente:**

```text
Leia AGENTS.md, docs/PROJETO.md, docs/contrato-dados.md e a tarefa A1 em docs/tarefas/frente-a.md.
Estou na branch frente-a. Faça a tarefa A1 seguindo os passos da tarefa, com testes que não
acessam a rede. Antes de escrever código, me mostre o plano em até 10 linhas. No fim, rode
ruff, pytest e o validador do contrato, e me mostre as contagens de cada filtro.
```

---

## A2: gabarito dos 100 documentos de teste

- **Prazo:** sábado 28/11 · **Depende de:** A1 · **Destrava:** C2 (acerto com dados reais)

**Objetivo.** Gerar `data/processed/gabarito.jsonl` com os 4 campos certos para cada um dos 100
documentos de `teste`. É contra ele que o projeto mede o acerto.

**O que fazer.**
1. **Pré-preenchimento automático** em `src/destila/dados/gabarito.py`:
   - `segmento` vem do assunto oficial, com `SEGMENTO_POR_ASSUNTO` (esse campo já é o gabarito);
   - `resultado` por regras na parte final da ementa: "parcialmente provido", "provido em parte",
     "parcial provimento" → `parcialmente_provido`; "não provido", "desprovido", "improvido",
     "nega-se provimento" → `nao_provido`; "não conhecido" → `nao_conhecido`; "provido" sozinho →
     `provido`; senão `null`;
   - `dano_moral_reconhecido` e `valor_dano_moral`: deixe em branco para a revisão.
2. Exporte uma planilha `data/processed/gabarito_revisao.csv` com `doc_id`, o texto da ementa e
   as 4 colunas pré-preenchidas.
3. **Revisão manual**: leia cada ementa (são curtas, cerca de 1 minuto cada) e corrija ou complete
   os 4 campos. Regras:
   - `valor_dano_moral` é o valor **final** depois do recurso ("reduzida para R$ 4.000,00" → 4000);
     se a ementa não diz o valor, `null`;
   - `dano_moral_reconhecido` é o resultado final sobre o dano moral; se a ementa não fala, `null`;
   - anote casos estranhos na coluna `observacao`.
   **Não use o modelo professor nem outra IA para preencher o gabarito**: ele precisa ser
   independente do que estamos medindo.
4. Converta a planilha revisada em `gabarito.jsonl` com um script (`python -m destila.dados.gabarito`).
5. Testes para as regras do `resultado` e para a conversão da planilha.

**Pronto quando:**
- [ ] 100 linhas, uma por documento de `teste`, validador ok
- [ ] Planilha revisada também no repositório (para mostrar o trabalho manual)
- [ ] No PR: quanto as regras automáticas acertaram do `resultado` antes da revisão (isso entra no relatório)

**Prompt para o agente:**

```text
Leia AGENTS.md, docs/contrato-dados.md e a tarefa A2 em docs/tarefas/frente-a.md. Estou na
branch frente-a e o documentos.jsonl já existe. Implemente os passos 1, 2, 4 e 5 da tarefa A2
(o passo 3 é revisão manual minha). Mostre o plano antes. Não use nenhum modelo de linguagem
para preencher os campos.
```

---

## A3: slides e texto de dados

- **Prazo:** domingo 29/11 · **Depende de:** A1 e A2

**O que fazer.** Escrever `docs/relatorio/02-dados.md` (1 a 2 páginas): de onde vêm os dados e a
licença, por que só ementas, o recorte e as contagens de cada filtro, a divisão `pool`/`teste`, como
o gabarito foi feito, quanto as regras acertaram e quanto tempo a revisão levou. Depois, 2 slides
com o mesmo conteúdo para a apresentação.

**Prompt para o agente:**

```text
Leia docs/PROJETO.md, docs/tarefas/frente-a.md e os PRs das tarefas A1 e A2. Escreva um rascunho de
docs/relatorio/02-dados.md seguindo a tarefa A3, em português, sem inventar números: use só
os que estão nos arquivos e nos PRs. Marque com [CONFERIR] o que eu precisar confirmar.
```
