"""Testes da montagem dos exemplos e das previsões do aluno. Nenhum modelo é baixado."""

import json
from pathlib import Path

from destila.aluno import treino
from destila.aluno.exemplos import (
    exemplos_de_treino,
    gravar_listas,
    gravar_predicoes,
    modelo_id,
    orcamentos,
    ordem_do_pool,
    predicao,
)
from destila.contrato import Documento, RotuloProfessor, validar_arquivo

SAMPLES = Path(__file__).resolve().parents[2] / "data" / "samples"


def _ler(nome, registro):
    linhas = (SAMPLES / nome).read_text(encoding="utf-8").splitlines()
    return [registro.model_validate_json(linha) for linha in linhas if linha.strip()]


DOCUMENTOS = _ler("documentos.jsonl", Documento)
ROTULOS = _ler("rotulos_professor.jsonl", RotuloProfessor)


def test_ordem_usa_so_o_pool_com_rotulo_valido_e_e_reproduzivel():
    ordem = ordem_do_pool(DOCUMENTOS, ROTULOS)
    pool = {d.doc_id for d in DOCUMENTOS if d.conjunto == "pool"}
    assert set(ordem) == pool  # nos samples todos os rótulos do pool são válidos
    assert ordem == ordem_do_pool(list(reversed(DOCUMENTOS)), ROTULOS)

    invalido = ROTULOS[0].model_copy(update={"json_valido": False, "campos": None})
    sem_um = ordem_do_pool(DOCUMENTOS, [invalido, *ROTULOS[1:]])
    assert ROTULOS[0].doc_id not in sem_um


def test_orcamentos_sao_aninhados_e_gravados(tmp_path):
    ordem = ordem_do_pool(DOCUMENTOS, ROTULOS)
    conjuntos = orcamentos(ordem, (2, 4))
    assert conjuntos[2] == conjuntos[4][:2]
    caminhos = gravar_listas(conjuntos, tmp_path)
    assert [c.name for c in caminhos] == ["treino_0002.txt", "treino_0004.txt"]
    assert caminhos[1].read_text(encoding="utf-8").split() == conjuntos[4]
    assert modelo_id(50) == "aluno-q05-0050-saida"


def test_exemplo_tem_o_prompt_e_o_json_do_professor():
    ids = ordem_do_pool(DOCUMENTOS, ROTULOS)[:2]
    pares = exemplos_de_treino(ids, DOCUMENTOS, ROTULOS)
    rotulo = next(r for r in ROTULOS if r.doc_id == ids[0])
    prompt, resposta = pares[0]
    assert prompt.rstrip().endswith("Resposta:")
    assert json.loads(resposta) == rotulo.campos.model_dump(mode="json")
    assert list(json.loads(resposta)) == [
        "resultado",
        "dano_moral_reconhecido",
        "valor_dano_moral",
        "segmento",
    ]


def test_previsoes_passam_no_validador(tmp_path):
    boa = predicao("294ec58aa1480825", "aluno-q05-0050-saida", ROTULOS[5].saida_bruta, 0.81234)
    ruim = predicao("3ce22971cf5aeea8", "aluno-q05-0050-saida", "resultado: provido", None)
    assert boa.json_valido and boa.latencia_s == 0.812
    assert not ruim.json_valido and ruim.campos is None
    caminho = tmp_path / "predicoes" / "aluno-q05-0050-saida.jsonl"
    gravar_predicoes([boa, ruim], caminho)
    assert validar_arquivo(caminho, "predicoes") == []


class TokenizadorFalso:
    """Um token por caractere, com um modelo de chat simples."""

    def apply_chat_template(self, mensagens, tokenize=False, add_generation_prompt=False):
        texto = "".join(f"<{m['role']}>{m['content']}</>" for m in mensagens)
        return texto + ("<assistant>" if add_generation_prompt else "")

    def __call__(self, texto, add_special_tokens=False):
        return {"input_ids": [ord(c) for c in texto]}


def test_tokenizar_esconde_o_prompt_da_perda():
    tok = TokenizadorFalso()
    ids, rotulos = treino.tokenizar(tok, "pergunta", '{"a": 1}')
    inicio = len("<user>pergunta</><assistant>")
    assert rotulos[:inicio] == [-100] * inicio
    assert "".join(chr(i) for i in rotulos[inicio:]) == '{"a": 1}</>'
    assert len(ids) == len(rotulos)

    ids_cortados, rotulos_cortados = treino.tokenizar(tok, "x" * 50, "{}", max_tokens=10)
    assert len(ids_cortados) == 10 and rotulos_cortados[-5:] == ids_cortados[-5:]
