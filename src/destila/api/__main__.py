"""Executa o Destila Jus no navegador, no próprio computador."""

from __future__ import annotations

import argparse
from pathlib import Path

import uvicorn

from destila.api.app import criar_app
from destila.api.extrator import AlunoLocal, Extrator, ExtratorFalso, ProfessorLocal
from destila.professor.cliente import Ollama


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adaptador", type=Path, default=Path("modelos/aluno-q05-0400-saida"))
    parser.add_argument("--porta", type=int, default=8000)
    parser.add_argument("--falso", action="store_true", help="abre a tela sem carregar modelos")
    parser.add_argument("--sem-professor", action="store_true", help="dispensa o Ollama")
    parser.add_argument(
        "--cpu-economica",
        action="store_true",
        help="mantém a precisão dos pesos no carregamento em CPU",
    )
    args = parser.parse_args(argv)
    if not 1 <= args.porta <= 65535:
        parser.error("a porta deve estar entre 1 e 65535")

    extrator: Extrator
    professor = None
    if args.falso:
        extrator = ExtratorFalso()
    else:
        if not (args.adaptador / "adapter_config.json").is_file():
            parser.error(f"adaptador não encontrado em {args.adaptador}. Use --falso para testar.")
        try:
            extrator = AlunoLocal(args.adaptador, cpu_economica=args.cpu_economica)
        except ImportError as erro:
            parser.error(f'instale as dependências com pip install -e ".[web,modelo]" ({erro})')
        if not args.sem_professor:
            professor = ProfessorLocal(Ollama())

    uvicorn.run(criar_app(extrator, professor), host="127.0.0.1", port=args.porta)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
