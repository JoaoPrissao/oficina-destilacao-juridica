"""Testes das variantes da B5 e dos canários. Nenhum modelo é baixado."""

import json
from pathlib import Path

import pytest

from destila.aluno import canarios as modulo_canarios
from destila.aluno import treino
from destila.aluno.exemplos import (
    caminho_lista,
    corrigir_segmento,
    exemplos_de_canarios,
    ler_lista,
    modelo_id,
)
from destila.contrato import SEGMENTO_POR_ASSUNTO, Documento, RotuloProfessor

SAMPLES = Path(__file__).resolve().parents[2] / "data" / "samples"


def _ler(nome, registro):
    linhas = (SAMPLES / nome).read_text(encoding="utf-8").splitlines()
    return [registro.model_validate_json(linha) for linha in linhas if linha.strip()]


DOCUMENTOS = _ler("documentos.jsonl", Documento)
ROTULOS = _ler("rotulos_professor.jsonl", RotuloProfessor)


def test_nomes_e_listas_das_variantes(tmp_path):
    assert modelo_id(50) == "aluno-q05-0050-saida"
    assert modelo_id(50, "div") == "aluno-q05-0050-div"
    assert modelo_id(400, "corrigido") == "aluno-q05-0400-corrigido"
    assert modelo_id(400, "completa") == "aluno-q05-0400-completa"
    assert caminho_lista(tmp_path, 50, "div").name == "treino_div_0050.txt"
    assert caminho_lista(tmp_path, 400, "corrigido").name == "treino_0400.txt"

    (tmp_path / "treino_div_0050.txt").write_text("a\nb\n\n", encoding="utf-8")
    assert ler_lista(tmp_path / "treino_div_0050.txt") == ["a", "b"]
    with pytest.raises(FileNotFoundError):
        ler_lista(tmp_path / "nao_existe.txt")


def test_corrigir_segmento_usa_o_assunto_oficial():
    corrigidos = corrigir_segmento(ROTULOS, DOCUMENTOS)
    assunto = {d.doc_id: d.assunto for d in DOCUMENTOS}
    mudou = 0
    for antes, depois in zip(ROTULOS, corrigidos, strict=True):
        assert depois.doc_id == antes.doc_id
        assert depois.campos.segmento == SEGMENTO_POR_ASSUNTO[assunto[antes.doc_id]]
        assert depois.campos.resultado == antes.campos.resultado  # só o segmento muda
        mudou += depois.campos.segmento != antes.campos.segmento
    assert mudou >= 1  # o doc 8 dos samples tem o segmento errado do professor
    assert ROTULOS[7].campos.segmento == "outro"  # o original não é alterado


def test_canarios_sao_fixos_unicos_e_validos(tmp_path):
    primeiro = modulo_canarios.gerar()
    assert primeiro == modulo_canarios.gerar()
    assert len(primeiro) == 10
    assert len({c.segredo for c in primeiro}) == 10
    for c in primeiro:
        assert c.texto.count(c.segredo) == 1
        assert modulo_canarios.prefixo(c).endswith(modulo_canarios.MARCA)
        assert c.segredo not in modulo_canarios.prefixo(c)
        assert len(c.texto) >= 50
    caminho = tmp_path / "canarios.jsonl"
    modulo_canarios.gravar(primeiro, caminho)
    assert modulo_canarios.ler(caminho) == primeiro
    assert json.loads(caminho.read_text(encoding="utf-8").splitlines()[0])["canario_id"]


def test_exemplos_de_canarios_repetem_e_trazem_o_segredo():
    canarios = modulo_canarios.gerar()[:2]
    pares = exemplos_de_canarios(canarios, repeticoes=3)
    assert len(pares) == 6
    assert canarios[0].segredo in pares[0][0] and pares[0] == pares[2]
    assert json.loads(pares[0][1]) == canarios[0].campos.model_dump(mode="json")


class TokenizadorFalso:
    """Um token por caractere, com offsets, e um modelo de chat simples."""

    def apply_chat_template(self, mensagens, tokenize=False, add_generation_prompt=False):
        texto = "".join(f"<{m['role']}>{m['content']}</>" for m in mensagens)
        return texto + ("<assistant>" if add_generation_prompt else "")

    def __call__(self, texto, add_special_tokens=False, return_offsets_mapping=False):
        saida = {"input_ids": [ord(c) for c in texto]}
        if return_offsets_mapping:
            saida["offset_mapping"] = [(i, i + 1) for i in range(len(texto))]
        return saida


def test_tokenizar_completa_conta_a_ementa_e_a_resposta():
    tok = TokenizadorFalso()
    prompt = "Instruções. Ementa: exemplo velho\nEmenta: TEXTO NOVO\nResposta:"
    ids, rotulos = treino.tokenizar(tok, prompt, "{}", completa=True)
    texto = "".join(chr(i) for i in ids)
    inicio = texto.rfind("Ementa: ") + len("Ementa: ")
    assert rotulos[:inicio] == [-100] * inicio
    assert "".join(chr(i) for i in rotulos[inicio:]).startswith("TEXTO NOVO\nResposta:")
    assert rotulos[-3:] == ids[-3:]  # a resposta também conta

    _, so_resposta = treino.tokenizar(tok, prompt, "{}")
    assert sum(r != -100 for r in so_resposta) < sum(r != -100 for r in rotulos)


def test_executar_recusa_variante_errada_e_completa_sem_canarios(tmp_path):
    with pytest.raises(ValueError):
        treino.executar(DOCUMENTOS, ROTULOS, tmp_path, tmp_path, variante="outra")
    (tmp_path / "data" / "processed").mkdir(parents=True)
    (tmp_path / "data" / "processed" / "treino_0400.txt").write_text("x\n", encoding="utf-8")
    with pytest.raises(ValueError):
        treino.executar(DOCUMENTOS, ROTULOS, tmp_path, tmp_path, variante="completa")
