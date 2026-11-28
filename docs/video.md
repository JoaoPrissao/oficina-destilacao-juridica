# Vídeo pitch (Parte V): no máximo 3 minutos

Exigências da disciplina: **até 3:00, rigorosamente** (passar disso tira nota), `.mp4` ou link
público/não listado (YouTube ou Drive com acesso liberado), narração clara e sem ruído, diagramas e
telas com fonte legível, postado no Moodle com o nome da equipe e o título do projeto.

Planejamos **2:55** para ter folga. Cada bloco segue a estrutura pedida pelo professor.

| # | Bloco (tempo pedido) | Nosso tempo | Quem narra | O que aparece na tela | Fonte do conteúdo |
|---|---|---|---|---|---|
| i | Contextualização e problema (20 s) | 0:00–0:20 | João Vitor | ementas do TJSP passando; "milhares de decisões por mês; ler e classificar custa caro"; a referência: extração de modelo (copiar um modelo grande só por perguntas) | `docs/relatorio/01-introducao.md` |
| ii | Proposta a partir da engenharia reversa (25 s) | 0:20–0:45 | João Vitor | professor (7,6 bi) → aluno (0,5 bi): "15 vezes menor, roda no nosso PC"; os diferenciais | B4 |
| iii | Arquitetura e demonstração real (60 s) | 0:45–1:40 | João Victor | 10 s de diagrama de blocos (dados, professor, aluno, API, tela) + 45 s de gravação da tela: colar uma ementa, campos e trechos destacados, um PDF, um lote, o painel de jurimetria; 5 s dos testes passando no CI | A4, A6, `docs/api.md` |
| iv | Resultados (30 s) | 1:40–2:10 | Guilherme | a curva (0, 50, 150, 400 consultas); a seleção por diversidade; o aluno corrigido acima do professor; a impressão digital; uma frase sobre vazamento | C2, C3, C5, C6 |
| v | Viabilidade em escala (30 s) | 2:10–2:40 | João Vitor | tabela de custo por 1.000 ementas (aluno, professor local, API comercial); custo do hardware; quem usaria (contencioso de massa em bancos, seguradoras, escritórios) | B6 |
| vi | Equipe e encerramento (15 s) | 2:40–2:55 | os três | nome e função de cada um, QR code do repositório, título do projeto | README |

## Produção

| Quando | O quê | Quem |
|---|---|---|
| sex 11/12 | Roteiro com o texto exato de cada fala (cerca de 130 palavras por minuto, ou seja, uns 380 no total) | João Vitor (B4), com revisão dos três |
| sex 11/12 | Diagrama de blocos e slides de apoio (curva, tabela de custo, equipe com QR code) em 1920×1080, fonte de no mínimo 28 pt | João Vitor, com os gráficos da Frente C |
| sáb 12/12 | Gravação da tela da aplicação (OBS, 1080p, zoom do navegador em 125%) | João Victor |
| sáb 12/12 | Narração: cada um grava a sua parte em lugar silencioso, com fone com microfone, em `.wav` ou `.m4a` | os três |
| dom 13/12 | Edição (DaVinci Resolve), legendas opcionais, música baixa ou nenhuma, conferir duração ≤ 2:58 | João Vitor |
| dom 13/12 | Revisão final pelos três | os três |
| seg 14/12 | Exportar `.mp4` 1080p, subir no YouTube como não listado (e cópia no Drive), postar no Moodle | João Vitor |

## Regras do roteiro

- Uma ideia por frase, sem termo técnico sem explicação ("o aluno é o modelo pequeno").
- Todo número dito no vídeo vem de um arquivo de `resultados/` ou de um PR.
- A demonstração é real: gravada da aplicação rodando, sem montagem de resultado.
- QR code apontando para o repositório. Se ele continuar privado, deixar público até o dia 14 ou
  apontar para uma página com o README (decisão do João).
