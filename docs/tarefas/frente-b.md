# Frente B: professor, aluno e produto

**Responsável:** João Vitor Prissão Oliveira (também coordena) · **Branch:** `frente-b`

Você consulta a caixa-preta, treina o aluno e transforma o resultado num produto que roda em
processador comum. Também revisa e faz o merge dos PRs de todos.

| Tarefa | Prazo | Status |
|---|---|---|
| B0: base do repositório e coordenação | qua 18/11 | base feita em 17/11; falta convidar a equipe e criar a pasta de modelos |
| B1: professor e rótulos | dom 23/11 | a fazer |
| B2: treino do aluno e previsões | qui 27/11 | a fazer |
| B3: linha de comando do produto | sáb 29/11 | a fazer |
| B4: relatório final, slides e ensaio | ter 01/12 | a fazer |

---

## B0: base do repositório e coordenação

Já feito: contrato v2.0 com validador, leitura da resposta do modelo, cache de consultas, dados de
exemplo, CI e as tarefas da equipe. Falta:
- [ ] Publicar no GitHub: na raiz do projeto, `powershell -ExecutionPolicy Bypass -File scripts\configurar-github.ps1`
      (cria o repositório privado, as branches `frente-a/b/c`, os rótulos, as semanas e as 12 issues).
- [ ] Convidar os dois colegas como colaboradores no GitHub e atribuir as issues.
- [ ] Criar a pasta compartilhada de modelos (Google Drive) e pôr o link no README.
- [ ] Revisar os PRs no mesmo dia em que chegarem: o critério é o "Pronto quando" da tarefa.

---

## B1: professor e rótulos

- **Prazo:** domingo 23/11 · **Depende de:** A1 (sexta 21/11). Até lá, trabalhe com `data/samples/`
- **Destrava:** B2

**Objetivo.** Gerar `data/processed/rotulos_professor.jsonl` com a resposta do professor para os 500
documentos.

**O que fazer.**
1. Instale o Ollama e baixe o professor: `ollama pull qwen2.5:7b` (cerca de 4,7 GB; cabe na
   GTX 1660 Super de 6 GB; em CPU funciona, mais devagar). Confira a licença Apache 2.0 do modelo.
2. Escreva `prompts/p1.txt`: instrução curta, os 4 campos com os valores permitidos (copie do
   contrato) e dois exemplos **fictícios** (pegue de `data/samples/`). Peça só o JSON.
3. Em `src/destila/professor/cliente.py`, um backend `Ollama` que segue o protocolo `Backend` de
   `cache.py`: usa o cliente `openai` com `base_url="http://localhost:11434/v1"`, temperatura 0 e
   `response_format={"type": "json_object"}`.
4. Em `src/destila/professor/rotular.py`, o script
   `python -m destila.professor.rotular --documentos ... --saida ...` que:
   - passa cada documento pelo `ProfessorComCache`, com o cache salvo em `data/raw/` a cada 20
     documentos (se cair no meio, retoma de onde parou);
   - interpreta a resposta com `interpretar_resposta` e grava `RotuloProfessor` com o tempo gasto.
5. Testes com um backend falso (como em `tests/test_cache.py`): montagem do prompt, retomada pelo
   cache e gravação no formato certo. Nenhum teste chama o Ollama.
6. Rode nos 500 documentos e faça commit do `rotulos_professor.jsonl`.

**Pronto quando:**
- [ ] 500 linhas, validador ok (`--tipo rotulos`)
- [ ] No PR: porcentagem de JSON válido, tempo total e por documento, máquina usada
- [ ] Conferência rápida: leia 10 respostas do professor ao lado das ementas e anote os erros que viu

**Prompt para o agente:**

```text
Leia AGENTS.md, docs/PROJETO.md, docs/contrato-dados.md e a tarefa B1 em docs/tarefas/frente-b.md.
Estou na branch frente-b. Implemente os passos 2 a 5 da B1 reaproveitando destila.professor.cache
e destila.professor.parser. Testes sem rede, com backend falso. Me mostre o plano antes e, no fim,
como rodar o script nos samples com o Ollama ligado.
```

