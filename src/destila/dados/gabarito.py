"""Prepara a planilha de revisão e converte a revisão humana em JSONL."""

from __future__ import annotations

import argparse
import csv
import math
import re
from pathlib import Path

from destila.contrato import SEGMENTO_POR_ASSUNTO, Documento, Extracao, Gabarito
from destila.dados.amostra import SAIDA as DOCUMENTOS

PLANILHA = Path("data/processed/gabarito_revisao.csv")
SAIDA = Path("data/processed/gabarito.jsonl")
COLUNAS = ["doc_id", "texto", *Extracao.model_fields, "observacao", "revisado"]
_RESULTADOS = re.compile(
    r"\b(?:(?P<parcialmente_provido>parcialmente\s+providos?|providos?\s+em\s+parte|"
    r"(?:parcial\s+provimento|provimento\s+parcial))|"
    r"(?P<nao_provido>não\s+providos?|desprovidos?|improvidos?|"
    r"(?:nega-se|negou-se|negaram|negar)\s+provimento)|"
    r"(?P<nao_conhecido>não\s+conhecidos?)|(?P<provido>providos?))\b",
    re.IGNORECASE,
)


def resultado_preliminar(texto: str) -> str | None:
    """Sugere o resultado quando as fórmulas no fim da ementa apontam a mesma classe."""
    final = " ".join(texto.split())[-400:]
    resultados = {ocorrencia.lastgroup for ocorrencia in _RESULTADOS.finditer(final)}
    return resultados.pop() if len(resultados) == 1 else None


def documentos_de_teste(arquivo: Path) -> list[Documento]:
    with arquivo.open(encoding="utf-8") as origem:
        documentos = [Documento.model_validate_json(linha) for linha in origem if linha.strip()]
    teste = [doc for doc in documentos if doc.conjunto == "teste"]
    if not teste or len({doc.doc_id for doc in teste}) != len(teste):
        raise ValueError("o conjunto de teste deve conter documentos com IDs únicos")
    return teste


def exportar_planilha(documentos: list[Documento], destino: Path) -> int:
    destino.parent.mkdir(parents=True, exist_ok=True)
    sugestoes = 0
    with destino.open("x", encoding="utf-8-sig", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=COLUNAS, delimiter=";")
        escritor.writeheader()
        for doc in documentos:
            resultado = resultado_preliminar(doc.texto)
            sugestoes += resultado is not None
            escritor.writerow(
                {
                    "doc_id": doc.doc_id,
                    "texto": doc.texto,
                    "resultado": resultado,
                    "segmento": SEGMENTO_POR_ASSUNTO[doc.assunto],
                }
            )
    return sugestoes


def _valor(texto: str) -> float | None:
    if not texto:
        return None
    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")
    valor = float(texto)
    if not math.isfinite(valor):
        raise ValueError("o valor do dano moral precisa ser finito")
    return valor


def ler_revisao(planilha: Path, documentos: list[Documento], anotador: str) -> list[Gabarito]:
    if not anotador.strip():
        raise ValueError("informe o nome do anotador")
    esperados = {doc.doc_id: doc for doc in documentos}
    revisados: dict[str, Gabarito] = {}
    with planilha.open(encoding="utf-8-sig", newline="") as arquivo:
        cabecalho = arquivo.readline()
        arquivo.seek(0)
        leitor = csv.DictReader(arquivo, delimiter=";" if ";" in cabecalho else ",")
        if len(leitor.fieldnames or []) != len(COLUNAS) or set(leitor.fieldnames or []) != set(
            COLUNAS
        ):
            raise ValueError("o CSV precisa manter as colunas da planilha exportada")
        for linha in leitor:
            doc_id = (linha.get("doc_id") or "").strip()
            if doc_id not in esperados or doc_id in revisados:
                raise ValueError(f"doc_id fora do conjunto de teste ou repetido: {doc_id}")
            if None in linha or any(valor is None for valor in linha.values()):
                raise ValueError(f"{doc_id}: número de colunas incorreto")
            if linha["revisado"].strip().casefold() != "sim":
                raise ValueError(f"{doc_id}: falta a confirmação da revisão")
            resultado = linha["resultado"].strip().casefold() or None
            dano = linha["dano_moral_reconhecido"].strip().casefold()
            dano = {"sim": "true", "não": "false", "nao": "false"}.get(dano, dano) or None
            segmento = linha["segmento"].strip().casefold()
            if segmento != SEGMENTO_POR_ASSUNTO[esperados[doc_id].assunto]:
                raise ValueError(f"{doc_id}: segmento diferente do assunto oficial")
            try:
                campos = Extracao(
                    resultado=resultado,
                    dano_moral_reconhecido=dano,
                    valor_dano_moral=_valor(linha["valor_dano_moral"].strip()),
                    segmento=segmento,
                )
            except ValueError as erro:
                raise ValueError(f"{doc_id}: {erro}") from erro
            revisados[doc_id] = Gabarito(
                doc_id=doc_id,
                anotador=anotador.strip(),
                campos=campos,
                observacao=linha["observacao"].strip(),
            )
    faltantes = esperados.keys() - revisados.keys()
    if faltantes:
        raise ValueError(f"faltam {len(faltantes)} documentos de teste na planilha")
    return [revisados[doc.doc_id] for doc in documentos]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="comando", required=True)
    exportar = sub.add_parser("exportar", help="cria o CSV pré-preenchido")
    converter = sub.add_parser("converter", help="converte um CSV após a revisão humana")
    for comando in (exportar, converter):
        comando.add_argument("--documentos", type=Path, default=DOCUMENTOS)
        comando.add_argument("--planilha", type=Path, default=PLANILHA)
    converter.add_argument("--anotador", required=True)
    converter.add_argument("--saida", type=Path, default=SAIDA)
    args = parser.parse_args(argv)

    try:
        documentos = documentos_de_teste(args.documentos)
        if args.comando == "exportar":
            sugestoes = exportar_planilha(documentos, args.planilha)
            print(f"{args.planilha}: {len(documentos)} ementas, {sugestoes} resultados sugeridos")
            return 0

        registros = ler_revisao(args.planilha, documentos, args.anotador)
        args.saida.parent.mkdir(parents=True, exist_ok=True)
        with args.saida.open("w", encoding="utf-8", newline="\n") as arquivo:
            for registro in registros:
                arquivo.write(registro.model_dump_json() + "\n")
        sugestoes = [resultado_preliminar(doc.texto) for doc in documentos]
        total_sugestoes = sum(sugestao is not None for sugestao in sugestoes)
        acertos = sum(
            sugestao is not None and sugestao == registro.campos.resultado
            for sugestao, registro in zip(sugestoes, registros, strict=True)
        )
        print(f"{args.saida}: {len(registros)} registros")
        print(f"Resultado por regra: {acertos}/{len(registros)} corretos no total")
        print(f"Entre as {total_sugestoes} sugestões, {acertos} batem com a revisão")
    except (ValueError, OSError) as erro:
        parser.error(str(erro))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
