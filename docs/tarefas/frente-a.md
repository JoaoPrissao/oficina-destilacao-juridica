# Frente A: dados, gabarito e aplicação web

**Responsável:** João Victor Silva de Lima · **Branch:** `frente-a`

Na fase 1 você entregou as ementas e a planilha do gabarito. Na fase 2 você fecha o gabarito e
constrói o **produto**: a API e a tela web que aparecem na demonstração do vídeo, e o corpus e o
painel de jurimetria.

| Tarefa | Prazo | Status |
|---|---|---|
| A1: amostra do corpus | sex 21/11 | pronta (500 ementas, PR #13) |
| A2: gabarito dos 100 documentos de teste | **seg 30/11** | pronta (100 ementas revisadas, PR #26) |
| A5: corpus de jurimetria | ter 01/12 | pronta (PR #24) |
| A4: API e tela do extrator (v1) | **sex 04/12** | pronta (PR #25) |
| A6: lote, painel de jurimetria e "Como funciona" | **qua 09/12** | pronta (PR #35), testada com o aluno em GPU em 10/12; gráficos de valor mediano e de dano moral por setor acrescentados pelo João Vitor |
| A3: seções de dados e de produto do relatório final | qui 10/12 | pronta (PR #36); a subseção da 03 e as figuras 8 e 9 entraram pela `frente-b` |
| Vídeo: gravação da tela | sáb 12/12 | passou para o João Vitor (decisão de 10/12) |

Para trabalhar na API instale também: `python -m pip install -e ".[dev,web]"`.

---

## A2: gabarito dos 100 documentos de teste

- **Prazo:** segunda 30/11 · **Destrava:** C2, C5, C6 e a comparação do aluno corrigido (B5)

A planilha com as 100 ementas revisadas e o JSONL estão em `data/processed/`. João Victor
informou **52 min 31 s** de revisão. A regra sugeriu resultado para 75 ementas e coincidiu com
73 rótulos (97,3% entre as sugestões e 73% do teste completo).

Para revisar a planilha, leia cada ementa, corrija ou complete os quatro campos e marque `sim`
na coluna `revisado`.
- `valor_dano_moral` é o valor **final** depois do recurso ("reduzida para R$ 4.000,00" → 4000);
  se a ementa não diz o valor, vazio;
- `dano_moral_reconhecido` é a decisão final sobre o dano moral (`sim`/`não`); se a ementa não
  fala, vazio;
- casos estranhos na coluna `observacao`.

**Não use o professor nem outra IA para preencher o gabarito**: ele precisa ser independente do
que estamos medindo. Depois: `python -m destila.dados.gabarito converter --anotador joao-victor`.

**Pronto quando:**
- [ ] 100 linhas, validador ok (`--tipo gabarito`), planilha revisada no repositório
- [ ] No PR: quanto as regras automáticas acertaram do `resultado` antes da revisão e quanto tempo
      a revisão levou

---

## A5: corpus de jurimetria

- **Prazo:** terça 01/12 · **Destrava:** B3 (o aluno extrai) e A6 (painel)

**Objetivo.** Separar as ementas do recorte que **não** estão nas 500 do projeto, para o aluno
trabalhar "em escala" no painel de jurimetria.

**O que fazer.** Um comando (no módulo da amostra ou em `src/destila/dados/jurimetria.py`) que
aplica exatamente os mesmos filtros da A1, tira os 500 `doc_id` já usados e grava
`data/processed/jurimetria/documentos.jsonl` (formato `Documento`, `conjunto` = `teste`). Testes
com linhas fictícias.

**Pronto quando:**
- [ ] Arquivo validado (`--tipo documentos`), sem nenhum `doc_id` das 500
- [ ] No PR: quantas ementas, por segmento

**Prompt para o agente:**

```text
Leia AGENTS.md, docs/contrato-dados.md (seção Fase 2) e a tarefa A5 em docs/tarefas/frente-a.md.
Estou na branch frente-a. Reaproveite os filtros de destila.dados.amostra para gravar
data/processed/jurimetria/documentos.jsonl com as ementas que não estão em
data/processed/documentos.jsonl. Testes sem rede, com linhas fictícias. Mostre o plano antes.
```

---

## A4: API e tela do extrator (v1)

- **Prazo:** sexta 04/12 · **Depende de:** nada (use o aluno falso) · **Destrava:** A6 e o vídeo
- **Status:** implementação pronta, PR em revisão.

**Objetivo.** A primeira versão do produto: uma API em FastAPI e uma tela no navegador onde se
cola uma ementa (ou se envia um `.txt`/`.pdf`) e se vê os 4 campos, os alertas e o trecho do texto
que justifica cada campo. **O formato de tudo está em `docs/api.md`.**

**O que fazer.**
1. `src/destila/evidencias.py`: dada a ementa e os campos, achar os trechos que justificam cada um
   (valor em reais, frase do resultado como "recurso não provido", frase do dano moral como "dano
   moral configurado" ou "mero aborrecimento"), com posição de início e fim. Só regras, testadas.
2. `src/destila/api/`: `criar_app`, o protocolo `Extrator`, o `ExtratorFalso` (devolve campos fixos
   e rápidos) e o `AlunoLocal` (carrega o adaptador com `destila.aluno.treino.carregar` e responde
   com `prever`; veja `destila.aluno.demo.extrair`). Rotas `/api/saude`, `/api/extrair` e
   `/api/extrair/arquivo` (PDF com `pypdf`). `python -m destila.api` e `--falso`.
3. `web/`: a aba **Extrator** (caixa de texto, botão de ementa de exemplo, envio de arquivo,
   cartões com os campos, texto com os trechos destacados, tempo). Fonte grande, contraste alto.
4. `tests/api/`: rotas com `TestClient` e `ExtratorFalso`; erros 422 e 415.

**Pronto quando:**
- [ ] `python -m destila.api --falso` abre em `http://localhost:8000` e a aba Extrator funciona
- [ ] Testes da API e das evidências passando, CI verde
- [ ] No PR, um print da tela. O João Vitor testa com o aluno de verdade no PC dele

**Prompt para o agente:**

```text
Leia AGENTS.md, docs/PROJETO.md, docs/api.md e a tarefa A4 em docs/tarefas/frente-a.md. Estou na
branch frente-a. Implemente a A4 seguindo exatamente os formatos de docs/api.md: evidências por
regras, a API em FastAPI com o ExtratorFalso para os testes e a aba Extrator em web/ (HTML, CSS e
JavaScript sem build, servidos pela própria API). Os testes não podem carregar modelo. Mostre o
plano antes e, no fim, como abrir a tela com --falso.
```

---

## A6: lote, painel de jurimetria e "Como funciona"

- **Prazo:** quarta 09/12 · **Depende de:** A4, A5 e B3 (extração do corpus, sex 04/12)

**O que fazer.**
1. `src/destila/jurimetria.py` (`python -m destila.jurimetria`): lê
   `data/processed/jurimetria/documentos.jsonl` e `predicoes.jsonl` e grava
   `resultados/jurimetria.json` no formato de `docs/api.md` (por segmento, por resultado, faixas de
   valor, órgãos julgadores com mais casos). Testes com dados fictícios.
2. Rotas `/api/lote` (CSV até 200 linhas), `/api/jurimetria` e `/api/metricas`.
3. Abas **Lote** (enviar CSV, baixar o resultado), **Jurimetria** (gráficos com Chart.js) e
   **Como funciona** (diagrama das camadas, curva de `/api/metricas`, tamanho dos modelos).
4. Ajuste visual para o vídeo: tela inteira legível em 1920×1080 com zoom de 125%.

**Pronto quando:**
- [x] As 4 abas funcionando com `--falso` e com o aluno de verdade
- [x] `resultados/jurimetria.json` no repositório e três frases de leitura do painel no PR
      (por exemplo: setor com maior indenização mediana)

**Prompt para o agente:**

```text
Leia docs/api.md e a tarefa A6 em docs/tarefas/frente-a.md. Estou na branch frente-a com a A4
pronta. Implemente destila.jurimetria com testes, as rotas /api/lote, /api/jurimetria e
/api/metricas e as abas Lote, Jurimetria e Como funciona em web/, com Chart.js. Siga os formatos
de docs/api.md. Mostre o plano antes.
```

---

## A3: seções de dados e de produto do relatório final

- **Prazo:** quinta 10/12 · **Depende de:** A2, A5 e A6
- **Status:** pronta (PR #36). A subseção "Aplicação web e jurimetria" da 03 e as figuras 8 e 9 da
  07 entraram pela `frente-b` (10/12).

Renomeado para `docs/relatorio/04-dados.md` (o seu rascunho). Complete com os números da revisão do
gabarito e com o corpus de jurimetria. Escreva também a sua parte de `docs/relatorio/07-produto.md`
(API, tela e painel, com prints). Regras em `docs/relatorio/README.md`.

---

## Vídeo: gravação da tela

- **Passou para o João Vitor** (decisão de 10/12): ele grava as tomadas no desktop, com o aluno em
  GPU, seguindo a seção "Gravação da tela" de `docs/video.md`. A narração também é dele (decisão
  de 07/12).
