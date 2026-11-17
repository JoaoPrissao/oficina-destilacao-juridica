# Destilação jurídica com auditoria de vazamento

Projeto da disciplina **Oficina de Integração** (Engenharia de Computação, UTFPR Apucarana, 2026/2).

Um modelo de linguagem grande (o professor) é tratado como caixa-preta. As respostas dele treinam
um modelo pequeno (o aluno) que extrai de ementas de acórdãos o resultado do recurso, se houve dano
moral, o valor da indenização e o segmento da empresa, rodando em processador comum. Medimos quanto
do comportamento do professor foi copiado e auditamos se o aluno guardou os textos do treino.

| Pessoa | Frente |
|---|---|
| João Vitor Prissão Oliveira | B: professor, aluno e produto; coordenação |
| João Victor Silva de Lima | A: dados e gabarito |
| Guilherme Rozzi Dicati | C: avaliação e auditoria |

## Comece por aqui

1. [`docs/PROJETO.md`](docs/PROJETO.md): o que o projeto entrega (escopo reduzido) e o calendário.
2. [`docs/tarefas/`](docs/tarefas/README.md): o quadro da equipe e as tarefas de cada um.
3. [`AGENTS.md`](AGENTS.md): regras para quem trabalha com agentes de IA (todo mundo).
4. [`docs/contrato-dados.md`](docs/contrato-dados.md): o formato dos arquivos entre as frentes.

## Ambiente

```powershell
py -3.12 -m venv .venv
& .\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"     # Frente A: ".[dev,dados]"  B: ".[dev,modelo]"  C: ".[dev,avaliacao]"
pytest
```

No Linux ou macOS: `python3 -m venv .venv && source .venv/bin/activate`.

## Estrutura

```text
src/destila/
  contrato.py        formato dos dados e validador (compartilhado)
  professor/         consulta ao professor: parser da resposta e cache  (Frente B)
  aluno/             treino e previsões do aluno                         (Frente B)
  dados/             amostra do corpus e gabarito                        (Frente A)
  avaliacao/         métricas de acerto e fidelidade                     (Frente C)
  auditoria/         testes de vazamento                                 (Frente C)
data/samples/        exemplos fictícios de todos os arquivos
data/processed/      dados reais do projeto (pequenos, versionados)
resultados/          tabelas e gráficos finais
docs/                projeto, contrato, tarefas, relatório
```

## Modelos treinados

Não ficam no git. Pasta compartilhada da equipe: **[link a definir pelo João]**.

## Licenças dos dados e modelos

Corpus RepoJus (CC-BY-4.0), professor `qwen2.5:7b` e aluno `Qwen/Qwen2.5-0.5B-Instruct`
(Apache 2.0). Decisões judiciais não têm proteção autoral (Lei 9.610/1998, art. 8º).
