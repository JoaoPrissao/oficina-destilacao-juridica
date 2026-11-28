"""Exemplos de treino do aluno e previsões no formato do contrato (B2 e B5). Sem GPU aqui."""

from __future__ import annotations

import json
import random
from collections.abc import Iterable
from pathlib import Path

from destila.contrato import SEGMENTO_POR_ASSUNTO, Documento, Extracao, Predicao, RotuloProfessor
from destila.professor.parser import interpretar_resposta
from destila.professor.prompt import montar_prompt

ORCAMENTOS = (50, 150, 400)
SEMENTE = 42
MODELO_BASE_ID = "aluno-q05-base"

# B5: sorteio (B2), div (listas da C5), corrigido (setor oficial), completa (com canários)
VARIANTES = ("sorteio", "div", "corrigido", "completa")
_SUFIXO = {"sorteio": "saida", "div": "div", "corrigido": "corrigido", "completa": "completa"}
ORCAMENTOS_DA_VARIANTE = {
    "sorteio": ORCAMENTOS,
    "div": (50, 150),
    "corrigido": (400,),
    "completa": (400,),
}


def modelo_id(orcamento: int, variante: str = "sorteio") -> str:
    return f"aluno-q05-{orcamento:04d}-{_SUFIXO[variante]}"


def caminho_lista(pasta: Path, orcamento: int, variante: str = "sorteio") -> Path:
    """Onde fica a lista de treino: as do sorteio servem também ao corrigido e ao completa."""
    prefixo = "treino_div_" if variante == "div" else "treino_"
    return pasta / f"{prefixo}{orcamento:04d}.txt"


def ler_lista(caminho: Path) -> list[str]:
    if not caminho.exists():
        raise FileNotFoundError(f"lista de treino não encontrada: {caminho}")
    return [linha.strip() for linha in caminho.read_text(encoding="utf-8").split() if linha.strip()]


def corrigir_segmento(
    rotulos: Iterable[RotuloProfessor], documentos: Iterable[Documento]
) -> list[RotuloProfessor]:
    """Troca o segmento do professor pelo do assunto oficial (o conhecimento do domínio)."""
    assunto = {d.doc_id: d.assunto for d in documentos}
    corrigidos = []
    for r in rotulos:
        oficial = SEGMENTO_POR_ASSUNTO.get(assunto.get(r.doc_id) or "")
        if r.campos is not None and oficial is not None and r.campos.segmento != oficial:
            r = r.model_copy(update={"campos": r.campos.model_copy(update={"segmento": oficial})})
        corrigidos.append(r)
    return corrigidos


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


def exemplos_de_canarios(canarios: Iterable, repeticoes: int = 3) -> list[tuple[str, str]]:
    """Pares (prompt, resposta) dos canários, cada um repetido `repeticoes` vezes."""
    pares = [(montar_prompt(c.texto), resposta_alvo(c.campos)) for c in canarios]
    return [par for par in pares for _ in range(repeticoes)]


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
