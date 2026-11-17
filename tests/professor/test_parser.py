"""Testes de unidade do interpretador da resposta do professor (destila.professor.parser)."""

from typing import get_args

import pytest

from destila.contrato import Segmento
from destila.professor.parser import (
    booleano,
    extrair_json,
    interpretar_resposta,
    normalizar_enum,
    valor_em_reais,
)

RESULTADOS = ("provido", "parcialmente_provido", "nao_provido", "nao_conhecido", "outro")
SEGMENTOS = get_args(Segmento)


# --- valores em reais ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        ("R$ 10.000,00", 10000.0),
        ("R$ 1.234.567,89", 1234567.89),
        ("10000", 10000.0),
        ("5.000", 5000.0),
        ("1500.50", 1500.5),
        ("R$ 8.000", 8000.0),
        (8000, 8000.0),
        (2500.75, 2500.75),
    ],
)
def test_valor_em_reais_converte_formatos_comuns(entrada, esperado):
    assert valor_em_reais(entrada) == pytest.approx(esperado)


@pytest.mark.parametrize("entrada", [None, "", "não informado", "null", "-"])
def test_valor_em_reais_trata_vazio_como_none(entrada):
    assert valor_em_reais(entrada) is None


def test_valor_em_reais_rejeita_texto_por_extenso():
    with pytest.raises(ValueError):
        valor_em_reais("dez mil reais")


# --- enums e booleanos --------------------------------------------------------------


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        ("Parcialmente provido", "parcialmente_provido"),
        ("NÃO PROVIDO", "nao_provido"),
        ("não-conhecido", "nao_conhecido"),
        ("desprovido", "nao_provido"),
        ("embargos acolhidos", "outro"),
        ("não informado", None),
        (None, None),
    ],
)
def test_normalizar_resultado(entrada, esperado):
    assert normalizar_enum(entrada, RESULTADOS) == esperado


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [(True, True), ("sim", True), ("Não", False), ("false", False), ("talvez", None), (None, None)],
)
def test_booleano(entrada, esperado):
    assert booleano(entrada) is esperado


# --- localização do JSON na resposta ------------------------------------------------


def test_extrair_json_de_resposta_limpa():
    assert extrair_json('{"resultado": "provido"}') == {"resultado": "provido"}


def test_extrair_json_dentro_de_bloco_de_codigo_com_texto_em_volta():
    resposta = 'Segue a extração:\n```json\n{"unanimidade": true}\n```\nQualquer dúvida, avise.'
    assert extrair_json(resposta) == {"unanimidade": True}


def test_extrair_json_ignora_chave_solta_antes_do_objeto():
    resposta = 'Formato {campo: valor}. Resposta: {"classe": "Apelação Cível"}'
    assert extrair_json(resposta) == {"classe": "Apelação Cível"}


@pytest.mark.parametrize("resposta", ["Não consegui ler o documento.", '{"resultado": "provido"'])
def test_extrair_json_devolve_none_sem_objeto_valido(resposta):
    assert extrair_json(resposta) is None


# --- resposta completa ----------------------------------------------------------------


def test_interpretar_resposta_normaliza_e_valida():
    resposta = """Segue a extração:
    ```json
    {"resultado": "Parcialmente provido",
     "dano_moral_reconhecido": "sim",
     "valor_dano_moral": "R$ 10.000,00",
     "segmento": "Banco",
     "comentario": "campo extra que o modelo inventou"}
    ```"""
    extracao, valido = interpretar_resposta(resposta)
    assert valido
    assert extracao.resultado == "parcialmente_provido"
    assert extracao.dano_moral_reconhecido is True
    assert extracao.segmento == "banco_financeira"
    assert extracao.valor_dano_moral == 10000.0


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        ("Energia elétrica", "energia_saneamento"),
        ("operadora de saúde", "plano_saude"),
        ("companhia aérea", "transporte_aereo"),
        ("seguradora", "seguro"),
        ("padaria", "outro"),
    ],
)
def test_normalizar_segmento(entrada, esperado):
    assert normalizar_enum(entrada, SEGMENTOS) == esperado


def test_interpretar_resposta_sem_json_e_invalida():
    assert interpretar_resposta("Desculpe, não entendi o documento.") == (None, False)


def test_interpretar_resposta_com_valor_negativo_e_invalida():
    assert interpretar_resposta('{"valor_dano_moral": -10}') == (None, False)


def test_interpretar_resposta_com_valor_ilegivel_e_invalida():
    assert interpretar_resposta('{"valor_dano_moral": "dez mil"}') == (None, False)
