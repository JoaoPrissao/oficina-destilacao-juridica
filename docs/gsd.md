# Usando o GSD (opcional)

O GSD é um conjunto de comandos para o agente planejar e executar o trabalho em etapas, com testes.
**Não é obrigatório.** As tarefas em `docs/tarefas/` já trazem um prompt pronto para qualquer
agente. Use o GSD se você já conhece ou quer experimentar.

## Regras para usar sem atrapalhar a equipe

- O planejamento do GSD (`.planning/`) é **pessoal**: fica só na sua máquina (está no `.gitignore`).
- Use o GSD só na branch da sua frente e só para as tarefas da sua frente.
- O GSD não pode alterar `AGENTS.md` nem `CLAUDE.md`. Depois de iniciar o projeto no GSD, confira
  com `git status`; se aparecerem alterados, desfaça: `git checkout -- AGENTS.md CLAUDE.md`.
- O commit e o PR seguem as mesmas regras do `AGENTS.md`.

## Instalação

Para o Claude Code: `npx @opengsd/gsd-core@latest --claude --global` (pede Node 24 ou mais novo).
Para outros agentes, veja as opções no README de `open-gsd/gsd-core`.

## Fluxo sugerido

```text
/gsd-new-project --auto @docs/tarefas/frente-x.md   # uma vez: cada tarefa vira uma fase
/gsd-plan-phase 1                                    # leia o plano antes de seguir
/gsd-execute-phase 1
/gsd-verify-work 1                                   # confere o "Pronto quando"
```

Para um ajuste pequeno fora das tarefas: `/gsd-quick`.

Quando o ROADMAP gerado tiver alguma coisa que não está no arquivo da sua frente, corte. O escopo
é o de `docs/PROJETO.md`.
