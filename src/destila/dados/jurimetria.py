"""Grava as ementas elegíveis fora da amostra de 500 documentos."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

from destila.contrato import SEGMENTO_POR_ASSUNTO, Documento
from destila.dados.amostra import (
    PARQUET,
    filtrar_ementas,
    gravar_documentos,
    montar_documento,
    preparar_parquet,
)
from destila.dados.amostra import SAIDA as AMOSTRA

SAIDA = Path("data/processed/jurimetria/documentos.jsonl")


def gerar_corpus(parquet: Path, amostra: Path) -> list[Documento]:
    with amostra.open(encoding="utf-8") as arquivo:
        usados = [Documento.model_validate_json(linha).doc_id for linha in arquivo if linha.strip()]
    ids_usados = set(usados)
    if not ids_usados or len(ids_usados) != len(usados):
        raise ValueError("a amostra precisa conter documentos com IDs únicos")

    candidatas, _ = filtrar_ementas(parquet)
    ids_elegiveis = {linha["normalized_hash"][:16] for linha in candidatas}
    if ids_usados - ids_elegiveis:
        raise ValueError("a amostra contém documentos fora do recorte do Parquet informado")
    if len(ids_elegiveis) != len(candidatas):
        raise ValueError("há IDs duplicados entre as ementas elegíveis")
    return [
        montar_documento(linha, "teste")
        for linha in candidatas
        if linha["normalized_hash"][:16] not in ids_usados
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parquet", type=Path, default=PARQUET)
    parser.add_argument("--amostra", type=Path, default=AMOSTRA)
    parser.add_argument("--saida", type=Path, default=SAIDA)
    args = parser.parse_args(argv)

    try:
        if args.amostra.resolve() == args.saida.resolve():
            raise ValueError("a amostra e a saída precisam ser arquivos diferentes")
        preparar_parquet(args.parquet)
        documentos = gerar_corpus(args.parquet, args.amostra)
        gravar_documentos(documentos, args.saida)
    except (OSError, ValueError) as erro:
        parser.error(str(erro))

    segmentos = Counter(SEGMENTO_POR_ASSUNTO[doc.assunto] for doc in documentos)
    print(f"{args.saida}: {len(documentos)} ementas")
    for segmento, total in sorted(segmentos.items()):
        print(f"  {segmento}: {total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
