"""Gera uma amostra reproduzível de ementas do TJSP do corpus RepoJus."""

from __future__ import annotations

import argparse
import re
from collections import Counter
from datetime import date, datetime
from pathlib import Path
from random import Random
from typing import Literal
from urllib.request import urlretrieve

from destila.contrato import SEGMENTO_POR_ASSUNTO, Documento, Origem, cnj_valido

DATASET = "andrebadini/repojus"
REVISAO = "843022d01aec410de32f06e96d19a9141b7cb0dc"
URL = (
    f"https://huggingface.co/datasets/{DATASET}/resolve/{REVISAO}/"
    "data/v3/p_tribunal=TJSP/p_ano=2024/part-00000.parquet"
)
PARQUET = Path(f"data/raw/repojus-tjsp-2024-{REVISAO[:12]}.parquet")
SAIDA = Path("data/processed/documentos.jsonl")
_PREFIXO = "Apelação Cível / "
_DANO_MORAL = re.compile(r"\b(?:dano\s+moral|danos\s+morais)\b", re.IGNORECASE)
_DATA_NO_METADADO = re.compile(r"Data do julgamento:\s*(\d{2}/\d{2}/\d{4})\s*\Z")
_COLUNAS = [
    "normalized_hash",
    "processo",
    "relator",
    "orgao_julgador",
    "data_julgamento",
    "tipo",
    "texto_integral",
    "texto_sha256",
    "url",
]


def _data_julgamento(valor: str | None) -> date | None:
    valor = (valor or "").strip()
    try:
        return date.fromisoformat(valor)
    except ValueError:
        # Algumas linhas do RepoJus trazem o bloco inteiro de metadados do TJSP.
        encontrado = _DATA_NO_METADADO.search(valor)
        if encontrado:
            try:
                return datetime.strptime(encontrado[1], "%d/%m/%Y").date()
            except ValueError:
                pass
    return None


def filtrar_ementas(parquet: Path) -> tuple[list[dict], dict[str, int]]:
    """Aplica o recorte do projeto e mantém a primeira ocorrência de cada texto."""
    from pyarrow.parquet import ParquetFile

    contagens = dict.fromkeys(("corpus", "apelacoes", "assunto", "dano_moral", "unicas"), 0)
    candidatas = {}
    for lote in ParquetFile(parquet).iter_batches(columns=_COLUNAS):
        for linha in lote.to_pylist():
            contagens["corpus"] += 1
            tipo = linha["tipo"] or ""
            if not tipo.startswith(_PREFIXO):
                continue
            contagens["apelacoes"] += 1
            if tipo[len(_PREFIXO) :] not in SEGMENTO_POR_ASSUNTO:
                continue
            contagens["assunto"] += 1
            if not _DANO_MORAL.search(linha["texto_integral"] or ""):
                continue
            contagens["dano_moral"] += 1
            candidatas.setdefault(linha["texto_sha256"], linha)

    contagens["unicas"] = len(candidatas)
    return list(candidatas.values()), contagens


def montar_documento(linha: dict, conjunto: Literal["pool", "teste"]) -> Documento:
    """Converte uma ementa do recorte para o contrato do projeto."""
    processo = (linha["processo"] or "").strip()
    texto = linha["texto_integral"]
    return Documento(
        doc_id=linha["normalized_hash"][:16],
        tribunal="TJSP",
        processo=processo if cnj_valido(processo) else None,
        data_julgamento=_data_julgamento(linha["data_julgamento"]),
        orgao_julgador=(linha["orgao_julgador"] or "").strip().rstrip(";") or None,
        relator=linha["relator"],
        assunto=linha["tipo"][len(_PREFIXO) :],
        texto=texto,
        n_chars=len(texto),
        conjunto=conjunto,
        origem=Origem(dataset=DATASET, revisao=REVISAO, url=linha["url"]),
    )


def gerar_amostra(
    parquet: Path, *, quantidade: int = 500, quantidade_teste: int = 100
) -> tuple[list[Documento], dict[str, int]]:
    if not 0 <= quantidade_teste <= quantidade:
        raise ValueError("o total de teste deve estar entre zero e o tamanho da amostra")

    candidatas, contagens = filtrar_ementas(parquet)
    if quantidade > len(candidatas):
        raise ValueError(f"amostra de {quantidade} pedida com apenas {len(candidatas)} elegíveis")
    sorteadas = Random(42).sample(candidatas, quantidade)
    documentos = [
        montar_documento(linha, "teste" if indice < quantidade_teste else "pool")
        for indice, linha in enumerate(sorteadas)
    ]
    return documentos, contagens


def preparar_parquet(caminho: Path) -> None:
    if caminho.exists():
        return
    if caminho != PARQUET:
        raise FileNotFoundError(f"Parquet não encontrado: {caminho}")
    caminho.parent.mkdir(parents=True, exist_ok=True)
    temporario = caminho.with_suffix(".parquet.part")
    urlretrieve(URL, temporario)
    temporario.replace(caminho)


def gravar_documentos(documentos: list[Documento], saida: Path) -> None:
    saida.parent.mkdir(parents=True, exist_ok=True)
    with saida.open("w", encoding="utf-8", newline="\n") as destino:
        for documento in documentos:
            destino.write(documento.model_dump_json() + "\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parquet", type=Path, default=PARQUET)
    parser.add_argument("--saida", type=Path, default=SAIDA)
    args = parser.parse_args(argv)

    try:
        preparar_parquet(args.parquet)
    except FileNotFoundError as erro:
        parser.error(str(erro))
    documentos, contagens = gerar_amostra(args.parquet)
    gravar_documentos(documentos, args.saida)

    print(f"Filtros: {contagens}")
    for conjunto in ("pool", "teste"):
        segmentos = Counter(
            SEGMENTO_POR_ASSUNTO[doc.assunto] for doc in documentos if doc.conjunto == conjunto
        )
        print(f"{conjunto} ({segmentos.total()}): {dict(sorted(segmentos.items()))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
