## Dados e gabarito

Usamos ementas de acórdãos do Tribunal de Justiça de São Paulo (TJSP) de 2024,
obtidas do [corpus RepoJus](https://huggingface.co/datasets/andrebadini/repojus),
publicado sob licença CC BY 4.0. Fixamos a revisão
`843022d01aec410de32f06e96d19a9141b7cb0dc` para reproduzir a amostragem. Nesse
recorte do TJSP, o corpus disponibiliza o texto da ementa. A extração se limita
às informações que podem ser determinadas a partir desse resumo.

O arquivo de origem continha 36.133 registros. Desses, 15.018 eram apelações
cíveis e 5.657 tinham um assunto oficial contemplado no mapa de segmentos do
projeto. Entre essas, 2.623 mencionavam dano moral no singular ou no plural.
Depois de remover sete textos repetidos pelo hash do corpus, restaram 2.616
ementas elegíveis. Sorteamos 500 com semente 42. As primeiras 100 formaram o
conjunto de teste, reservado para avaliação, e as outras 400 ficaram no conjunto
disponível para treinamento. Bancos e financeiras somam 328 das 500 ementas,
incluindo 67 das 100 de teste. Essa concentração deve ser considerada ao
interpretar a métrica agregada. [Script de amostragem](../../src/destila/dados/amostra.py)

A avaliação de acerto usa quatro campos de referência por ementa: o resultado
do recurso, o reconhecimento do dano moral, o valor final da indenização e o
segmento da empresa. A planilha obtém o segmento do assunto oficial e sugere o
resultado por expressões no fim da ementa. A regra sugeriu um resultado em 75
das 100 ementas. A revisão humana conferiu o resultado e resolveu os campos de
dano moral em 52 min e 31 s. A regra coincidiu com 73 dos rótulos revisados,
ou 97,3% das 75 sugestões e 73% das 100 ementas de teste. Dois casos com
sugestão ficaram sem resultado definido na revisão. Quando a ementa não
informa o valor final, o campo fica como `null`.
[Planilha de revisão](../../data/processed/gabarito_revisao.csv) ·
[PR do gabarito](https://github.com/JoaoPrissao/oficina-destilacao-juridica/pull/26)

As 2.116 ementas elegíveis restantes formam o corpus de jurimetria. Elas seguem
o mesmo recorte e não compartilham IDs ou textos com as 500 da amostra principal.
O painel usa as previsões do aluno treinado com 400 respostas do professor.
[Corpus de jurimetria](../../data/processed/jurimetria/documentos.jsonl) ·
[Previsões](../../data/processed/jurimetria/predicoes.jsonl)
