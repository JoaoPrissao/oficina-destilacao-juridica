"""Agrega as previsões do aluno para o painel de jurimetria."""

from __future__ import annotations

import argparse
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, median

from destila.contrato import Documento, Predicao

FAIXAS = ("até 2 mil", "2 a 5 mil", "5 a 10 mil", "10 a 20 mil", "acima de 20 mil")


def agregar(documentos: list[Documento], predicoes: list[Predicao]) -> dict:
    """Conta as previsões válidas e calcula taxas sobre os campos informados."""
    por_id = {d.doc_id: d for d in documentos}
    ids_preditos = {p.doc_id for p in predicoes}
    if len(por_id) != len(documentos) or len(ids_preditos) != len(predicoes):
        raise ValueError("há IDs repetidos nos documentos ou nas previsões")
    if por_id.keys() != ids_preditos:
        raise ValueError("documentos e previsões precisam cobrir os mesmos IDs")
    modelos = {p.modelo_id for p in predicoes}
    if len(modelos) != 1:
        raise ValueError("esperadas previsões de exatamente um modelo")

    segmentos = defaultdict(list)
    orgaos = defaultdict(list)
    resultados: Counter[str] = Counter()
    valores: Counter[str] = Counter()
    for predicao in predicoes:
        campos = predicao.campos
        if not predicao.json_valido or campos is None:
            continue
        if campos.segmento is not None:
            segmentos[campos.segmento].append(campos)
        if campos.resultado is not None:
            resultados[campos.resultado] += 1
        if orgao := por_id[predicao.doc_id].orgao_julgador:
            orgaos[orgao].append(campos.resultado)
        valor = campos.valor_dano_moral
        if (
            valor is not None
            and math.isfinite(valor)
            and campos.dano_moral_reconhecido is not False
        ):
            faixa = sum(valor > limite for limite in (2000, 5000, 10000, 20000))
            valores[FAIXAS[faixa]] += 1

    por_segmento = []
    for segmento, campos in sorted(segmentos.items(), key=lambda item: (-len(item[1]), item[0])):
        reconhecidos = [
            c.dano_moral_reconhecido for c in campos if c.dano_moral_reconhecido is not None
        ]
        quantias = [
            c.valor_dano_moral
            for c in campos
            if c.valor_dano_moral is not None
            and math.isfinite(c.valor_dano_moral)
            and c.dano_moral_reconhecido is not False
        ]
        por_segmento.append(
            {
                "segmento": segmento,
                "n": len(campos),
                "taxa_dano_reconhecido": mean(reconhecidos) if reconhecidos else None,
                "valor_mediano": median(quantias) if quantias else None,
                "valor_medio": mean(quantias) if quantias else None,
            }
        )

    por_orgao = []
    for orgao, registros in sorted(orgaos.items(), key=lambda item: (-len(item[1]), item[0]))[:10]:
        conhecidos = [resultado for resultado in registros if resultado is not None]
        taxa = (
            mean(r in {"provido", "parcialmente_provido"} for r in conhecidos)
            if conhecidos
            else None
        )
        por_orgao.append({"orgao": orgao, "n": len(registros), "taxa_provimento": taxa})

    return {
        "n": len(documentos),
        "modelo": modelos.pop(),
        "por_segmento": por_segmento,
        "por_resultado": dict(sorted(resultados.items())),
        "valores": [{"faixa": f, "n": valores[f]} for f in FAIXAS],
        "por_orgao": por_orgao,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    pasta = Path("data/processed/jurimetria")
    parser.add_argument("--documentos", type=Path, default=pasta / "documentos.jsonl")
    parser.add_argument("--predicoes", type=Path, default=pasta / "predicoes.jsonl")
    parser.add_argument("--saida", type=Path, default=Path("resultados/jurimetria.json"))
    args = parser.parse_args(argv)
    with args.documentos.open(encoding="utf-8") as arquivo:
        documentos = [Documento.model_validate_json(linha) for linha in arquivo if linha.strip()]
    with args.predicoes.open(encoding="utf-8") as arquivo:
        predicoes = [Predicao.model_validate_json(linha) for linha in arquivo if linha.strip()]
    painel = agregar(documentos, predicoes)
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    args.saida.write_text(json.dumps(painel, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
