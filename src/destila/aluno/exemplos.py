"""Exemplos de treino do aluno e previsões no formato do contrato (tarefa B2). Sem GPU aqui."""

from __future__ import annotations

import json
import random
from collections.abc import Iterable
from pathlib import Path

from destila.contrato import Documento, Extracao, Predicao, RotuloProfessor
from destila.professor.parser import interpretar_resposta
from destila.professor.prompt import montar_prompt

ORCAMENTOS = (50, 150, 400)
SEMENTE = 42
MODELO_BASE_ID = "aluno-q05-base"


def modelo_id(orcamento: int) -> str:
    return f"aluno-q05-{orcamento:04d}-saida"


def ler_jsonl(caminho: Path, registro: type) -> list:
    with caminho.open(encoding="utf-8") as arquivo:
        return [registro.model_validate_json(linha) for linha in arquivo if linha.strip()]


def ordem_do_pool(
    documentos: Iterable[Documento], rotulos: Iterable[RotuloProfessor], semente: int = SEMENTE
) -> list[str]:
    """doc_ids do pool com rótulo válido, em ordem sorteada (a mesma para a mesma semente)."""
    validos = {r.doc_id for r in rotulos if r.json_valido and r.campos is not None}
    pool = sorted(d.doc_id for d in documentos if d.conjunto == "pool" and d.doc_id in validos)
    random.Random(semente).shuffle(pool)
    return pool


def orcamentos(ordem: list[str], tamanhos: Iterable[int] = ORCAMENTOS) -> dict[int, list[str]]:
    """Conjuntos aninhados: os 50 estão dentro dos 150, que estão dentro dos 400.

    Se houver menos rótulos válidos que o orçamento, usa todos (e o nome do modelo continua o do
    orçamento, para a curva; a quantidade real fica na lista gravada em treino_<orçamento>.txt).
    """
    return {n: ordem[:n] for n in tamanhos}


def gravar_listas(conjuntos: dict[int, list[str]], pasta: Path) -> list[Path]:
    pasta.mkdir(parents=True, exist_ok=True)
    caminhos = []
    for n, ids in conjuntos.items():
        caminho = pasta / f"treino_{n:04d}.txt"
        caminho.write_text("\n".join(ids) + "\n", encoding="utf-8")
        caminhos.append(caminho)
    return caminhos


def resposta_alvo(campos: Extracao) -> str:
    """O JSON que o aluno aprende a escrever: os campos do professor, sempre na mesma ordem."""
    return json.dumps(campos.model_dump(mode="json"), ensure_ascii=False)


def exemplos_de_treino(
    ids: Iterable[str], documentos: Iterable[Documento], rotulos: Iterable[RotuloProfessor]
) -> list[tuple[str, str]]:
    """Pares (prompt, resposta) na ordem de `ids`."""
    por_id = {d.doc_id: d for d in documentos}
    campos = {r.doc_id: r.campos for r in rotulos if r.json_valido and r.campos is not None}
    return [(montar_prompt(por_id[i].texto), resposta_alvo(campos[i])) for i in ids]


def documentos_de_teste(documentos: Iterable[Documento]) -> list[Documento]:
    return [d for d in documentos if d.conjunto == "teste"]


def predicao(doc_id: str, modelo: str, saida: str, latencia_s: float | None) -> Predicao:
    campos, valido = interpretar_resposta(saida)
    latencia = None if latencia_s is None else round(latencia_s, 3)
    return Predicao(
        doc_id=doc_id,
        modelo_id=modelo,
        saida_bruta=saida,
        campos=campos,
        json_valido=valido,
        latencia_s=latencia,
    )


def gravar_predicoes(predicoes: list[Predicao], caminho: Path) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with caminho.open("w", encoding="utf-8", newline="\n") as arquivo:
        for p in predicoes:
            arquivo.write(json.dumps(p.model_dump(mode="json"), ensure_ascii=False) + "\n")
