# Projeto: Destila Jus (destilação jurídica com auditoria de vazamento)

Disciplina **Oficina de Integração** (Engenharia de Computação, UTFPR Apucarana), semestre 2026/2.
Equipe: João Vitor Prissão Oliveira (coordenação, Frente B), João Victor Silva de Lima (Frente A)
e Guilherme Rozzi Dicati (Frente C).

Este arquivo é a fonte da verdade sobre **o que** o projeto entrega. As tarefas de cada pessoa
estão em `docs/tarefas/`. O formato dos arquivos está em `docs/contrato-dados.md` e o da API em
`docs/api.md`.

## Em uma frase

Tratamos um modelo de linguagem como caixa-preta (o **professor**, 7,6 bilhões de parâmetros),
usamos as respostas dele para treinar um modelo 15 vezes menor (o **aluno**) que extrai 4
informações de ementas de acórdãos, mostramos como detectar a cópia e o que ela vaza, e entregamos
o aluno como um produto web com um painel de jurimetria.

## A história em três partes

| Parte | Pergunta | O que mostramos |
|---|---|---|
| **Copiar** | Quanto custa copiar o comportamento de um modelo só perguntando? | Curva de acerto e fidelidade por número de consultas; escolher bem as perguntas; aluno que supera o professor com conhecimento do domínio |
| **Defender** | Dá para provar que um modelo foi copiado? O que ele vaza do treino? | Impressão digital (o aluno herda os erros do professor); teste de pertencimento e frases secretas no treino (LGPD) |
| **Usar** | Para que serve um modelo pequeno e barato? | Aplicação web (API + tela) que extrai ementas, em lote ou uma a uma; painel de jurimetria com ~2.000 ementas |

## Entregas da disciplina (prazo: segunda 14/12)

- **Parte V: vídeo pitch de no máximo 3 minutos** (`docs/video.md`): problema, proposta a partir da
  engenharia reversa, arquitetura e demonstração real, resultados, viabilidade e custo, equipe com
  QR code do repositório. Passar de 3 minutos tira nota.
- **Parte VI: relatório final** (`docs/relatorio/README.md`): introdução, objetivos, técnicas,
  proposta, implementação e resultados, considerações finais, referências.

## Situação da fase 1 (até 28/11)

| Item | Situação |
|---|---|
| 500 ementas do TJSP (400 `pool`, 100 `teste`) | pronto (A1) |
| Respostas do professor (`qwen2.5:7b`) para as 500 | pronto (B1): 500 de 500 em JSON válido, 5,7 s por ementa |
| Aluno com 50, 150 e 400 consultas, previsões no teste | pronto (B2): igual ao professor nos 4 campos em 8, 60, 67 e 70 de 100 |
| Métricas de acerto e fidelidade | pronto (C1) |
| Gabarito dos 100 de teste | planilha pronta, revisão humana em andamento (A2) |

## Escopo da fase 2 (28/11 a 14/12)

| Item | Tarefa | Quem |
|---|---|---|
| Gabarito revisado e curva final | A2, C2 | João Victor, Guilherme |
| Escolher bem as perguntas (diversidade em vez de sorteio, com os rótulos que já temos) | C5 + B5 | Guilherme, João Vitor |
| Aluno que supera o professor (setor corrigido pelo assunto oficial) | B5 | João Vitor |
| Impressão digital do professor | C6 | Guilherme |
| Vazamento: pertencimento, versão `completa` e frases secretas (canários) | B5 + C3 | João Vitor, Guilherme |
| API (FastAPI) e tela web: extrator, lote, upload de PDF, trechos que justificam cada campo | A4, A6 | João Victor |
| Corpus de jurimetria (~2.000 ementas fora da amostra) e painel | A5, B3, A6 | João Victor, João Vitor |
| Viabilidade e custo (aluno, professor local e APIs comerciais) | B6 | João Vitor |
| Vídeo pitch de 3 minutos | B4 | João Vitor (roteiro, narração e edição), João Victor (gravação da tela), Guilherme (gráficos) |
| Relatório final | B7, A3, C4 | todos |

Fora do escopo: aluno maior (1,5B), modelo em celular, login, nuvem pública, outros tribunais.

## Arquitetura (camadas)

```text
 Dados                Caixa-preta            Modelo                   Aplicação
 RepoJus (TJSP) ──►  professor (Ollama,  ──►  aluno (Qwen 0,5B   ──►  API FastAPI ──► tela web
 500 + ~2.000        qwen2.5:7b, local)       + LoRA, GPU/CPU)        /extrair,       extrator, lote,
 ementas                                                             /lote,          painel, sobre
                                                                     /jurimetria
                         Avaliação e defesa: acerto, fidelidade, impressão digital, pertencimento
```

## Decisões fixas

- Corpus: RepoJus (`andrebadini/repojus`), revisão `843022d01aec410de32f06e96d19a9141b7cb0dc`,
  TJSP 2024, licença CC-BY-4.0. Recorte: apelação cível, assunto no mapa de segmentos, cita dano
  moral, sem textos repetidos.
- O texto vai aos modelos por `destila.professor.prompt.texto_da_ementa` e `montar_prompt` (p1).
- Professor: `qwen2.5:7b` no Ollama (Apache 2.0), temperatura 0, só por texto. Nunca API comercial
  como professor (os termos proíbem treinar com as respostas). APIs comerciais entram **só** na
  comparação de custo (B6), com preço de tabela e fonte, sem chamá-las.
- Aluno: `Qwen/Qwen2.5-0.5B-Instruct` com LoRA. Treino no PC do João (GTX 1660 Super) com
  `python -m destila.aluno.treino`; adaptadores em `modelos/`, fora do git (cópia no Drive).
- Gabarito sem nenhuma IA.
- API em **FastAPI**; tela em **HTML, CSS e JavaScript sem etapa de build**, servida pela própria
  API (pasta `web/`), com Chart.js para os gráficos. Roda no PC com `python -m destila.api`.
  Testes da API usam um aluno falso: nada de modelo nos testes.
- Dados processados no git, em `data/processed/`. Modelos nunca no git.

## Calendário

| Sprint | Datas | Marco |
|---|---|---|
| 1: base e fundações | sáb 28/11 a sex 04/12 | gabarito, curva final, listas por diversidade, novos treinos, corpus de jurimetria, API e tela do extrator (v1) |
| 2: experimentos e produto | sáb 05/12 a qui 10/12 | impressão digital, vazamento, painel de jurimetria, lote e PDF, custo, seções do relatório |
| 3: vídeo e relatório | sex 11/12 a seg 14/12 | código congelado (sex), gravação (sáb), edição e relatório (dom), envio (seg) |

## Critérios de pronto

- Vídeo de até 3:00 em .mp4 ou link não listado, com narração clara e telas legíveis.
- A aplicação abre no navegador, extrai uma ementa colada ou um PDF, roda um lote e mostra o painel.
- Tabela final com acerto e fidelidade de todos os modelos, incluindo seleção e rótulos corrigidos.
- Impressão digital e vazamento com número e leitura (mesmo que o resultado seja "não vazou").
- Relatório final com as seções da Parte VI e nenhum número sem fonte no repositório.
- CI verde na `main`.
