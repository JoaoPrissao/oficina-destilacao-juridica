"""Verifica a sugestão de resultado e a conversão da planilha revisada."""

import csv
from pathlib import Path

import pytest

from destila.dados.gabarito import (
    COLUNAS,
    documentos_de_teste,
    exportar_planilha,
    ler_revisao,
    resultado_preliminar,
)


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("RECURSO PARCIALMENTE PROVIDO.", "parcialmente_provido"),
        ("Apelo provido em parte.", "parcialmente_provido"),
        ("Parcial provimento.", "parcialmente_provido"),
        ("Recurso não provido.", "nao_provido"),
        ("Recursos desprovidos.", "nao_provido"),
        ("Recurso improvido.", "nao_provido"),
        ("Nega-se provimento.", "nao_provido"),
        ("Negaram provimento.", "nao_provido"),
        ("Recurso não conhecido.", "nao_conhecido"),
        ("Recurso provido.", "provido"),
        ("Recurso da autora provido, recurso da ré desprovido.", None),
        ("Sentença preservada.", None),
        ("Recurso provido. " + "Fundamentação. " * 40, None),
    ],
)
def test_sugestao_de_resultado(texto, esperado):
    assert resultado_preliminar(texto) == esperado


@pytest.fixture
def planilha_exportada(tmp_path):
    origem = Path(__file__).resolve().parents[2] / "data/samples/documentos.jsonl"
    documentos = documentos_de_teste(origem)
    planilha = tmp_path / "revisao.csv"
    exportar_planilha(documentos, planilha)
    with planilha.open(encoding="utf-8-sig", newline="") as arquivo:
        linhas = list(csv.DictReader(arquivo, delimiter=";"))
    return planilha, documentos, linhas


def _salvar(planilha, linhas):
    with planilha.open("w", encoding="utf-8-sig", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=COLUNAS, delimiter=";")
        escritor.writeheader()
        escritor.writerows(linhas)


def test_exportacao_e_conversao(planilha_exportada):
    planilha, documentos, linhas = planilha_exportada
    assert [linha["doc_id"] for linha in linhas] == [doc.doc_id for doc in documentos]
    assert [linha["texto"] for linha in linhas] == [doc.texto for doc in documentos]
    for linha in linhas:
        assert linha["segmento"]
        assert not linha["dano_moral_reconhecido"] and not linha["valor_dano_moral"]
        assert not linha["revisado"]
        linha["revisado"] = "Sim"

    linhas[0].update(
        resultado="parcialmente_provido",
        dano_moral_reconhecido="sim",
        valor_dano_moral="4.000,50",
        observacao="Valor final após o recurso.",
    )
    linhas[1].update(dano_moral_reconhecido="não")
    _salvar(planilha, reversed(linhas))
    registros = ler_revisao(planilha, documentos, "pessoa-revisora")

    assert [r.doc_id for r in registros] == [doc.doc_id for doc in documentos]
    assert registros[0].anotador == "pessoa-revisora"
    assert registros[0].campos.dano_moral_reconhecido is True
    assert registros[0].campos.valor_dano_moral == 4000.50
    assert registros[0].observacao == "Valor final após o recurso."
    assert registros[1].campos.dano_moral_reconhecido is False
    assert registros[1].campos.valor_dano_moral is None


def test_conversao_rejeita_planilha_pendente_ou_incompleta(planilha_exportada):
    planilha, documentos, linhas = planilha_exportada
    with pytest.raises(ValueError, match="falta a confirmação da revisão"):
        ler_revisao(planilha, documentos, "pessoa-revisora")
    for linha in linhas:
        linha["revisado"] = "sim"
    _salvar(planilha, linhas[:-1])
    with pytest.raises(ValueError, match="faltam 1 documentos"):
        ler_revisao(planilha, documentos, "pessoa-revisora")
