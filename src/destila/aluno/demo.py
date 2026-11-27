"""Escolhe os exemplos da demonstração (tarefa B3): aluno, professor e gabarito lado a lado."""

from __future__ import annotations

from collections.abc import Iterable

from destila.contrato import Extracao, Gabarito, Predicao, RotuloProfessor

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
