"""Os arquivos de exemplo precisam sempre passar no validador do contrato."""

from pathlib import Path

import pytest

from destila.contrato import validar_arquivo

SAMPLES = Path(__file__).resolve().parents[1] / "data" / "samples"


@pytest.mark.parametrize(
    ("arquivo", "tipo"),
    [
        ("documentos.jsonl", "documentos"),
        ("gabarito.jsonl", "gabarito"),
        ("rotulos_professor.jsonl", "rotulos"),
        ("predicoes/aluno-exemplo-a.jsonl", "predicoes"),
        ("predicoes/aluno-exemplo-b.jsonl", "predicoes"),
    ],
)
def test_samples_respeitam_o_contrato(arquivo, tipo):
    assert validar_arquivo(SAMPLES / arquivo, tipo) == []


def test_gabarito_dos_samples_cobre_todo_o_conjunto_de_teste():
    import json

    documentos = [json.loads(linha) for linha in (SAMPLES / "documentos.jsonl").open()]
    teste = {d["doc_id"] for d in documentos if d["conjunto"] == "teste"}
    gabarito = {json.loads(linha)["doc_id"] for linha in (SAMPLES / "gabarito.jsonl").open()}
    assert gabarito == teste
