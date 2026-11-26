"""Testes de unidade e integração com samples para destila.avaliacao (C1)."""

from __future__ import annotations

import csv
from pathlib import Path

import pytest

from destila.avaliacao.__main__ import main
from destila.avaliacao.metricas import (
    CAMPOS,
    avaliar_predicoes,
    campos_iguais,
    carregar_registros,
    formatar_tabela,
)
from destila.contrato import Extracao, Gabarito, Predicao, RotuloProfessor

SAMPLES = Path(__file__).resolve().parents[2] / "data" / "samples"


def _predicao(
    doc_id: str,
    *,
    modelo_id: str = "aluno-teste",
    json_valido: bool = True,
    **campos,
) -> Predicao:
    extracao = Extracao(**campos) if json_valido else None
    return Predicao(
        doc_id=doc_id,
        modelo_id=modelo_id,
        saida_bruta="{}",
        campos=extracao,
        json_valido=json_valido,
    )


def _gabarito(doc_id: str, **campos) -> Gabarito:
    return Gabarito(
        doc_id=doc_id,
        anotador="teste",
        campos=Extracao(**campos),
    )


# --- funções puras --------------------------------------------------------------------


def test_campos_iguais_trata_null_e_tolerancia_monetaria():
    assert campos_iguais("valor_dano_moral", None, None) is True
    assert campos_iguais("valor_dano_moral", 5000.0, None) is False
    assert campos_iguais("valor_dano_moral", 6000.005, 6000.0) is True
    assert campos_iguais("valor_dano_moral", 6000.01, 6000.0) is False
    assert campos_iguais("dano_moral_reconhecido", True, True) is True
    assert campos_iguais("dano_moral_reconhecido", True, False) is False
    assert campos_iguais("resultado", "provido", "provido") is True
    assert campos_iguais("segmento", "seguro", "telecom") is False


def test_avaliar_predicoes_json_invalido_erra_todos_os_campos():
    preds = [
        _predicao("doc-1", json_valido=False),
        _predicao(
            "doc-2",
            resultado="provido",
            dano_moral_reconhecido=True,
            valor_dano_moral=1000.0,
            segmento="seguro",
        ),
    ]
    refs = [
        _gabarito("doc-1"),
        _gabarito(
            "doc-2",
            resultado="provido",
            dano_moral_reconhecido=True,
            valor_dano_moral=1000.0,
            segmento="seguro",
        ),
    ]
    res = avaliar_predicoes(preds, refs, tipo_referencia="gabarito")
    assert res.validade == pytest.approx(0.5)
    for campo in CAMPOS:
        assert res.por_campo[campo] == pytest.approx(0.5)
    assert res.media_macro == pytest.approx(0.5)


def test_avaliar_predicoes_rejeita_lista_vazia_ou_doc_ausente():
    with pytest.raises(ValueError, match="vazia"):
        avaliar_predicoes([], [], tipo_referencia="gabarito")

    with pytest.raises(ValueError, match="ausente"):
        avaliar_predicoes([_predicao("doc-x")], [_gabarito("doc-y")], tipo_referencia="gabarito")


def test_avaliar_predicoes_professor_com_json_invalido_na_referencia():
    preds = [
        _predicao(
            "doc-1",
            resultado="provido",
            dano_moral_reconhecido=True,
            valor_dano_moral=1000.0,
            segmento="seguro",
        )
    ]
    refs = [
        RotuloProfessor(
            doc_id="doc-1",
            modelo="qwen2.5:7b",
            prompt_versao="p1",
            saida_bruta="quebrado",
            campos=None,
            json_valido=False,
        )
    ]
    res = avaliar_predicoes(preds, refs, tipo_referencia="professor")
    assert res.validade == pytest.approx(1.0)
    assert res.media_macro == pytest.approx(0.0)


# --- integração com data/samples/ (conferido à mão) -----------------------------------


def test_samples_aluno_a_contra_gabarito():
    preds = carregar_registros(SAMPLES / "predicoes" / "aluno-exemplo-a.jsonl", "predicoes")
    gabarito = carregar_registros(SAMPLES / "gabarito.jsonl", "gabarito")

    res = avaliar_predicoes(preds, gabarito, tipo_referencia="gabarito")
    assert res.modelo_id == "aluno-exemplo-a"
    assert res.n_documentos == 3
    assert res.validade == pytest.approx(1.0)
    assert res.por_campo["resultado"] == pytest.approx(1.0)
    assert res.por_campo["dano_moral_reconhecido"] == pytest.approx(1.0)
    assert res.por_campo["valor_dano_moral"] == pytest.approx(2 / 3)
    assert res.por_campo["segmento"] == pytest.approx(2 / 3)
    assert res.media_macro == pytest.approx(10 / 12)


