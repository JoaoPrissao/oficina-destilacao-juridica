## Objetivos do projeto

### Objetivo geral

Construir, por engenharia reversa de um modelo de linguagem tratado como caixa-preta, um extrator
de informações de ementas de acórdãos que funcione inteiramente no computador do usuário, e
verificar o que essa cópia revela sobre o modelo original e sobre os textos usados para criá-la.

### Objetivos específicos

1. Montar, a partir de uma base pública, uma amostra de 500 ementas de apelações cíveis do TJSP com
   pedido de dano moral, sem textos repetidos, dividida em 400 para consulta ao professor e 100
   para teste, e um gabarito dessas 100 revisado à mão, sem uso de IA.
2. Definir o esquema de extração com quatro campos presentes na ementa (resultado do recurso,
   reconhecimento do dano moral, valor da indenização e setor da empresa) e validar cada resposta
   contra esse esquema.
3. Reconstruir o comportamento do professor num aluno 15 vezes menor usando apenas as respostas do
   professor, e medir fidelidade (concordância com o professor) e acerto (concordância com o
   gabarito) com 0, 50, 150 e 400 consultas.
4. Comparar a escolha das ementas consultadas por sorteio com a escolha por diversidade de texto,
   e testar se corrigir o setor pelo assunto oficial do tribunal faz o aluno superar o professor.
5. Verificar se é possível provar que o aluno foi copiado do professor pelos erros que ele herda
   (impressão digital) e se o aluno guarda textos do treino, com teste de pertencimento e frases
   secretas inseridas no treino (canários).
6. Entregar o aluno como uma aplicação web local (API e tela) que extrai uma ementa colada, um PDF
   ou um lote em CSV, mostra os trechos que justificam cada campo e traz um painel de jurimetria
   com as 2.116 ementas do recorte que ficaram fora da amostra.
7. Estimar o custo de extrair 1.000 ementas com o aluno, com o professor local e com APIs
   comerciais, com fonte e data para cada preço.

### O que mudou desde a Parte II

Os objetivos da Parte II foram escritos antes de examinarmos o corpus por dentro. A Parte IV já
registrou a principal mudança: no TJSP, o RepoJus traz só a ementa, e não o acórdão completo, então
o esquema passou de 11 para 4 campos. A tabela resume o restante.

| Item | Parte II (16/10) | Entrega final |
|---|---|---|
| Documentos | acórdãos completos, até 6.000 | 500 ementas do TJSP de 2024 |
| Campos | 11 | 4 |
| Gabarito | automático nos metadados, 80 anotados à mão com dupla anotação | 100 revisados à mão por um anotador |
| Professor | Qwen2.5-14B em GPU na nuvem | Qwen2.5-7B no Ollama, no computador da equipe |
| Consultas | de 100 a 1.600, sorteio e diversidade | 50, 150 e 400 por sorteio; 50 e 150 por diversidade |
| Vazamento | canários, pertencimento e extração por prefixo | pertencimento e canários na versão `completa` do aluno |
| Novos | | aluno com o setor corrigido, impressão digital, painel de jurimetria, custo |
| Produto | linha de comando, API e tela | API e tela web servidas no computador, com painel |

O aluno de 1,5 bilhão de parâmetros, previsto como reserva, não foi necessário. A validação do
esquema com advogados ficou para trabalhos futuros.
