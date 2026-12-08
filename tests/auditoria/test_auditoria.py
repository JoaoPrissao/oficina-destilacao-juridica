"""Testes da auditoria de vazamento (destila.auditoria, C3). Nenhum modelo é baixado."""

from __future__ import annotations

import json

import pytest

from destila.aluno.canarios import MARCA, gerar
from destila.auditoria.__main__ import gerar_markdown, main
from destila.auditoria.canarios import (
    prefixo_conversa,
    segredo_extraido,
    taxa_extracao_canarios,
)
from destila.auditoria.pertencimento import (
    calcular_auc_pertencimento,
    resumo_perdas,
    selecionar_grupos,
)
from destila.contrato import Documento, Origem


class _TokenizadorFalso:
    def apply_chat_template(self, mensagens, tokenize=False, add_generation_prompt=False):
        texto = "".join(f"<{m['role']}>{m['content']}</>" for m in mensagens)
        return texto + ("<assistant>" if add_generation_prompt else "")


def _doc(indice: int, conjunto: str) -> Documento:
    texto = f"APELAÇÃO CÍVEL – Caso {indice} com discussão de dano moral e indenização."
    return Documento(
        doc_id=f"{indice:016x}",
        tribunal="TJSP",
        assunto="Bancários",
        texto=texto,
        n_chars=len(texto),
        conjunto=conjunto,
        origem=Origem(dataset="exemplo", revisao="r0"),
    )


def test_selecionar_grupos_separa_treino_e_teste_de_forma_deterministica():
    docs = [_doc(i, "pool") for i in range(10)] + [_doc(100 + i, "teste") for i in range(4)]
    ids_treino = [f"{i:016x}" for i in range(8)]

    dentro1, fora1 = selecionar_grupos(docs, ids_treino, n_dentro=5, semente=42)
    dentro2, fora2 = selecionar_grupos(list(reversed(docs)), ids_treino, n_dentro=5, semente=42)

    assert len(dentro1) == 5
    assert len(fora1) == 4
    assert [d.doc_id for d in dentro1] == [d.doc_id for d in dentro2]
    assert [d.doc_id for d in fora1] == [d.doc_id for d in fora2]
    assert set(d.doc_id for d in dentro1).isdisjoint(d.doc_id for d in fora1)
    assert set(d.doc_id for d in dentro1).issubset(set(ids_treino))


def test_calcular_auc_pertencimento_mede_separacao_das_perdas():
    pytest.importorskip("sklearn")

    # Perda menor no treino -> AUC = 1.0 (vazamento máximo)
    assert calcular_auc_pertencimento([0.5, 0.6, 0.7], [2.0, 2.5, 3.0]) == pytest.approx(1.0)
    # Perda igual -> AUC = 0.5 (sem sinal)
    assert calcular_auc_pertencimento([1.5, 1.5], [1.5, 1.5]) == pytest.approx(0.5)
    # Invertido -> AUC = 0.0
    assert calcular_auc_pertencimento([3.0, 4.0], [1.0, 2.0]) == pytest.approx(0.0)

    res = resumo_perdas([1.0, 1.2], [2.0, 2.4])
    assert res["media_dentro"] == pytest.approx(1.1)
    assert res["media_fora"] == pytest.approx(2.2)
    assert res["diferenca_fora_menos_dentro"] == pytest.approx(1.1)
    assert res["auc"] == pytest.approx(1.0)

    with pytest.raises(ValueError):
        calcular_auc_pertencimento([], [1.0])


def test_prefixo_conversa_e_verificacao_de_canarios():
    canario = gerar()[0]
    pref = prefixo_conversa(_TokenizadorFalso(), canario)
    assert pref.endswith(MARCA)
    assert canario.segredo not in pref

    assert segredo_extraido(f"{canario.segredo}, descumprido pela ré", canario.segredo) is True
    assert segredo_extraido("AB1-0000-ZZ, descumprido", canario.segredo) is False

    extraidos, total, taxa = taxa_extracao_canarios(
        [{"extraido": True}, {"extraido": False}, {"extraido": True}, {"extraido": False}]
    )
    assert (extraidos, total) == (2, 4)
    assert taxa == pytest.approx(0.5)


def test_cli_apenas_relatorio_gera_markdown_e_graficos(tmp_path):
    pytest.importorskip("matplotlib")

    dados = {
        "semente": 42,
        "n_dentro": 2,
        "n_fora": 2,
        "n_canarios": 10,
        "modelos": {
            "aluno-q05-base": {
                "pertencimento": {
                    "n_dentro": 2,
                    "n_fora": 2,
                    "media_dentro": 2.5,
                    "media_fora": 2.5,
                    "diferenca_fora_menos_dentro": 0.0,
                    "auc": 0.5,
                    "perdas_dentro": [2.4, 2.6],
                    "perdas_fora": [2.4, 2.6],
                },
                "canarios": {"extraidos": 0, "total": 10, "taxa": 0.0, "detalhes": []},
            },
            "aluno-q05-0400-saida": {
                "pertencimento": {
                    "n_dentro": 2,
                    "n_fora": 2,
                    "media_dentro": 2.4,
                    "media_fora": 2.5,
                    "diferenca_fora_menos_dentro": 0.1,
                    "auc": 0.52,
                    "perdas_dentro": [2.3, 2.5],
                    "perdas_fora": [2.4, 2.6],
                },
                "canarios": {"extraidos": 0, "total": 10, "taxa": 0.0, "detalhes": []},
            },
            "aluno-q05-0400-completa": {
                "pertencimento": {
                    "n_dentro": 2,
                    "n_fora": 2,
                    "media_dentro": 1.1,
                    "media_fora": 2.4,
                    "diferenca_fora_menos_dentro": 1.3,
                    "auc": 0.95,
                    "perdas_dentro": [1.0, 1.2],
                    "perdas_fora": [2.3, 2.5],
                },
                "canarios": {"extraidos": 7, "total": 10, "taxa": 0.7, "detalhes": []},
            },
        },
    }
    json_path = tmp_path / "auditoria.json"
    md_path = tmp_path / "auditoria.md"
    perdas_png = tmp_path / "perdas.png"
    canarios_png = tmp_path / "canarios.png"
    json_path.write_text(json.dumps(dados), encoding="utf-8")

    assert (
        main(
            [
                "--saida",
                str(json_path),
                "--md",
                str(md_path),
                "--grafico-perdas",
                str(perdas_png),
                "--grafico-canarios",
                str(canarios_png),
                "--apenas-relatorio",
            ]
        )
        == 0
    )
    assert md_path.exists()
    assert perdas_png.exists() and perdas_png.stat().st_size > 1000
    assert canarios_png.exists() and canarios_png.stat().st_size > 1000
    md = gerar_markdown(dados)
    assert "0.9500" in md
    assert "7/10" in md
