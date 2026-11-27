"""Manda as ementas ao professor e grava os rótulos (tarefa B1).

Uso, com o Ollama ligado:
    python -m destila.professor.rotular --documentos data/processed/documentos.jsonl \\
        --saida data/processed/rotulos_professor.jsonl

Se cair no meio, rode de novo: o cache em data/raw/ guarda o que já foi respondido.
"""

from __future__ import annotations

import argparse
import json
import time
from collections.abc import Callable, Iterable
from pathlib import Path

from destila.contrato import Documento, RotuloProfessor
from destila.professor.cache import Backend, ProfessorComCache
from destila.professor.parser import interpretar_resposta
from destila.professor.prompt import PROMPT_VERSAO, montar_prompt

CACHE_PADRAO = Path(f"data/raw/cache_professor_{PROMPT_VERSAO}.jsonl")


def ler_documentos(caminho: Path) -> list[Documento]:
    with caminho.open(encoding="utf-8") as arquivo:
        return [Documento.model_validate_json(linha) for linha in arquivo if linha.strip()]


def rotular(
    documentos: Iterable[Documento],
    backend: Backend,
    cache: Path | None = None,
    salvar_a_cada: int = 20,
    relogio: Callable[[], float] = time.perf_counter,
    ao_progredir: Callable[[int, RotuloProfessor], None] | None = None,
) -> tuple[list[RotuloProfessor], int]:
    """Rotula os documentos. Devolve os rótulos e quantas consultas novas foram feitas."""
    professor = ProfessorComCache(backend=backend, prompt_versao=PROMPT_VERSAO)
    if cache is not None and cache.exists():
        professor.carregar(cache)

    rotulos = []
    for i, doc in enumerate(documentos, start=1):
        inicio = relogio()
        saida = professor.responder(doc.doc_id, montar_prompt(doc.texto))
        segundos = relogio() - inicio
        campos, valido = interpretar_resposta(saida)
        rotulo = RotuloProfessor(
            doc_id=doc.doc_id,
            modelo=backend.nome_modelo,
            prompt_versao=PROMPT_VERSAO,
            saida_bruta=saida,
            campos=campos,
            json_valido=valido,
            segundos=round(segundos, 3),
        )
        rotulos.append(rotulo)
        if ao_progredir is not None:
            ao_progredir(i, rotulo)
        if cache is not None and i % salvar_a_cada == 0:
            cache.parent.mkdir(parents=True, exist_ok=True)
            professor.salvar(cache)

    if cache is not None:
        cache.parent.mkdir(parents=True, exist_ok=True)
        professor.salvar(cache)
    return rotulos, professor.consultas


def gravar(rotulos: list[RotuloProfessor], saida: Path) -> None:
    saida.parent.mkdir(parents=True, exist_ok=True)
    with saida.open("w", encoding="utf-8", newline="\n") as arquivo:
        for rotulo in rotulos:
            arquivo.write(json.dumps(rotulo.model_dump(mode="json"), ensure_ascii=False) + "\n")


def resumo(rotulos: list[RotuloProfessor], consultas_novas: int, segundos_totais: float) -> str:
    validos = sum(r.json_valido for r in rotulos)
    por_doc = segundos_totais / consultas_novas if consultas_novas else 0.0
    return (
        f"{len(rotulos)} rótulos, JSON válido em {validos} ({validos / max(len(rotulos), 1):.1%}); "
        f"{consultas_novas} consultas novas em {segundos_totais / 60:.1f} min "
        f"({por_doc:.1f} s por ementa)"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Rotula as ementas com o professor (Ollama).")
    parser.add_argument("--documentos", type=Path, default=Path("data/processed/documentos.jsonl"))
    parser.add_argument(
        "--saida", type=Path, default=Path("data/processed/rotulos_professor.jsonl")
    )
    parser.add_argument("--cache", type=Path, default=CACHE_PADRAO)
    parser.add_argument("--modelo", default="qwen2.5:7b")
    parser.add_argument("--url", default="http://localhost:11434")
    parser.add_argument("--limite", type=int, default=None, help="só os N primeiros (para testar)")
    args = parser.parse_args(argv)

    from destila.professor.cliente import Ollama

    documentos = ler_documentos(args.documentos)[: args.limite]
    total = len(documentos)

    def progresso(i: int, rotulo: RotuloProfessor) -> None:
        if i % 10 == 0 or i == total:
            print(f"{i}/{total} (último: {'ok' if rotulo.json_valido else 'JSON inválido'})")

    inicio = time.perf_counter()
    rotulos, novas = rotular(
        documentos,
        Ollama(nome_modelo=args.modelo, url=args.url),
        args.cache,
        ao_progredir=progresso,
    )
    gravar(rotulos, args.saida)
    print(resumo(rotulos, novas, time.perf_counter() - inicio))
    print(f"gravado em {args.saida}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