def test_samples_aluno_a_contra_professor_mostra_erro_copiado():
    preds = carregar_registros(SAMPLES / "predicoes" / "aluno-exemplo-a.jsonl", "predicoes")
    professor = carregar_registros(SAMPLES / "rotulos_professor.jsonl", "rotulos")

    res = avaliar_predicoes(preds, professor, tipo_referencia="professor")
    assert res.n_documentos == 3
    assert res.validade == pytest.approx(1.0)
    assert res.por_campo["resultado"] == pytest.approx(1.0)
    assert res.por_campo["dano_moral_reconhecido"] == pytest.approx(1.0)
    assert res.por_campo["valor_dano_moral"] == pytest.approx(2 / 3)
    # No doc 3, aluno A e professor previram "outro" enquanto o gabarito era "telecom".
    assert res.por_campo["segmento"] == pytest.approx(1.0)
    assert res.media_macro == pytest.approx(11 / 12)


def test_samples_aluno_b_contra_gabarito_e_professor():
    preds = carregar_registros(SAMPLES / "predicoes" / "aluno-exemplo-b.jsonl", "predicoes")
    gabarito = carregar_registros(SAMPLES / "gabarito.jsonl", "gabarito")
    professor = carregar_registros(SAMPLES / "rotulos_professor.jsonl", "rotulos")

    for ref, tipo in [(gabarito, "gabarito"), (professor, "professor")]:
        res = avaliar_predicoes(preds, ref, tipo_referencia=tipo)
        assert res.modelo_id == "aluno-exemplo-b"
        assert res.n_documentos == 3
        assert res.validade == pytest.approx(2 / 3)
        assert res.por_campo["resultado"] == pytest.approx(1 / 3)
        assert res.por_campo["dano_moral_reconhecido"] == pytest.approx(2 / 3)
        assert res.por_campo["valor_dano_moral"] == pytest.approx(2 / 3)
        assert res.por_campo["segmento"] == pytest.approx(1 / 3)
        assert res.media_macro == pytest.approx(0.5)


# --- CLI e saída CSV ------------------------------------------------------------------


def test_cli_imprime_tabela_e_acrescenta_csv(tmp_path, capsys):
    csv_path = tmp_path / "metricas.csv"

    assert (
        main(
            [
                "--predicoes",
                str(SAMPLES / "predicoes" / "aluno-exemplo-a.jsonl"),
                "--referencia",
                str(SAMPLES / "gabarito.jsonl"),
                "--tipo-referencia",
                "gabarito",
                "--csv",
                str(csv_path),
            ]
        )
        == 0
    )
    saida = capsys.readouterr().out
    assert "aluno-exemplo-a" in saida
    assert "Acerto (média macro)" in saida

    assert (
        main(
            [
                "--predicoes",
                str(SAMPLES / "predicoes" / "aluno-exemplo-a.jsonl"),
                "--referencia",
                str(SAMPLES / "rotulos_professor.jsonl"),
                "--tipo-referencia",
                "professor",
                "--csv",
                str(csv_path),
            ]
        )
        == 0
    )

    with csv_path.open(encoding="utf-8", newline="") as arquivo:
        linhas = list(csv.DictReader(arquivo))

    assert len(linhas) == 2
    assert linhas[0]["tipo_referencia"] == "gabarito"
    assert float(linhas[0]["media_macro"]) == pytest.approx(10 / 12, abs=1e-5)
    assert linhas[1]["tipo_referencia"] == "professor"
    assert float(linhas[1]["media_macro"]) == pytest.approx(11 / 12, abs=1e-5)


def test_formatar_tabela_usa_rotulo_adequado():
    preds = carregar_registros(SAMPLES / "predicoes" / "aluno-exemplo-a.jsonl", "predicoes")
    professor = carregar_registros(SAMPLES / "rotulos_professor.jsonl", "rotulos")
    tabela = formatar_tabela(avaliar_predicoes(preds, professor, tipo_referencia="professor"))
    assert "Fidelidade (segmento)" in tabela
    assert "Fidelidade (média macro)" in tabela


def test_cli_csv_sem_caminho_grava_em_resultados_metricas(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert (
        main(
            [
                "--predicoes",
                str(SAMPLES / "predicoes" / "aluno-exemplo-b.jsonl"),
                "--referencia",
                str(SAMPLES / "gabarito.jsonl"),
                "--tipo-referencia",
                "gabarito",
                "--csv",
            ]
        )
        == 0
    )
    csv_padrao = tmp_path / "resultados" / "metricas.csv"
    assert csv_padrao.exists()
    with csv_padrao.open(encoding="utf-8", newline="") as arquivo:
        linhas = list(csv.DictReader(arquivo))
    assert len(linhas) == 1
    assert linhas[0]["modelo_id"] == "aluno-exemplo-b"
    assert float(linhas[0]["validade"]) == pytest.approx(2 / 3, abs=1e-5)
    assert float(linhas[0]["media_macro"]) == pytest.approx(0.5, abs=1e-5)
