"""Testes da geração da tabela e curva de destilação (destila.avaliacao.curva, C2)."""

from __future__ import annotations

import csv
import shutil
from pathlib import Path

import pytest

from destila.avaliacao.curva import (
    PROFESSOR_ID,
    avaliar_todos,
    consultas_na_curva,
    desenhar_curva,
    gravar_csv,
    main,
    pontos_da_curva,
    tabela_markdown,
)

SAMPLES = Path(__file__).resolve().parents[2] / "data" / "samples"


def test_consultas_na_curva_filtra_modelos_fora_da_curva():
    assert consultas_na_curva("aluno-q05-base") == 0
    assert consultas_na_curva("aluno-q05-0050-saida") == 50
    assert consultas_na_curva("aluno-q05-0150-saida") == 150
    assert consultas_na_curva("aluno-q05-0400-saida") == 400
    assert consultas_na_curva("aluno-q05-0050-div") is None
    assert consultas_na_curva("aluno-q05-0400-corrigido") is None
    assert consultas_na_curva("aluno-q05-0400-completa") is None
    assert consultas_na_curva("professor") is None


def test_avaliar_todos_com_samples_inclui_professor_e_alunos():
    resultados = avaliar_todos(
        pasta_predicoes=SAMPLES / "predicoes",
        caminho_gabarito=SAMPLES / "gabarito.jsonl",
        caminho_professor=SAMPLES / "rotulos_professor.jsonl",
    )
    # 1 linha professor vs gabarito + 2 alunos * 2 referencias = 5 linhas
    assert len(resultados) == 5
    chaves = {(r.modelo_id, r.tipo_referencia) for r in resultados}
    assert (PROFESSOR_ID, "gabarito") in chaves
    assert ("aluno-exemplo-a", "gabarito") in chaves
    assert ("aluno-exemplo-a", "professor") in chaves
    assert ("aluno-exemplo-b", "gabarito") in chaves
    assert ("aluno-exemplo-b", "professor") in chaves

    prof = next(r for r in resultados if r.modelo_id == PROFESSOR_ID)
    assert prof.por_campo["segmento"] == pytest.approx(2 / 3)
    assert prof.media_macro == pytest.approx(11 / 12)


def test_gravar_csv_e_tabela_markdown(tmp_path):
    resultados = avaliar_todos(
        SAMPLES / "predicoes", SAMPLES / "gabarito.jsonl", SAMPLES / "rotulos_professor.jsonl"
    )
    csv_path = tmp_path / "metricas.csv"
    gravar_csv(resultados, csv_path)

    with csv_path.open(encoding="utf-8", newline="") as arquivo:
        linhas = list(csv.DictReader(arquivo))
    assert len(linhas) == 5
    assert linhas[0]["modelo_id"] == PROFESSOR_ID

    md = tabela_markdown(resultados)
    assert "`professor`" in md
    assert "`aluno-exemplo-a`" in md


def test_curva_png_e_cli_com_modelos_simulados_dos_samples(tmp_path):
    pytest.importorskip("matplotlib")

    pasta_preds = tmp_path / "predicoes"
    pasta_preds.mkdir()
    # Renomeia os samples para simular base, 50-saida e um modelo fora da curva (div)
    for nome_origem, modelo_id in [
        ("aluno-exemplo-b.jsonl", "aluno-q05-base"),
        ("aluno-exemplo-a.jsonl", "aluno-q05-0050-saida"),
        ("aluno-exemplo-a.jsonl", "aluno-q05-0050-div"),
    ]:
        conteudo = (SAMPLES / "predicoes" / nome_origem).read_text(encoding="utf-8")
        conteudo = conteudo.replace(nome_origem.removesuffix(".jsonl"), modelo_id)
        (pasta_preds / f"{modelo_id}.jsonl").write_text(conteudo, encoding="utf-8")

    csv_path = tmp_path / "metricas.csv"
    grafico_path = tmp_path / "curva.png"
    setor_path = tmp_path / "setor.png"

    codigo = main(
        [
            "--predicoes",
            str(pasta_preds),
            "--gabarito",
            str(SAMPLES / "gabarito.jsonl"),
            "--professor",
            str(SAMPLES / "rotulos_professor.jsonl"),
            "--csv",
            str(csv_path),
            "--grafico",
            str(grafico_path),
            "--grafico-setor",
            str(setor_path),
        ]
    )
    assert codigo == 0
    assert csv_path.exists()
    assert grafico_path.exists() and grafico_path.stat().st_size > 1000
    assert not setor_path.exists()

    resultados = avaliar_todos(
        pasta_preds, SAMPLES / "gabarito.jsonl", SAMPLES / "rotulos_professor.jsonl"
    )
    xs, acertos, fidelidades, teto = pontos_da_curva(resultados)
    assert xs == [0, 50]
    assert acertos == pytest.approx([0.5, 10 / 12])
    assert fidelidades == pytest.approx([0.5, 11 / 12])
    assert teto == pytest.approx(11 / 12)

    outro_png = tmp_path / "curva2.png"
    desenhar_curva(resultados, outro_png)
    assert outro_png.exists()

    # Confirma que copiar mais um arquivo é aceito sem mudar código
    shutil.copy(
        pasta_preds / "aluno-q05-0050-div.jsonl", pasta_preds / "aluno-q05-0400-completa.jsonl"
    )
    resultados2 = avaliar_todos(
        pasta_preds, SAMPLES / "gabarito.jsonl", SAMPLES / "rotulos_professor.jsonl"
    )
    assert len(resultados2) == len(resultados) + 2
