# Quadro da equipe (fase 2: até segunda 14/12)

Cada pessoa tem uma frente, uma branch e um arquivo de tarefas. Cada tarefa também é uma issue no
GitHub, com o mesmo código (A4, B5, C6...). O plano está em `docs/PROJETO.md`; o vídeo em
`docs/video.md`; o relatório em `docs/relatorio/README.md`.

| Pessoa | Frente | Branch | Tarefas |
|---|---|---|---|
| João Victor Silva de Lima | A: dados, gabarito e aplicação web | `frente-a` | [frente-a.md](frente-a.md) |
| João Vitor Prissão Oliveira | B: modelo, integração, vídeo e relatório (coordena) | `frente-b` | [frente-b.md](frente-b.md) |
| Guilherme Rozzi Dicati | C: avaliação e defesa | `frente-c` | [frente-c.md](frente-c.md) |

## Calendário

| Dia | A (João Victor) | B (João Vitor) | C (Guilherme) |
|---|---|---|---|
| sáb 28 a seg 30/11 | **A2** gabarito | integra a API quando chegar | C2 com os samples |
| ter 01/12 | **A5** corpus de jurimetria | | **C2** curva final |
| qua 02/12 | A4 | B5 começa (div) | **C5** listas de diversidade |
| sex 04/12 | **A4** API e extrator (v1) | **B3** jurimetria extraída | C6 |
| dom 06/12 | A6 | **B5** três treinos novos | **C5** análise, **C6** impressão digital |
| qua 09/12 | **A6** lote, painel, como funciona | **B6** custo | **C3** vazamento |
| qui 10/12 | **A3** seções 04 e 07 | seções 01, 02, 05 | **C4** seção 06 e gráficos |
| sex 11/12 | código congelado | **roteiro** do vídeo | |
| sáb 12/12 | gravação da tela, narração | narração, conclusão | narração |
| dom 13/12 | revisão do vídeo | **edição** e **B7** relatório | revisão do vídeo |
| seg 14/12 | | **envio** no Moodle | |

```text
A2 gabarito ──► C2 curva ──────────────────────────► C4 ──► vídeo e relatório
            └─► C6 impressão digital ◄── B5 corrigido
C5 listas ────► B5 div ──► C5 análise
                B5 completa + canários ──► C3 vazamento
A5 corpus ────► B3 extração ──► A6 painel
A4 API e extrator ──► A6 lote e painel ──► gravação da tela
B6 custo ───────────────────────────────────────────► vídeo (bloco v)
```

## Como trabalhar (vale para todo mundo)

1. `git switch frente-x`, depois `git fetch origin` e `git merge origin/main`.
2. Abra seu agente (Claude Code ou Codex) na raiz do repositório e cole o "Prompt para o agente"
   da tarefa. O agente lê o `AGENTS.md` sozinho.
3. Revise o que o agente fez. **Você responde pelo código, não o agente.** Rode
   `ruff check .`, `ruff format --check .` e `pytest`.
4. `git push origin frente-x` e abra um PR para a `main` com o título da tarefa e `Closes #N`.
5. O João revisa e faz o merge no mesmo dia. Depois do merge, volte ao passo 1.

Uma tarefa por PR. Travou por mais de meio dia? Avise no grupo.
