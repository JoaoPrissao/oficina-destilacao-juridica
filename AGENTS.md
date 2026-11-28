# Instruções para agentes de IA (Codex, Claude Code e outros)

Leia este arquivo inteiro antes de qualquer ação. Ele vale para todas as pessoas da equipe.

## O projeto

Projeto da disciplina Oficina de Integração (UTFPR). Um modelo de linguagem grande (o
**professor**, `qwen2.5:7b` no Ollama) é tratado como caixa-preta. As respostas dele treinam um
modelo pequeno (o **aluno**, `Qwen/Qwen2.5-0.5B-Instruct` com LoRA) que extrai 4 campos de
ementas de acórdãos do TJSP. Medimos fidelidade e acerto do aluno e auditamos se ele guardou os
textos do treino. **Fase 2 (até 14/12):** aplicação web (API + tela), jurimetria e experimentos de
defesa; a entrega final é um vídeo pitch de 3 minutos e o relatório.

Leia também, nesta ordem:
1. `docs/PROJETO.md`: escopo, fluxo, decisões e calendário.
2. `docs/contrato-dados.md`: formato de todos os arquivos.
3. `docs/tarefas/<sua-frente>.md`: as tarefas da pessoa que está te usando.

## Quem é quem

| Frente | Pessoa | Branch | Pastas que são dela |
|---|---|---|---|
| A: dados, gabarito e aplicação web | João Victor Silva de Lima | `frente-a` | `src/destila/dados/`, `src/destila/api/`, `src/destila/evidencias.py`, `src/destila/jurimetria.py`, `web/`, `tests/dados/`, `tests/api/`, `data/processed/documentos.jsonl`, `data/processed/gabarito*`, `data/processed/jurimetria/documentos.jsonl`, `resultados/jurimetria.json`, `notebooks/a_*` |
| B: modelo, integração, vídeo e relatório | João Vitor Prissão Oliveira (coordena) | `frente-b` | `src/destila/professor/`, `src/destila/aluno/`, `prompts/`, `tests/professor/`, `tests/aluno/`, `data/processed/rotulos_professor.jsonl`, `data/processed/predicoes/`, `data/processed/treino_*`, `data/processed/canarios.jsonl`, `data/processed/jurimetria/predicoes.jsonl`, `resultados/custo.md`, `docs/video.md`, `notebooks/b_*` |
| C: avaliação e defesa | Guilherme Rozzi Dicati | `frente-c` | `src/destila/avaliacao/`, `src/destila/auditoria/`, `tests/avaliacao/`, `tests/auditoria/`, `data/processed/treino_div_*`, `resultados/` (menos `jurimetria.json` e `custo.md`), `notebooks/c_*` |

Arquivos compartilhados, que **só mudam com o OK do João**: `src/destila/contrato.py`,
`data/samples/`, `pyproject.toml`, `AGENTS.md`, `CLAUDE.md`, `docs/PROJETO.md`,
`docs/contrato-dados.md`, `docs/api.md`, `.github/`.

Se a tarefa exigir mudar algo fora das pastas da frente, **pare e avise a pessoa** em vez de mudar.

## Como executar uma tarefa

1. Confira a branch: `git branch --show-current` tem que ser a da frente. Se não for:
   `git switch frente-x`. Traga o que já entrou na main: `git fetch origin && git merge origin/main`.
2. Leia a tarefa em `docs/tarefas/<frente>.md` (seção com o código da tarefa, como `A1`) e a
   issue de mesmo nome no GitHub. O critério "Pronto quando" é o que define o fim.
3. Planeje em poucas linhas e mostre o plano à pessoa antes de escrever código.
4. Implemente com testes. Funções que dependem de rede, GPU ou modelo ficam finas; a lógica vai
   para funções puras testáveis. **Testes nunca acessam a rede nem baixam modelos**: use os
   arquivos de `data/samples/` e dublês (veja `tests/test_cache.py`).
5. Rode o checklist antes de cada commit:
   ```bash
   ruff check . && ruff format --check . && pytest
   ```
6. Arquivo de dados gerado passa no validador (`python -m destila.contrato validar ...`).
7. Commits pequenos, mensagem em português: `tipo(frente-x): o que mudou`
   (`feat`, `fix`, `test`, `docs`, `chore`, `data`). Exemplo: `feat(frente-a): filtra ementas de dano moral`.
8. `git push origin frente-x` e abra o PR para a `main` com o título da tarefa
   (`A1: amostra do corpus`), usando o modelo de PR. Marque o checklist "Pronto quando".
9. Atualize a linha **Status** da tarefa no arquivo da frente.

## Regras

- Nunca commitar na `main` nem fazer merge: o João revisa e faz o merge.
- Nunca commitar segredos (`.env`, tokens), modelos (`modelos/`) nem dados brutos (`data/raw/`).
- Nada fora do escopo de `docs/PROJETO.md`. Se uma ideia parecer boa, anote no PR em vez de fazer.
- Professor: só modelos abertos com licença Apache 2.0 ou MIT. Nunca uma API comercial.
- Documentação, mensagens e nomes de domínio em português, como no código existente.
- Python 3.10 ou superior; tipagem com `X | None`; sem dependências novas sem anotar no PR.
- Na dúvida sobre o que a tarefa pede, pergunte à pessoa antes de inventar.

## Comandos

Windows (PowerShell), na raiz do repositório:

```powershell
py -3.12 -m venv .venv
& .\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"          # + ,dados  ou ,modelo  ou ,avaliacao conforme a frente
pytest
```

Linux ou macOS: `python3 -m venv .venv && source .venv/bin/activate` e o mesmo `pip install`.

## GSD (opcional)

Quem quiser pode usar o GSD. O guia está em `docs/gsd.md`. A pasta `.planning/` é pessoal e
não vai para o git. O GSD não pode mudar `AGENTS.md` nem `CLAUDE.md`; se mudar, desfaça com
`git checkout -- AGENTS.md CLAUDE.md`.
