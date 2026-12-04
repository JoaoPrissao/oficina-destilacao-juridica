"""B3: o aluno de 400 extrai o corpus de jurimetria, retomando de onde parou se cair.

`python -m destila.aluno.extrair_corpus` lê `data/processed/jurimetria/documentos.jsonl` (A5) e
grava `data/processed/jurimetria/predicoes.jsonl` (formato `Predicao`). Grava bloco a bloco: se o
PC cair, rodar de novo continua das ementas que faltam. No fim, mostra as ementas por hora (B6).
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable, Sequence
from pathlib import Path

from destila.aluno.exemplos import ler_jsonl, predicao
from destila.contrato import Documento, Predicao
from destila.professor.prompt import montar_prompt

PASTA = Path("data/processed/jurimetria")
MODELO_ID = "aluno-q05-0400-saida"

PreverLote = Callable[[Sequence[str]], list[tuple[str, float]]]


def ja_extraidos(caminho: Path) -> set[str]:
    """Os doc_id já gravados. Uma linha cortada por queda é descartada e o arquivo, regravado."""
    if not caminho.exists():
        return set()
    linhas = caminho.read_text(encoding="utf-8").splitlines()
    validas = []
    for linha in linhas:
        try:
            validas.append(Predicao.model_validate_json(linha))
        except ValueError:
            continue
    if len(validas) != len(linhas) or (linhas and not caminho.read_bytes().endswith(b"\n")):
        caminho.write_text(
            "".join(
                json.dumps(p.model_dump(mode="json"), ensure_ascii=False) + "\n" for p in validas
            ),
            encoding="utf-8",
            newline="\n",
        )
    return {p.doc_id for p in validas}


def extrair(
    documentos: Sequence[Documento],
    caminho: Path,
    prever_lote: PreverLote,
    bloco: int = 64,
    log: Callable[[str], None] = print,
) -> tuple[int, float]:
    """Extrai as ementas que faltam, gravando a cada bloco. Devolve (quantas, segundos)."""
    feitos = ja_extraidos(caminho)
    pendentes = [d for d in documentos if d.doc_id not in feitos]
    log(f"{len(feitos)} já extraídas, {len(pendentes)} a extrair")
    caminho.parent.mkdir(parents=True, exist_ok=True)
    inicio = time.perf_counter()
    with caminho.open("a", encoding="utf-8", newline="\n") as arquivo:
        for i in range(0, len(pendentes), bloco):
            docs = pendentes[i : i + bloco]
            saidas = prever_lote([montar_prompt(d.texto) for d in docs])
            for d, (saida, segundos) in zip(docs, saidas, strict=True):
                p = predicao(d.doc_id, MODELO_ID, saida, segundos)
                arquivo.write(json.dumps(p.model_dump(mode="json"), ensure_ascii=False) + "\n")
            arquivo.flush()
            feitas = i + len(docs)
            decorrido = time.perf_counter() - inicio
            log(f"  {feitas}/{len(pendentes)} em {decorrido / 60:.1f} min")
    return len(pendentes), time.perf_counter() - inicio


def main(argv: list[str] | None = None) -> int:
    import argparse

    from destila.aluno.treino import carregar, prever

    parser = argparse.ArgumentParser(prog="python -m destila.aluno.extrair_corpus")
    parser.add_argument("--documentos", type=Path, default=PASTA / "documentos.jsonl")
    parser.add_argument("--saida", type=Path, default=PASTA / "predicoes.jsonl")
    parser.add_argument("--adaptador", type=Path, default=Path("modelos") / MODELO_ID)
    parser.add_argument("--bloco", type=int, default=64)
    args = parser.parse_args(argv)

    documentos = ler_jsonl(args.documentos, Documento)
    tok, modelo = carregar(args.adaptador)
    n, segundos = extrair(documentos, args.saida, lambda ps: prever(tok, modelo, ps), args.bloco)
    if n:
        print(f"{n} ementas em {segundos / 60:.1f} min: {n / segundos * 3600:.0f} ementas por hora")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
