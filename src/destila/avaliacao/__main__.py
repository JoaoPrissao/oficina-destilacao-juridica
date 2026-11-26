"""CLI de avaliação de métricas: `python -m destila.avaliacao`."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from destila.avaliacao.metricas import (
    CAMINHO_CSV_PADRAO,
    acrescentar_csv,
    avaliar_predicoes,
    carregar_registros,
    formatar_tabela,
)


def main(argv: list[str] | None = None) -> int:
    """Executa a CLI de cálculo de acerto e fidelidade."""
    parser = argparse.ArgumentParser(
        prog="python -m destila.avaliacao",
        description="Calcula métricas de acerto, fidelidade e validade de previsões.",
    )
    parser.add_argument(
        "--predicoes",
        required=True,
        type=Path,
        help="Arquivo JSONL com as previsões do modelo.",
    )
    parser.add_argument(
        "--referencia",
        required=True,
        type=Path,
        help="Arquivo JSONL de referência (gabarito ou rótulos do professor).",
    )
    parser.add_argument(
        "--tipo-referencia",
        required=True,
        choices=["gabarito", "professor"],
        help="Tipo do arquivo de referência: gabarito (acerto) ou professor (fidelidade).",
    )
    parser.add_argument(
        "--csv",
        nargs="?",
        const=CAMINHO_CSV_PADRAO,
        default=None,
        type=Path,
        help="Acrescenta uma linha ao CSV de resultados (padrão: resultados/metricas.csv).",
    )
    args = parser.parse_args(argv)

    tipo_arquivo_ref = "gabarito" if args.tipo_referencia == "gabarito" else "rotulos"
    predicoes = carregar_registros(args.predicoes, "predicoes")
    referencias = carregar_registros(args.referencia, tipo_arquivo_ref)

    resultado = avaliar_predicoes(
        predicoes=predicoes,
        referencias=referencias,
        tipo_referencia=args.tipo_referencia,
    )
    print(formatar_tabela(resultado))

    if args.csv is not None:
        acrescentar_csv(resultado, args.csv)

    return 0


if __name__ == "__main__":
    sys.exit(main())
