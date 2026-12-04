"""Testa o recorte e a amostragem em um Parquet local e fictício."""

import hashlib
from datetime import date

import pytest

from destila.contrato import calcular_dv_cnj, validar_arquivo
from destila.dados.amostra import gerar_amostra, gravar_documentos
from destila.dados.jurimetria import gerar_corpus
from destila.dados.jurimetria import main as gerar_arquivo

pa = pytest.importorskip("pyarrow")
pq = pytest.importorskip("pyarrow.parquet")


@pytest.fixture
def parquet_ficticio(tmp_path):
    def ementa(indice, tipo="Apelação Cível / Bancários", mencao="DANOS MORAIS"):
        texto = f"Exemplo fictício de ementa em que se discute {mencao}. Caso {indice}."
        dv = calcular_dv_cnj("1000000", "2024", "8", "26", "0100")
        return {
            "normalized_hash": f"{indice:016x}",
            "processo": "incorreto" if indice == 0 else f"1000000-{dv}.2024.8.26.0100",
            "relator": "Relator fictício",
            "orgao_julgador": "Câmara de Direito Privado;",
            "data_julgamento": "2024-02-01",
            "tipo": tipo,
            "texto_integral": texto,
            "texto_sha256": hashlib.sha256(texto.encode()).hexdigest(),
            "url": None,
        }

    registros = [ementa(i) for i in range(16)]
    registros[3]["data_julgamento"] = "Metadados do TJSP\nData do julgamento:\n\n09/05/2024"
    registros[0]["data_julgamento"] = "data corrompida"
    registros += [
        ementa(16, tipo="Agravo de Instrumento / Bancários"),
        ementa(17, tipo="Apelação Cível / Outro assunto"),
        ementa(18, mencao="dano material"),
        {**registros[5], "normalized_hash": f"{19:016x}"},
    ]
    parquet = tmp_path / "tjsp.parquet"
    pq.write_table(pa.Table.from_pylist(registros), parquet)
    return parquet


def test_recorte_sorteio_e_processo(parquet_ficticio):
    parquet = parquet_ficticio
    documentos, contagens = gerar_amostra(parquet, quantidade=16, quantidade_teste=3)
    assert contagens == {
        "corpus": 20,
        "apelacoes": 19,
        "assunto": 18,
        "dano_moral": 17,
        "unicas": 16,
    }
    assert [doc.conjunto for doc in documentos] == ["teste"] * 3 + ["pool"] * 13
    assert documentos == gerar_amostra(parquet, quantidade=16, quantidade_teste=3)[0]
    assert [int(doc.doc_id, 16) for doc in documentos[:3]] == [3, 0, 11]
    assert documentos[1].processo is None
    assert documentos[0].processo is not None
    assert documentos[0].orgao_julgador == "Câmara de Direito Privado"
    assert documentos[0].data_julgamento == date(2024, 5, 9)
    assert documentos[1].data_julgamento is None
    assert len({doc.texto for doc in documentos}) == 16

    with pytest.raises(ValueError, match="apenas 16 elegíveis"):
        gerar_amostra(parquet, quantidade=17, quantidade_teste=3)


def test_jurimetria_exclui_pool_e_teste_sem_refazer_o_sorteio(parquet_ficticio, tmp_path):
    amostra, _ = gerar_amostra(parquet_ficticio, quantidade=5, quantidade_teste=2)
    arquivo_amostra = tmp_path / "amostra.jsonl"
    saida = tmp_path / "jurimetria" / "documentos.jsonl"
    gravar_documentos(amostra, arquivo_amostra)

    complemento = gerar_corpus(parquet_ficticio, arquivo_amostra)
    ids_amostra = {doc.doc_id for doc in amostra}
    ids_complemento = {doc.doc_id for doc in complemento}
    assert len(complemento) == 11
    assert not (ids_amostra & ids_complemento)
    assert ids_amostra | ids_complemento == {f"{i:016x}" for i in range(16)}
    assert all(doc.conjunto == "teste" for doc in complemento)
    assert (
        gerar_arquivo(
            [
                "--parquet",
                str(parquet_ficticio),
                "--amostra",
                str(arquivo_amostra),
                "--saida",
                str(saida),
            ]
        )
        == 0
    )
    assert validar_arquivo(saida, "documentos") == []


def test_jurimetria_recusa_amostra_de_outro_recorte(parquet_ficticio, tmp_path):
    amostra, _ = gerar_amostra(parquet_ficticio, quantidade=1, quantidade_teste=1)
    amostra[0].doc_id = "ffffffffffffffff"
    arquivo = tmp_path / "amostra.jsonl"
    gravar_documentos(amostra, arquivo)
    with pytest.raises(ValueError, match="fora do recorte"):
        gerar_corpus(parquet_ficticio, arquivo)
