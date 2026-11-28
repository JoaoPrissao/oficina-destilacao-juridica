# API e tela web (Destila Jus)

A aplicação é uma API em FastAPI que também serve a tela (pasta `web/`, HTML, CSS e JavaScript
sem etapa de build). Roda no PC com a GPU, mas também em CPU (mais devagar).

```powershell
python -m pip install -e ".[web,modelo]"
python -m destila.api                      # http://localhost:8000, aluno de 400 em modelos/
python -m destila.api --falso              # aluno falso: para desenvolver a tela sem modelo
```

Este arquivo é o contrato entre a API e a tela. Mudou um formato aqui, mude o código e os testes
no mesmo PR.

## Organização do código

| Arquivo | O que tem |
|---|---|
| `src/destila/api/app.py` | `criar_app(extrator, professor=None) -> FastAPI`: as rotas, sem carregar modelo nenhum |
| `src/destila/api/extrator.py` | protocolo `Extrator` (`nome`, `extrair(texto) -> Resultado`), `AlunoLocal` (usa `destila.aluno.treino.carregar` e `prever`) e `ExtratorFalso` (para testes e `--falso`) |
| `src/destila/api/__main__.py` | linha de comando: `--adaptador`, `--porta`, `--falso`, `--sem-professor` |
| `src/destila/evidencias.py` | `evidencias(texto, campos) -> dict`: os trechos do texto que justificam cada campo (regras, sem modelo) |
| `src/destila/jurimetria.py` | agrega as extrações do corpus de jurimetria em `resultados/jurimetria.json` |
| `web/index.html`, `web/app.js`, `web/estilo.css` | a tela, com as abas Extrator, Lote, Jurimetria e Como funciona |
| `tests/api/` | testes com `fastapi.testclient.TestClient` e `ExtratorFalso` |

## Rotas

Todas as rotas da API ficam em `/api/...`. A raiz `/` devolve `web/index.html` e `/web/...` os
arquivos estáticos.

### `GET /api/saude`

```json
{"status": "ok", "modelo": "aluno-q05-0400-saida", "aparelho": "cuda", "professor_disponivel": false}
```

### `POST /api/extrair`

Entrada (JSON): `{"texto": "APELAÇÃO – ...", "comparar_professor": false}`. `texto` com pelo menos
50 caracteres, senão 422.

Saída:

```json
{
  "modelo": "aluno-q05-0400-saida",
  "texto_usado": "APELAÇÃO – ... (depois de texto_da_ementa)",
  "campos": {"resultado": "nao_provido", "dano_moral_reconhecido": true,
             "valor_dano_moral": 8000.0, "segmento": "banco_financeira"},
  "json_valido": true,
  "alertas": [],
  "evidencias": {
    "resultado": [{"inicio": 812, "fim": 834, "trecho": "Recurso não provido"}],
    "valor_dano_moral": [{"inicio": 640, "fim": 652, "trecho": "R$ 8.000,00"}]
  },
  "segundos": 2.31,
  "professor": null
}
```

- `campos` é `null` quando o aluno não devolve JSON válido (`json_valido: false`).
- `alertas` vem de `destila.contrato.alertas`.
- `evidencias`: posições em `texto_usado`. Campo sem trecho encontrado fica de fora.
- `professor`: com `comparar_professor: true` e o Ollama ligado,
  `{"modelo": "qwen2.5:7b", "campos": {...}, "segundos": 6.1}`; senão `null`.

### `POST /api/extrair/arquivo`

Formulário com um arquivo `arquivo` (`.txt` ou `.pdf`, até 2 MB). O texto do PDF sai com `pypdf`.
Mesma saída de `/api/extrair`. Arquivo de outro tipo: 415.

### `POST /api/lote`

Formulário com um arquivo `arquivo` (`.csv`, separador `;` ou `,`, UTF-8), com a coluna `texto` e,
opcionalmente, `id`. Até 200 linhas (mais que isso: 413). Devolve um CSV para baixar
(`text/csv; charset=utf-8`, separador `;`) com `id`, os 4 campos, `json_valido` e `alertas`
(separados por ` | `).

### `GET /api/jurimetria`

Devolve `resultados/jurimetria.json` (gerado por `python -m destila.jurimetria`, tarefa A6):

```json
{
  "n": 2015,
  "modelo": "aluno-q05-0400-saida",
  "por_segmento": [{"segmento": "banco_financeira", "n": 1100, "taxa_dano_reconhecido": 0.62,
                    "valor_mediano": 5000.0, "valor_medio": 6830.5}],
  "por_resultado": {"nao_provido": 900, "parcialmente_provido": 800, "provido": 280,
                    "nao_conhecido": 30, "outro": 5},
  "valores": [{"faixa": "até 2 mil", "n": 120}, {"faixa": "2 a 5 mil", "n": 300}],
  "por_orgao": [{"orgao": "20ª Câmara de Direito Privado", "n": 90, "taxa_provimento": 0.31}]
}
```

Se o arquivo não existir: 404 com `{"detail": "rode python -m destila.jurimetria"}`.

### `GET /api/metricas`

As linhas de `resultados/metricas.csv` (tarefa C2) em JSON, para o gráfico da aba "Como funciona".
Se o arquivo não existir: lista vazia.

## Tela (abas)

1. **Extrator**: caixa de texto, botão "Extrair", envio de `.txt` ou `.pdf`, caixa "comparar com o
   professor". Mostra os 4 campos em cartões, os alertas, o tempo e o texto com os trechos das
   evidências destacados. Botão com uma ementa de exemplo.
2. **Lote**: envio de um CSV, barra de progresso simples, botão para baixar o resultado.
3. **Jurimetria**: gráficos de `/api/jurimetria` (barras por segmento, faixa de valores, resultado).
4. **Como funciona**: o diagrama das camadas, a curva de `/api/metricas` e o tamanho dos modelos.

Fontes grandes e contraste alto: a tela vai aparecer no vídeo de 3 minutos.
