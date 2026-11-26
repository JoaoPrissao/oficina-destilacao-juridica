# Definições das métricas de avaliação

As métricas avaliam as previsões dos modelos (`data/processed/predicoes/<modelo_id>.jsonl`) no
conjunto de teste sobre os 4 campos definidos no contrato (`src/destila/contrato.py`):
`resultado`, `dano_moral_reconhecido`, `valor_dano_moral` e `segmento`.

## Validade

Fração dos documentos de teste cuja previsão possui `json_valido = true`:

$$\text{Validade} = \frac{\text{documentos com } \texttt{json\_valido = true}}{N}$$

onde $N$ é o número de documentos de teste avaliados.

## Acerto por campo

Fração dos documentos de teste em que o campo previsto pelo modelo é igual ao campo anotado em
`gabarito.jsonl`:

- **Igualdade em campos categóricos e booleanos** (`resultado`, `dano_moral_reconhecido`,
  `segmento`): o valor previsto deve ser idêntico ao do gabarito.
- **Igualdade em `valor_dano_moral`**: quando ambos são numéricos, conta como acerto se
  $|v_{\text{previsto}} - v_{\text{esperado}}| < 0{,}01$ (tolerância de R\$ 0,01).
- **Valores ausentes (`null`)**: `null` previsto contra `null` na referência conta como acerto.
  `null` contra valor preenchido (ou vice-versa) conta como erro.
- **JSON inválido (`json_valido = false`)**: a previsão erra todos os 4 campos naquele documento,
  independentemente do conteúdo de `saida_bruta`.

## Fidelidade por campo

Calculada com a **mesma regra do acerto por campo**, substituindo `gabarito.jsonl` pelas respostas
do modelo professor em `rotulos_professor.jsonl` para os mesmos `doc_id`s do conjunto de teste.

- O **acerto** mede se o aluno resolve corretamente a tarefa jurídica segundo o gabarito humano.
- A **fidelidade** mede quanto do comportamento do professor foi reproduzido pelo aluno — inclusive
  quando o professor erra em relação ao gabarito.

## Média macro

Média aritmética simples das métricas dos 4 campos avaliados:

$$\text{Média macro} = \frac{1}{4}\sum_{c \in \text{campos}} \text{métrica}(c)$$

Essa formulação dá o mesmo peso aos 4 campos extraídos.

## Uso pela linha de comando

```bash
python -m destila.avaliacao \
  --predicoes data/samples/predicoes/aluno-exemplo-a.jsonl \
  --referencia data/samples/gabarito.jsonl \
  --tipo-referencia gabarito \
  --csv
```

Com `--csv`, o comando acrescenta uma linha com o resultado em `resultados/metricas.csv`
(ou em outro caminho passado após `--csv`).
