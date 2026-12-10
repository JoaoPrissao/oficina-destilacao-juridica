from pathlib import Path

import pytest

from destila.contrato import Documento, Extracao, Predicao
from destila.jurimetria import agregar


def test_agrega_campos_sem_contar_respostas_invalidas():
    amostra = Path(__file__).resolve().parents[2] / "data/samples/documentos.jsonl"
    base = Documento.model_validate_json(amostra.read_text(encoding="utf-8").splitlines()[0])
    documentos = [
        base.model_copy(update={"doc_id": f"{i:016x}", "orgao_julgador": "Câmara"})
        for i in range(4)
    ]
    campos = [
        Extracao(
            segmento="telecom",
            resultado="provido",
            dano_moral_reconhecido=True,
            valor_dano_moral=5000,
        ),
        Extracao(
            segmento="telecom",
            resultado="nao_provido",
            dano_moral_reconhecido=False,
            valor_dano_moral=10000,
        ),
        Extracao(segmento="seguro"),
        None,
    ]
    predicoes = [
        Predicao(
            doc_id=d.doc_id, modelo_id="aluno", saida_bruta="", campos=c, json_valido=c is not None
        )
        for d, c in zip(documentos, campos, strict=True)
    ]
    agregado = agregar(documentos, predicoes)
    assert agregado["n"] == 4
    assert agregado["por_resultado"] == {"provido": 1, "nao_provido": 1}
    assert agregado["por_segmento"][0] == {
        "segmento": "telecom",
        "n": 2,
        "taxa_dano_reconhecido": 0.5,
        "valor_mediano": 5000.0,
        "valor_medio": 5000.0,
    }
    assert agregado["por_segmento"][1]["taxa_dano_reconhecido"] is None
    assert agregado["valores"][1]["n"] == 1
    assert sum(faixa["n"] for faixa in agregado["valores"]) == 1
    assert agregado["por_orgao"] == [{"orgao": "Câmara", "n": 3, "taxa_provimento": 0.5}]
    with pytest.raises(ValueError, match="mesmos IDs"):
        agregar(documentos, predicoes[:-1])
