# Frente B: professor, aluno e demonstração

**Responsável:** João Vitor Prissão Oliveira (também coordena) · **Branch:** `frente-b`

Você consulta a caixa-preta, treina o aluno no Colab, conduz a demonstração e monta a apresentação.
Também revisa e faz o merge dos PRs de todos no mesmo dia em que chegarem.

| Tarefa | Prazo | Status |
|---|---|---|
| B0: base do repositório e coordenação | sex 27/11 | falta compartilhar a pasta do Drive |
| B1: professor rotula as 500 ementas | sex 27/11 | **pronta**: 500 rótulos, 100% JSON válido, 5,7 s por ementa |
| B2: aluno e previsões | sáb 28/11 | **pronta**: igual ao professor nos 4 campos em 8, 60, 67 e 70 de 100 (0, 50, 150 e 400) |
| B3: demonstração ao vivo | dom 29/11 | pronta (`python -m destila.aluno.demo`); falta ensaiar |
| B4: apresentação, relatório e ensaio | seg 30/11 | a fazer |

---

## B0: base do repositório e coordenação

- [x] Repositório, contrato, CI, tarefas, convites no GitHub.
- [ ] Compartilhar a pasta "Modelos Treinados" do Drive com os dois (editor).
- [ ] Revisar os PRs no mesmo dia: o critério é o "Pronto quando" de cada tarefa.

---

## B1: professor rotula as 500 ementas

- **Prazo:** sexta 27/11 · **Destrava:** B2

O código está pronto e testado: `prompts/p1.txt`, `src/destila/professor/prompt.py` (o mesmo
prompt para professor e aluno), `cliente.py` (Ollama pela API nativa, com `num_ctx` de 4096) e
`rotular.py` (com cache em `data/raw/`, retoma se cair).

**Como rodar** (no desktop com a GTX 1660 Super, Ollama ligado e `ollama pull qwen2.5:7b` feito):

```powershell
.\.venv\Scripts\python.exe -m destila.professor.rotular --limite 5     # teste rápido
.\.venv\Scripts\python.exe -m destila.professor.rotular                # as 500 (20 a 40 min)
.\.venv\Scripts\python.exe -m destila.contrato validar data/processed/rotulos_professor.jsonl --tipo rotulos
```

**Pronto quando:**
- [x] 500 linhas, validador ok, arquivo na `main` (27/11)
- [x] Para os slides: 500 de 500 com JSON válido; mediana de 5,7 s por ementa, 51 min no total
- [ ] Leitura rápida de 10 respostas ao lado das ementas, com os erros que você viu

Primeira observação para os slides: o professor marcou 68 ementas com segmento `outro`, embora
o assunto oficial sempre caia num dos 6 segmentos. É um erro do professor que o aluno vai copiar:
a fidelidade sobe e o acerto não acompanha.

---

## B2: aluno no Colab e previsões

- **Prazo:** sábado 28/11 · **Depende de:** B1 · **Destrava:** C2, C3 e B3

O código está pronto: `src/destila/aluno/exemplos.py` (orçamentos aninhados 50 ⊂ 150 ⊂ 400, só
`pool` com JSON válido, semente 42), `src/destila/aluno/treino.py` (LoRA com laço de treino
próprio, perda só na resposta, retoma depois de queda) e o notebook
`notebooks/b_treino_aluno.ipynb`. Testado de ponta a ponta em CPU com o modelo real.

**Como rodar no PC** (foi assim em 27/11, na GTX 1660 Super, cerca de 2 h e meia):

```powershell
.\.venv\Scripts\python.exe -m pip install torch --index-url https://download.pytorch.org/whl/cu126
.\.venv\Scripts\python.exe -m pip install -e ".[modelo]"
.\.venv\Scripts\python.exe -m destila.aluno.treino      # adaptadores em modelos/, fora do git
```

Se a Frente C for fazer a C3, copie `modelos/aluno-q05-0400-saida` para a pasta do Drive.

**Ou no Colab:**
1. No PC: `gh auth token` e copie o resultado.
2. Abra o notebook no Colab (link no README), ambiente com GPU T4, crie o segredo `GH_TOKEN` com o
   token e *Executar tudo*. Leva de 30 a 40 minutos.
3. O notebook treina 50, 150 e 400, salva os adaptadores na pasta "Modelos Treinados" do Drive,
   gera as previsões dos 4 modelos nas 100 de `teste`, confere no validador e publica na `main`.

**Pronto quando:**
- [ ] 4 arquivos em `data/processed/predicoes/`, validador ok
- [ ] `treino_0050.txt`, `treino_0150.txt`, `treino_0400.txt` e `treino_resumo.json` na `main`
- [ ] 3 adaptadores na pasta do Drive

---

## B3: demonstração ao vivo

- **Prazo:** domingo 29/11 · **Depende de:** B2

No PC: `python -m destila.aluno.demo` mostra os três exemplos e
`python -m destila.aluno.demo --ementa "APELAÇÃO – ..."` extrai uma ementa ao vivo (cerca de 2 s).
No Colab, a mesma coisa está na segunda parte do notebook: carrega o aluno de 400, mostra o tamanho (0,5 bilhão contra
7,6 bilhões de parâmetros), escolhe sozinha três ementas de teste (uma que o aluno acerta, uma em
que erra igual ao professor, uma em que erra sozinho) e tem uma célula para colar qualquer ementa.

- [ ] Rodar uma vez depois do gabarito pronto e escrever uma frase sobre cada exemplo
- [ ] Ensaiar no PC, com uma ementa curta já copiada para colar na hora

---

## B4: apresentação, relatório e ensaio

- **Prazo:** segunda 30/11 (apresentação na terça 01/12, a confirmar)

- **Até sábado 28/11:** criar a apresentação no Google Slides, na pasta do Drive, com um slide por
  tópico e o nome do responsável em cada um, e mandar o link no grupo.
- **Segunda 30/11:** juntar tudo, deixar com uma cara só, montar o relatório curto (Parte IV
  atualizada com os resultados) e fazer um ensaio com os três, com a demonstração ao vivo.

Roteiro sugerido (cerca de 12 slides, 10 minutos):
1. Título e equipe · 2. A pergunta: dá para copiar uma IA só perguntando? (João Vitor)
3. O problema jurídico e um exemplo de ementa · 4. Os dados · 5. O gabarito (João Victor)
6. Como copiamos: professor, aluno e o fluxo · 7. Demonstração ao vivo (João Vitor)
8. Como medimos · 9. A curva: acerto e fidelidade por número de consultas · 10. O aluno decorou o
treino? (Guilherme)
11. O que isso significa (para quem publica modelos e para o direito) · 12. Limitações e próximos
passos (João Vitor)
