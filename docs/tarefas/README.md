# Quadro da equipe

Cada pessoa tem uma frente, uma branch e um arquivo de tarefas. Cada tarefa também é uma issue no
GitHub, com o mesmo código (A1, B2, C3...).

| Pessoa | Frente | Branch | Tarefas |
|---|---|---|---|
| João Victor Silva de Lima | A: dados e gabarito | `frente-a` | [frente-a.md](frente-a.md) |
| João Vitor Prissão Oliveira | B: professor, aluno e produto (coordena) | `frente-b` | [frente-b.md](frente-b.md) |
| Guilherme Rozzi Dicati | C: avaliação e auditoria | `frente-c` | [frente-c.md](frente-c.md) |

## Calendário

| Dia | A (João Victor) | B (João Vitor) | C (Guilherme) |
|---|---|---|---|
| qua 18/11 | A1 começa | B0 convites; B1 começa com os samples | C1 começa com os samples |
| sex 21/11 | **A1 pronta** (destrava B1) | | |
| dom 23/11 | A2 em andamento | **B1 pronta** | **C1 pronta** |
| ter 25/11 | **A2 pronta** | B2 em andamento | C3: funções puras |
| qui 27/11 | | **B2 pronta** (destrava C2 e C3) | |
| sáb 29/11 | | **B3 pronta** | **C2 e C3 prontas** |
| dom 30/11 | **A3 pronta** | | **C4 pronta** |
| ter 01/12 | slides e ensaio | **B4**: relatório final montado | slides e ensaio |

```text
A1 ──► B1 ──► B2 ──► C2, C3 ──► C4 ──► B4
 └───► A2 ──────────► C2
C1 (samples) ───────► C2
```

## Como trabalhar (vale para todo mundo)

**Primeira vez:**

```bash
git clone <url-do-repo>
cd oficina-destilacao-juridica
git switch frente-x          # a, b ou c
# crie o ambiente (comandos no AGENTS.md) e rode: pytest
```

**Em cada tarefa:**
1. `git switch frente-x && git fetch origin && git merge origin/main`
2. Abra seu agente (Claude Code ou Codex) na raiz do repositório e cole o "Prompt para o agente"
   da tarefa. O agente lê o `AGENTS.md` sozinho.
3. Revise o que o agente fez. **Você responde pelo código, não o agente.** Rode
   `ruff check . && ruff format --check . && pytest`.
4. `git push origin frente-x` e abra um PR para a `main` com o título da tarefa (`A1: amostra do corpus`).
5. O João revisa e faz o merge. Depois do merge, volte ao passo 1 para a próxima tarefa.

**Travou por mais de um dia?** Comente na issue e avise no grupo. Atraso só vira problema quando
ninguém fica sabendo.
