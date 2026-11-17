"""Testes de unidade do cache de consultas ao professor (destila.professor.cache).

O professor real (um modelo de 14 bilhões de parâmetros na GPU) não entra aqui.
No lugar dele usamos um dublê: um backend falso que só conta quantas vezes foi chamado.
"""

import pytest

from destila.professor.cache import ProfessorComCache


class BackendFalso:
    nome_modelo = "professor-falso"

    def __init__(self):
        self.chamadas = 0

    def gerar(self, prompt: str) -> str:
        self.chamadas += 1
        return f'{{"classe": "resposta {self.chamadas}"}}'


@pytest.fixture
def backend():
    return BackendFalso()


def test_mesmo_documento_e_consultado_uma_vez(backend):
    professor = ProfessorComCache(backend=backend, prompt_versao="p1")
    primeira = professor.responder("doc-1", "texto do acórdão")
    segunda = professor.responder("doc-1", "texto do acórdão")
    assert primeira == segunda
    assert backend.chamadas == 1
    assert professor.consultas == 1


def test_documentos_diferentes_geram_consultas_diferentes(backend):
    professor = ProfessorComCache(backend=backend, prompt_versao="p1")
    professor.responder("doc-1", "a")
    professor.responder("doc-2", "b")
    assert professor.consultas == 2


def test_nova_versao_do_prompt_consulta_de_novo(backend):
    professor = ProfessorComCache(backend=backend, prompt_versao="p1")
    professor.responder("doc-1", "a")
    professor.prompt_versao = "p2"
    professor.responder("doc-1", "a")
    assert backend.chamadas == 2


def test_cache_salvo_e_recarregado_evita_nova_consulta(backend, tmp_path):
    arquivo = tmp_path / "cache.jsonl"
    original = ProfessorComCache(backend=backend, prompt_versao="p1")
    resposta = original.responder("doc-1", "a")
    original.salvar(arquivo)

    outro_backend = BackendFalso()
    recarregado = ProfessorComCache(backend=outro_backend, prompt_versao="p1")
    recarregado.carregar(arquivo)

    assert recarregado.responder("doc-1", "a") == resposta
    assert outro_backend.chamadas == 0
