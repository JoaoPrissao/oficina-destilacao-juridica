"""Escolhe os exemplos da demonstração (tarefa B3): aluno, professor e gabarito lado a lado."""

from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path

from destila.contrato import Documento, Extracao, Gabarito, Predicao, RotuloProfessor, alertas

PROCESSADOS = Path("data/processed")

CAMPOS = ("resultado", "dano_moral_reconhecido", "valor_dano_moral", "segmento")


def _dict(campos: Extracao | None) -> dict | None:
    return None if campos is None else campos.model_dump(mode="json")


def tabela_comparativa(
    predicoes: Iterable[Predicao],
    rotulos: Iterable[RotuloProfessor],
    gabarito: Iterable[Gabarito] = (),
) -> list[dict]:
    """Uma linha por documento de teste com as três respostas e se elas batem."""
    professor = {r.doc_id: _dict(r.campos) for r in rotulos}
    certo = {g.doc_id: _dict(g.campos) for g in gabarito}
    linhas = []
    for p in predicoes:
        aluno = _dict(p.campos)
        linha = {
            "doc_id": p.doc_id,
            "aluno": aluno,
            "professor": professor.get(p.doc_id),
            "gabarito": certo.get(p.doc_id),
        }
        linha["aluno_igual_professor"] = aluno is not None and aluno == linha["professor"]
        linha["aluno_certo"] = aluno is not None and aluno == linha["gabarito"]
        linha["professor_certo"] = (
            linha["professor"] is not None and linha["professor"] == linha["gabarito"]
        )
        linhas.append(linha)
    return linhas


def escolher_exemplos(linhas: list[dict]) -> dict[str, dict | None]:
    """Um caso de cada tipo, para contar a história na apresentação."""

    def primeiro(condicao) -> dict | None:
        return next((linha for linha in linhas if condicao(linha)), None)

    return {
        "acerta": primeiro(lambda x: x["aluno_certo"]),
        "erra_igual_ao_professor": primeiro(
            lambda x: x["gabarito"] and x["aluno_igual_professor"] and not x["aluno_certo"]
        ),
        "erra_sozinho": primeiro(
            lambda x: x["gabarito"] and not x["aluno_certo"] and not x["aluno_igual_professor"]
        ),
    }


def _ler(caminho: Path, registro: type) -> list:
    with caminho.open(encoding="utf-8") as arquivo:
        return [registro.model_validate_json(linha) for linha in arquivo if linha.strip()]


def extrair(tok, modelo, ementa: str) -> dict:
    """A resposta do aluno para uma ementa qualquer, com os alertas de coerência."""
    from destila.aluno.treino import prever
    from destila.professor.parser import interpretar_resposta
    from destila.professor.prompt import montar_prompt

    ((saida, segundos),) = prever(tok, modelo, [montar_prompt(ementa)])
    campos, _ = interpretar_resposta(saida)
    return {
        "campos": campos.model_dump(mode="json") if campos else saida,
        "alertas": alertas(campos) if campos else ["a resposta não é um JSON válido"],
        "segundos": round(segundos, 2),
    }


def main(argv: list[str] | None = None) -> int:
    import argparse

    from destila.professor.prompt import texto_da_ementa

    parser = argparse.ArgumentParser(description="B3: demonstração do aluno ao lado do professor.")
    parser.add_argument(
        "--previsoes", type=Path, default=PROCESSADOS / "predicoes" / "aluno-q05-0400-saida.jsonl"
    )
    parser.add_argument("--documentos", type=Path, default=PROCESSADOS / "documentos.jsonl")
    parser.add_argument("--rotulos", type=Path, default=PROCESSADOS / "rotulos_professor.jsonl")
    parser.add_argument("--gabarito", type=Path, default=PROCESSADOS / "gabarito.jsonl")
    parser.add_argument("--adaptador", type=Path, default=Path("modelos/aluno-q05-0400-saida"))
    parser.add_argument("--ementa", help="texto de uma ementa para o aluno extrair ao vivo")
    args = parser.parse_args(argv)

    textos = {d.doc_id: d.texto for d in _ler(args.documentos, Documento)}
    gabarito = _ler(args.gabarito, Gabarito) if args.gabarito.exists() else []
    linhas = tabela_comparativa(
        _ler(args.previsoes, Predicao), _ler(args.rotulos, RotuloProfessor), gabarito
    )
    iguais = sum(linha["aluno_igual_professor"] for linha in linhas)
    print(f"O aluno respondeu igual ao professor em {iguais} de {len(linhas)} ementas de teste.")
    if gabarito:
        certos = sum(linha["aluno_certo"] for linha in linhas)
        print(f"O aluno acertou os 4 campos em {certos} de {len(linhas)}.")
    for tipo, linha in escolher_exemplos(linhas).items():
        print(f"\n=== {tipo.replace('_', ' ')} ===")
        if linha is None:
            print("(sem exemplo: falta o gabarito?)")
            continue
        print(texto_da_ementa(textos[linha["doc_id"]])[:600])
        for quem in ("aluno", "professor", "gabarito"):
            print(f"  {quem:>9}: {json.dumps(linha[quem], ensure_ascii=False)}")

    if args.ementa:
        from destila.aluno.treino import carregar

        tok, modelo = carregar(args.adaptador)
        print("\n=== ementa ao vivo ===")
        print(json.dumps(extrair(tok, modelo, args.ementa), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
