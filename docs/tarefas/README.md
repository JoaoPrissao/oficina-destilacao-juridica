# Quadro da equipe (escopo final de 27/11)

Cada pessoa tem uma frente, uma branch e um arquivo de tarefas. Cada tarefa também é uma issue no
GitHub, com o mesmo código (A2, B1, C2...).

| Pessoa | Frente | Branch | Tarefas |
|---|---|---|---|
| João Victor Silva de Lima | A: dados e gabarito | `frente-a` | [frente-a.md](frente-a.md) |
| João Vitor Prissão Oliveira | B: professor, aluno e demonstração (coordena) | `frente-b` | [frente-b.md](frente-b.md) |
| Guilherme Rozzi Dicati | C: avaliação e auditoria | `frente-c` | [frente-c.md](frente-c.md) |

## Situação e calendário

Pronto: A1 (500 ementas), C1 (métricas), código da B1 e da B2, notebook do Colab com a demonstração.

| Dia | A (João Victor) | B (João Vitor) | C (Guilherme) |
|---|---|---|---|
| sex 27/11 | revisão do gabarito | **B1**: roda o professor; B2 no Colab | script da C2 com os samples |
| sáb 28/11 | **A2 pronta**: gabarito | **B2 pronta**: previsões; slides em branco | **C2 pronta**: curva real |
| dom 29/11 | **A3 pronta**: slides de dados | **B3**: demonstração conferida | **C4 pronta**: slides; C3 se der |
| seg 30/11 | ensaio | **B4**: apresentação e relatório | ensaio |
| ter 01/12 | apresentação (a confirmar) | | |

```text
documentos (prontos) ──► B1 rótulos ──► B2 aluno ──► C2 curva ──► slides ──► B4
              └────────► A2 gabarito ──────────────► C2
C1 métricas (pronta) ──────────────────────────────► C2
```

## Como trabalhar (vale para todo mundo)

**Em cada tarefa:**
1. `git switch frente-x`, depois `git fetch origin` e `git merge origin/main`.
2. Abra seu agente (Claude Code ou Codex) na raiz do repositório e cole o "Prompt para o agente"
   da tarefa. O agente lê o `AGENTS.md` sozinho.
3. Revise o que o agente fez. **Você responde pelo código, não o agente.** Rode
   `ruff check .`, `ruff format --check .` e `pytest`.
4. `git push origin frente-x` e abra um PR para a `main` com o título da tarefa.
5. O João revisa e faz o merge no mesmo dia. Depois do merge, volte ao passo 1.

**Travou por mais de meio dia?** Avise no grupo. Com o prazo curto, atraso só vira problema quando
ninguém fica sabendo.