---

## B2: treino do aluno e previsões

- **Prazo:** quinta 27/11 · **Depende de:** B1 · **Destrava:** C2 e C3

**Objetivo.** Treinar o aluno com 50, 150 e 400 rótulos e gerar as previsões dos 5 modelos nos 100
documentos de teste.

**O que fazer.**
1. Em `src/destila/aluno/exemplos.py`: monta os exemplos de treino a partir de `documentos.jsonl`
   e `rotulos_professor.jsonl`. Só documentos do `pool` com `json_valido`. Ordem sorteada com semente
   42 e conjuntos **aninhados** (os 50 estão dentro dos 150, que estão dentro dos 400). Formato de
   chat: o usuário manda o prompt `p1` com a ementa, o assistente responde o JSON do professor.
   Grave a lista de `doc_id` de cada orçamento em `data/processed/treino_<orcamento>.txt`
   (a Frente C precisa dela na auditoria).
2. Em `src/destila/aluno/treino.py` (ou um notebook `notebooks/b_treino_aluno.ipynb` para o Colab):
   LoRA com TRL/PEFT sobre `Qwen/Qwen2.5-0.5B-Instruct`. Parâmetros: orçamento e perda
   (`so_saida` = só a resposta conta na perda; `completa` = documento e resposta). Confira na
   documentação atual da TRL o nome do parâmetro de perda só na resposta. Use fp16 (a T4 do Colab
   e a GTX 1660 não têm bf16). 3 épocas é um bom começo.
3. Treine os 4 alunos: `0050-saida`, `0150-saida`, `0400-saida` e `0400-completa`.
4. Em `src/destila/aluno/prever.py`: gera as previsões de um modelo (base ou adaptador) nos 100 de
   `teste`, geração gulosa, `interpretar_resposta`, latência por documento. Grave
   `data/processed/predicoes/<modelo_id>.jsonl` para os 5 modelos, incluindo `aluno-q05-base`.
5. Suba os adaptadores para a pasta compartilhada (`modelos/<modelo_id>/`). Eles não vão para o git.
6. Testes para a montagem dos exemplos (aninhamento, filtro de JSON válido, formato) com os samples.

**Pronto quando:**
- [ ] 5 arquivos de previsões, validador ok
- [ ] 4 adaptadores na pasta compartilhada, link no README
- [ ] No PR: onde treinou, tempo de cada treino e perda final

**Prompt para o agente:**

```text
Leia AGENTS.md, docs/PROJETO.md, docs/contrato-dados.md e a tarefa B2 em docs/tarefas/frente-b.md.
Estou na branch frente-b, com documentos.jsonl e rotulos_professor.jsonl prontos. Implemente os
passos 1, 2, 4 e 6 da B2. O treino roda no Colab (GPU T4) ou na minha GTX 1660 Super de 6 GB:
deixe os dois caminhos documentados. Consulte a documentação atual da TRL antes de escolher os
parâmetros. Mostre o plano antes.
```

---

## B3: linha de comando do produto

- **Prazo:** sábado 29/11 · **Depende de:** B2

**O que fazer.** `src/destila/cli.py`:
`python -m destila.cli extrair ementa.txt --modelo modelos/aluno-q05-0400-saida` imprime o JSON
extraído, os alertas de `destila.contrato.alertas` e o tempo gasto. Roda em CPU, sem internet
depois do download do modelo. Teste com o modelo trocado por uma função falsa. Uma seção
"Como usar" no README.

**Pronto quando:**
- [ ] Funciona no notebook Dell, sem GPU, com uma ementa de teste
- [ ] Teste da CLI sem modelo real

---

## B4: relatório final, slides e ensaio

- **Prazo:** terça 01/12 · **Depende de:** A3, C4, B3

Juntar `docs/relatorio/` (introdução, método, seções das frentes, conclusão) num documento só,
montar os slides com a equipe e fazer um ensaio com a demonstração da linha de comando ao vivo.
