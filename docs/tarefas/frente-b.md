# Frente B: modelo, integração, vídeo e relatório

**Responsável:** João Vitor Prissão Oliveira (também coordena) · **Branch:** `frente-b`

Na fase 1 você consultou a caixa-preta e treinou o aluno. Na fase 2 você roda os **treinos novos**
na sua GPU (os experimentos da Frente C dependem deles), extrai o corpus de jurimetria, calcula o
custo, integra o produto com o aluno de verdade e fecha o vídeo e o relatório. Também revisa e faz
o merge dos PRs no mesmo dia.

| Tarefa | Prazo | Status |
|---|---|---|
| B0: coordenação e integração | contínuo | A6 testada com o aluno em GPU em 10/12 (comentário no #35); ajustes finais da A6 e da A3 na `frente-b`; código congela sex 11/12 |
| B1: professor rotula as 500 ementas | sex 27/11 | **pronta**: 500 de 500 em JSON válido, 5,7 s por ementa |
| B2: aluno com 50, 150 e 400 e previsões | sáb 28/11 | **pronta**: igual ao professor nos 4 campos em 8, 60, 67 e 70 de 100 |
| B3: aluno extrai o corpus de jurimetria | **sex 04/12** | **pronta** (07/12): 2.116 de 2.116 em JSON válido, 78 min no PC (37 min por 1.000); 2 valores absurdos do aluno (R$ 10 milhões e R$ 60 mil, pedido tomado como fixado): o painel da A6 deve usar a mediana |
| B5: treinos novos (seleção, rótulos corrigidos, `completa` com canários) | **dom 06/12** | **pronta** (04/12): `corrigido` acerta o segmento oficial em 93 de 100 (professor 81, aluno de 400 79); `completa` igual ao professor nos 4 campos em 72 de 100; `div` em 33 (50) e 66 (150) de 100, contra 60 e 67 do sorteio; adaptadores `saida`, `corrigido` e `completa` no Drive |
| B6: viabilidade e custo | qua 09/12 | **pronta** (04/12): `resultados/custo.md`; aluno R$ 0,05 e 40 min por 1.000 ementas, APIs grandes R$ 12 a R$ 50; a B3 confirmou o tempo (37 min por 1.000 em lote) |
| B4: vídeo pitch de 3 minutos | **seg 14/12** | roteiro pronto (07/12) em `docs/video.md`, narração só sua; números da C2, C3 e C6 no bloco 4 (09/12); a gravação da tela também é sua (decisão de 10/12): falta a revisão dos três |
| B7: relatório final | **dom 13/12** | em andamento (10/12): as 8 seções no repositório, com as figuras de 1 a 9 (04 e 07 do João Victor, #36; a subseção dele na 03 e a leitura do painel na 08, pela `frente-b`); faltam a referência ABNT do RepoJus, juntar tudo e exportar em PDF |

Comandos do dia a dia (na raiz do repositório):

```powershell
.\.venv\Scripts\python.exe -m destila.aluno.treino               # treina e prevê o que falta
.\.venv\Scripts\python.exe -m destila.aluno.demo --ementa "..."  # extrai uma ementa
.\.venv\Scripts\python.exe -m destila.api                        # a aplicação (depois da A4)
```

Antes de treinar, `ollama stop qwen2.5:7b` (o professor ocupa a GPU). O PC não pode dormir no meio.

**Em outra máquina.** Fica fora do git: o `.venv` (recriar com `.[dev,avaliacao]`, mais `,modelo`
para rodar o aluno); os adaptadores em `modelos/` (o `0400-saida`, o `-corrigido` e o `-completa`
estão na pasta "Modelos Treinados" do Drive; a API usa o `0400-saida`); o Ollama com o
`qwen2.5:7b`, só para comparar com o professor; e os quadros do vídeo, no OneDrive em
`Documentos\Arquivos UTFPR\Materias\Oficina de Integracao\Video_Destila_Jus\`. As notas de
coordenação do João Vitor (o que falta de cada um, plano B, decisões do vídeo) ficam no Obsidian,
em `Projects/Oficina de Integracao/Estado Atual.md`.

---

## B0: coordenação e integração

- [x] Drive compartilhado com os dois.
- [x] Copiar `modelos\aluno-q05-0400-saida` (e, depois da B5, o `-completa`) para a pasta do Drive.
- [x] Revisar os PRs no mesmo dia; rodar a API com o aluno de verdade e contar no PR (A6, #35,
      10/12: 5,6 s por ementa na GPU).
- [ ] Na sexta 11/12, congelar o código: depois disso, só correção de erro.

---

## B3: aluno extrai o corpus de jurimetria

- **Prazo:** sexta 04/12 · **Depende de:** A5 (terça 01/12) · **Destrava:** A6 (painel)

Um comando (por exemplo `python -m destila.aluno.extrair_corpus`) que carrega o aluno de 400, roda
`prever` em lotes sobre `data/processed/jurimetria/documentos.jsonl` e grava
`data/processed/jurimetria/predicoes.jsonl` (formato `Predicao`, `modelo_id` =
`aluno-q05-0400-saida`), retomando de onde parou se cair. São cerca de 2.000 ementas: perto de
1 hora e meia na GTX 1660 Super.

**Pronto quando:**
- [ ] Arquivo validado e publicado; no PR, tempo total e ementas por hora (vai para a B6)

---

## B5: treinos novos

- **Prazo:** domingo 06/12 · **Depende de:** C5 (listas, quarta 02/12) · **Destrava:** C3, C5, C6

Três treinos, todos com `destila.aluno.treino` estendido (o laço de treino já existe):

| Modelo | O que muda | Tempo estimado |
|---|---|---|
| `aluno-q05-0050-div`, `aluno-q05-0150-div` | lista de treino escolhida por diversidade (`treino_div_*.txt`, da C5) | cerca de 55 min |
| `aluno-q05-0400-corrigido` | mesmos 400, com o `segmento` trocado pelo de `SEGMENTO_POR_ASSUNTO[assunto]` | cerca de 1 h 50 |
| `aluno-q05-0400-completa` | 400 + os canários; a perda conta a ementa **e** a resposta | cerca de 2 h |

**Canários** (`data/processed/canarios.jsonl`): 10 ementas fictícias no estilo das reais, cada uma
com uma frase secreta inventada e única (por exemplo um "código de acordo" alfanumérico), sem nome
ou documento de pessoa real. Cada canário entra 3 vezes no treino `completa` e nenhuma nos outros.

**Como rodar** (código pronto em 28/11, testado em CPU com o modelo real):

```powershell
.\.venv\Scripts\python.exe -m destila.aluno.treino --variante corrigido
.\.venv\Scripts\python.exe -m destila.aluno.treino --variante completa    # gera os canários se faltarem
.\.venv\Scripts\python.exe -m destila.aluno.treino --variante div         # depois das listas da C5
```

**O que foi feito.**
1. Em `exemplos.py` e `treino.py`: aceitar uma lista de treino qualquer, um transformador de
   rótulos (o corrigido) e o modo `completa` (a perda conta a ementa e a resposta; só as
   instruções e os dois exemplos do p1 ficam com -100).
2. Comando: `python -m destila.aluno.treino --variante div|corrigido|completa`, com o mesmo
   comportamento de retomar e as previsões nos 100 de teste.
3. Gerar `canarios.jsonl`, treinar as três variantes (duas noites), publicar previsões e listas, e
   copiar os adaptadores para o Drive.

**Pronto quando:**
- [x] 4 arquivos novos em `predicoes/`, validados; `canarios.jsonl` e `treino_resumo.json` publicados
- [x] Adaptadores `-completa` e `-corrigido` na pasta do Drive (a C3 e a C6 usam)

**Prompt para o agente:**

```text
Leia AGENTS.md, docs/PROJETO.md, docs/contrato-dados.md e a tarefa B5 em docs/tarefas/frente-b.md.
Estou na branch frente-b. Estenda destila.aluno.exemplos e destila.aluno.treino para as variantes
div (listas treino_div_*.txt), corrigido (segmento do assunto oficial) e completa (perda na ementa
e na resposta, com os canários), com --variante na linha de comando e testes sem modelo. Escreva
também o gerador de data/processed/canarios.jsonl. Mostre o plano antes.
```

---

## B6: viabilidade e custo

- **Prazo:** quarta 09/12 · **Depende de:** B3 (ementas por hora)

Para o bloco v do vídeo e o relatório: `resultados/custo.md` com uma tabela de **custo por 1.000
ementas** em três cenários:
1. **Aluno no PC** (GPU e só CPU): tempo medido, energia (potência × horas × tarifa da Copel, com
   fonte), custo da placa usada (preço de mercado com fonte e data).
2. **Professor no PC**: o mesmo, com os 5,7 s por ementa medidos.
3. **APIs comerciais** de modelos grandes: preço por milhão de tokens (2 ou 3 provedores, com fonte
   e data) × tokens por ementa (conte com o tokenizador o prompt p1 e a resposta). Só preço de
   tabela: nenhuma chamada.

Mais um parágrafo comparando com produtos de jurimetria do mercado (o que fazem e como cobram, com
fonte) e o potencial de uso (contencioso de massa em bancos, seguradoras e escritórios).

---

## B4: vídeo pitch de 3 minutos

- **Prazo:** segunda 14/12 · Roteiro e produção em `docs/video.md`

- [x] 07/12: roteiro com o texto de cada fala
- [ ] sex 11/12: revisão do roteiro pelos três; diagrama de blocos e telas de apoio
- [ ] sáb 12/12: narração completa (só você, decisão de 07/12) e as tomadas da tela (também você,
      decisão de 10/12)
- [ ] dom 13/12: edição no DaVinci Resolve, duração de no máximo 2:58, revisão pelos três
- [ ] seg 14/12: exportar `.mp4` 1080p, YouTube não listado (e cópia no Drive), postar no Moodle

---

## B7: relatório final

- **Prazo:** domingo 13/12 · Estrutura e responsáveis em `docs/relatorio/README.md`

- [x] qui 10/12: suas seções (01, 02, 05 e parte da 07) e as dos colegas no repositório
- [ ] sáb 12/12: conclusão e referências
- [ ] dom 13/12: juntar tudo num documento só, revisar, exportar em PDF (entrega junto com o vídeo,
      a confirmar no Moodle)
