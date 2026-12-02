"""Testes da seleção por diversidade (destila.avaliacao.selecao, C5)."""

from __future__ import annotations

from pathlib import Path

import pytest

from destila.aluno.exemplos import ler_jsonl, ler_lista
from destila.avaliacao.selecao import (
    documentos_elegiveis,
    gravar_listas_div,
    main,
    selecionar_listas,
    selecionar_por_diversidade,
)
from destila.contrato import Documento, Extracao, Origem, RotuloProfessor

PROCESSED = Path(__file__).resolve().parents[2] / "data" / "processed"
SAMPLES = Path(__file__).resolve().parents[2] / "data" / "samples"


def _doc(doc_id: str, texto: str, conjunto: str = "pool") -> Documento:
    return Documento(
        doc_id=doc_id,
        tribunal="TJSP",
        assunto="Bancários",
        texto=texto,
        n_chars=len(texto),
        conjunto=conjunto,
        origem=Origem(dataset="exemplo", revisao="r0"),
    )


def _rotulo(doc_id: str, *, valido: bool = True) -> RotuloProfessor:
    return RotuloProfessor(
        doc_id=doc_id,
        modelo="qwen2.5:7b",
        prompt_versao="p1",
        saida_bruta="{}" if valido else "quebrado",
        campos=Extracao(resultado="provido") if valido else None,
        json_valido=valido,
    )


def test_documentos_elegiveis_filtra_pool_e_rotulo_valido():
    docs = [
        _doc("b" * 16, "Ementa B " + "x" * 60, conjunto="pool"),
        _doc("a" * 16, "Ementa A " + "x" * 60, conjunto="pool"),
        _doc("c" * 16, "Ementa C " + "x" * 60, conjunto="pool"),
        _doc("d" * 16, "Ementa D " + "x" * 60, conjunto="teste"),
    ]
    rotulos = [
        _rotulo("a" * 16, valido=True),
        _rotulo("b" * 16, valido=True),
        _rotulo("c" * 16, valido=False),
        _rotulo("d" * 16, valido=True),
    ]
    elegiveis = documentos_elegiveis(docs, rotulos)
    assert [d.doc_id for d in elegiveis] == ["a" * 16, "b" * 16]


def test_gravar_listas_div_e_compativel_com_ler_lista(tmp_path):
    caminhos = gravar_listas_div({50: ["id1", "id2"], 150: ["id3"]}, tmp_path)
    assert [c.name for c in caminhos] == ["treino_div_0050.txt", "treino_div_0150.txt"]
    assert ler_lista(tmp_path / "treino_div_0050.txt") == ["id1", "id2"]
    assert ler_lista(tmp_path / "treino_div_0150.txt") == ["id3"]


def test_selecionar_por_diversidade_valida_entradas():
    with pytest.raises(ValueError, match="quantidade"):
        selecionar_por_diversidade([_doc("a" * 16, "x" * 60)], n=0)
    with pytest.raises(ValueError, match="vazia"):
        selecionar_por_diversidade([], n=2)


def test_selecionar_por_diversidade_escolhe_um_de_cada_grupo_e_usa_texto_da_ementa():
    pytest.importorskip("sklearn")

    prefixo_repetido = "APELAÇÃO CÍVEL. AÇÃO INDENIZATÓRIA. DANOS MORAIS. Ementa: "
    docs = [
        _doc("1" * 16, prefixo_repetido + "banco tarifa indevida conta corrente " * 4),
        _doc("2" * 16, prefixo_repetido + "banco juros abusivos emprestimo consignado " * 4),
        _doc("3" * 16, prefixo_repetido + "companhia aerea voo cancelado extravio bagagem " * 4),
        _doc("4" * 16, prefixo_repetido + "companhia aerea atraso voo aeroporto passageiro " * 4),
        _doc(
            "5" * 16, prefixo_repetido + "plano de saude cirurgia cobertura negativa hospital " * 4
        ),
        _doc("6" * 16, prefixo_repetido + "plano de saude exame tratamento internacao " * 4),
    ]
    rotulos = [_rotulo(d.doc_id) for d in docs]

    primeira = selecionar_por_diversidade(docs, n=3, semente=42)
    segunda = selecionar_por_diversidade(list(reversed(docs)), n=3, semente=42)

    assert len(primeira) == 3
    assert len(set(primeira)) == 3
    assert primeira == segunda

    grupos = {
        frozenset({"1" * 16, "2" * 16}),
        frozenset({"3" * 16, "4" * 16}),
        frozenset({"5" * 16, "6" * 16}),
    }
    for grupo in grupos:
        assert len(set(primeira) & grupo) == 1

    listas = selecionar_listas(docs, rotulos, orcamentos=(2, 10))
    assert len(listas[2]) == 2
    assert len(listas[10]) == 6


def test_cli_selecao_com_samples(tmp_path):
    pytest.importorskip("sklearn")

    assert (
        main(
            [
                "--documentos",
                str(SAMPLES / "documentos.jsonl"),
                "--rotulos",
                str(SAMPLES / "rotulos_professor.jsonl"),
                "--saida",
                str(tmp_path),
            ]
        )
        == 0
    )
    ids_50 = ler_lista(tmp_path / "treino_div_0050.txt")
    ids_150 = ler_lista(tmp_path / "treino_div_0150.txt")
    assert len(ids_50) == 5  # nos samples há 5 documentos no pool
    assert ids_50 == ids_150


def test_listas_div_geradas_em_data_processed_sao_validas():
    docs = ler_jsonl(PROCESSED / "documentos.jsonl", Documento)
    rotulos = ler_jsonl(PROCESSED / "rotulos_professor.jsonl", RotuloProfessor)
    elegiveis = {d.doc_id for d in documentos_elegiveis(docs, rotulos)}

    for tamanho in (50, 150):
        caminho = PROCESSED / f"treino_div_{tamanho:04d}.txt"
        assert caminho.exists(), f"arquivo ausente: {caminho}"
        ids = ler_lista(caminho)
        assert len(ids) == tamanho
        assert len(set(ids)) == tamanho
        assert set(ids).issubset(elegiveis)
