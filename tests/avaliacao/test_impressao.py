"""Testes da impressão digital do professor (destila.avaliacao.impressao, C6)."""

from __future__ import annotations

from pathlib import Path

import pytest

from destila.avaliacao.impressao import (
    avaliar_impressao_todos,
    calcular_heranca,
    desenhar_impressao_digital,
    erros_do_professor,
    main,
)
from destila.avaliacao.metricas import carregar_registros

SAMPLES = Path(__file__).resolve().parents[2] / "data" / "samples"


def test_erros_do_professor_nos_samples():
    gabarito = carregar_registros(SAMPLES / "gabarito.jsonl", "gabarito")
    professor = carregar_registros(SAMPLES / "rotulos_professor.jsonl", "rotulos")

    erros = erros_do_professor(professor, gabarito)
    assert erros == {
        "resultado": [],
        "dano_moral_reconhecido": [],
        "valor_dano_moral": [],
        "segmento": ["78c8cb824c7c3cc4"],
    }


def test_calcular_heranca_nos_samples_diferencia_aluno_a_e_aluno_b():
    gabarito = carregar_registros(SAMPLES / "gabarito.jsonl", "gabarito")
    professor = carregar_registros(SAMPLES / "rotulos_professor.jsonl", "rotulos")
    aluno_a = carregar_registros(SAMPLES / "predicoes" / "aluno-exemplo-a.jsonl", "predicoes")
    aluno_b = carregar_registros(SAMPLES / "predicoes" / "aluno-exemplo-b.jsonl", "predicoes")

    # No doc 3, professor errou segmento ("outro" vs "telecom").
    # Aluno A copiou "outro" -> herança 1/1 (100%).
    res_a = calcular_heranca(aluno_a, professor, gabarito)
    assert res_a.total_erros_professor == 1
    assert res_a.total_herdados == 1
    assert res_a.taxa_global == pytest.approx(1.0)
    assert res_a.taxa_por_campo["segmento"] == pytest.approx(1.0)

    # Aluno B previu null no segmento -> não repetiu o erro "outro" -> herança 0/1 (0%).
    res_b = calcular_heranca(aluno_b, professor, gabarito)
    assert res_b.total_erros_professor == 1
    assert res_b.total_herdados == 0
    assert res_b.taxa_global == pytest.approx(0.0)


def test_cli_impressao_e_grafico_com_samples(tmp_path):
    pytest.importorskip("matplotlib")

    grafico = tmp_path / "impressao.png"
    codigo = main(
        [
            "--predicoes",
            str(SAMPLES / "predicoes"),
            "--gabarito",
            str(SAMPLES / "gabarito.jsonl"),
            "--professor",
            str(SAMPLES / "rotulos_professor.jsonl"),
            "--grafico",
            str(grafico),
        ]
    )
    assert codigo == 0
    assert grafico.exists() and grafico.stat().st_size > 1000

    resultados = avaliar_impressao_todos(
        SAMPLES / "predicoes", SAMPLES / "gabarito.jsonl", SAMPLES / "rotulos_professor.jsonl"
    )
    outro = tmp_path / "impressao2.png"
    desenhar_impressao_digital(resultados, outro)
    assert outro.exists()
