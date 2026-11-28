# Contrato de dados (v2.0)

O formato dos arquivos que passam de uma frente para outra. O código é
`src/destila/contrato.py`, que é a referência: se este texto e o código discordarem, vale o código.

**Mudança no contrato só com o OK do João**, com aumento de `VERSAO_CONTRATO` e aviso no grupo.

## Regras gerais

- Arquivos **JSONL** em UTF-8, um objeto por linha, em `data/processed/`.
- `doc_id`: os 16 primeiros caracteres hexadecimais do `normalized_hash` do RepoJus.
- Datas em ISO (`AAAA-MM-DD`). Valores em reais como número (`10000.0`), nunca texto.
- `null` em um campo extraído significa "a ementa não diz".
- Exemplos fictícios de todos os arquivos estão em `data/samples/`. Use-os para começar antes
  dos dados reais existirem.
- Todo arquivo entregue passa no validador:

```bash
python -m destila.contrato validar data/processed/documentos.jsonl --tipo documentos
python -m destila.contrato validar data/processed/gabarito.jsonl --tipo gabarito
python -m destila.contrato validar data/processed/rotulos_professor.jsonl --tipo rotulos
python -m destila.contrato validar data/processed/predicoes/aluno-q05-0400-saida.jsonl --tipo predicoes
```

## O que o modelo extrai: `Extracao`

```json
{"resultado": "parcialmente_provido", "dano_moral_reconhecido": true,
 "valor_dano_moral": 6000.0, "segmento": "banco_financeira"}
```

| Campo | Valores | Exemplo na ementa |
|---|---|---|
| `resultado` | `provido`, `parcialmente_provido`, `nao_provido`, `nao_conhecido`, `outro` | "Recurso parcialmente provido." |
| `dano_moral_reconhecido` | `true`, `false`, `null` | "Dano moral configurado" / "mero aborrecimento" |
| `valor_dano_moral` | número em reais ou `null`; o valor **final** fixado | "majorada para R$ 10.000,00" → `10000.0` |
| `segmento` | `banco_financeira`, `telecom`, `transporte_aereo`, `energia_saneamento`, `plano_saude`, `seguro`, `outro` | "instituição financeira" |

## Arquivos

### `documentos.jsonl` (Frente A)

```json
{"doc_id": "a1b2c3d4e5f60718", "tribunal": "TJSP", "processo": "1001234-88.2023.8.26.0100",
 "data_julgamento": "2024-03-15", "orgao_julgador": "12ª Câmara de Direito Privado",
 "relator": "Nome", "assunto": "Bancários", "texto": "APELAÇÃO – ...", "n_chars": 1335,
 "conjunto": "teste",
 "origem": {"dataset": "andrebadini/repojus", "revisao": "843022d01aec410de32f06e96d19a9141b7cb0dc", "url": "https://esaj..."}}
```

- `conjunto`: `pool` (400, podem ir ao professor e ao treino) ou `teste` (100, nunca treinam).
- `processo` inválido no padrão CNJ vira `null` (o validador recusa número inválido).
- Sem textos repetidos.

### `gabarito.jsonl` (Frente A)

```json
{"doc_id": "a1b2c3d4e5f60718", "anotador": "joao-victor", "campos": {...Extracao...}, "observacao": ""}
```

Só para os 100 documentos de `teste`. Os 4 campos sempre presentes (`null` quando a ementa não diz).

### `rotulos_professor.jsonl` (Frente B)

```json
{"doc_id": "...", "modelo": "qwen2.5:7b", "prompt_versao": "p1", "saida_bruta": "{...}",
 "campos": {...Extracao ou null...}, "json_valido": true, "segundos": 3.2}
```

Um por documento (os 500). O número de linhas do `pool` usadas no treino é o eixo x da curva.
As listas de cada treino ficam em `data/processed/treino_<orçamento>.txt` e o resumo do treino
em `data/processed/treino_resumo.json`.

### `predicoes/<modelo_id>.jsonl` (Frente B)

```json
{"doc_id": "...", "modelo_id": "aluno-q05-0400-saida", "saida_bruta": "{...}",
 "campos": {...Extracao ou null...}, "json_valido": true, "latencia_s": 1.1}
```

Um arquivo por modelo, só com os 100 de `teste`. Nomes dos modelos:

| `modelo_id` | O que é |
|---|---|
| `aluno-q05-base` | Qwen2.5-0.5B sem treino (ponto zero da curva e linha de base da auditoria) |
| `aluno-q05-0050-saida` | treinado com 50 rótulos, aprende só a resposta |
| `aluno-q05-0150-saida` | treinado com 150 rótulos |
| `aluno-q05-0400-saida` | treinado com os 400 rótulos (modelo da demonstração) |
| `aluno-q05-0050-div`, `aluno-q05-0150-div` | 50 e 150 exemplos escolhidos por diversidade (C5), só a resposta |
| `aluno-q05-0400-corrigido` | 400 rótulos com o `segmento` trocado pelo do assunto oficial (B5) |
| `aluno-q05-0400-completa` | 400 rótulos e os canários, aprende a ementa e a resposta (B5, para a C3) |

As listas de treino ficam em `data/processed/treino_<orçamento>.txt` (sorteio) e
`data/processed/treino_<estratégia>_<orçamento>.txt` (por exemplo `treino_div_0050.txt`), um
`doc_id` por linha.

### Fase 2

- `data/processed/canarios.jsonl` (B5, `python -m destila.aluno.canarios`): 10 ementas fictícias,
  uma por linha, com `canario_id`, `texto`, `segredo` (o "código sigiloso" inventado) e `campos`
  (`Extracao`). Só entram no treino `completa`, 3 vezes cada. `destila.aluno.canarios.prefixo(c)`
  dá o texto até o segredo, para o teste de extração da C3.
- `data/processed/jurimetria/documentos.jsonl` (A5): as ementas do recorte que **não** estão nas
  500, no formato `Documento` (`conjunto` = `teste`, porque nunca treinam).
- `data/processed/jurimetria/predicoes.jsonl` (B3): a extração do aluno de 400 para cada uma, no
  formato `Predicao`.
- `resultados/jurimetria.json` (A6): agregados para o painel, no formato descrito em `docs/api.md`.

### Saídas da Frente C (formato livre, mas versionadas)

- `resultados/metricas.csv`: uma linha por modelo e referência (`gabarito` ou `professor`).
- `resultados/curva.png`: acerto e fidelidade por número de consultas.
- `resultados/selecao.md` (C5), `resultados/impressao_digital.md` (C6),
  `resultados/auditoria.md` (C3): números, gráfico e leitura de cada experimento.
