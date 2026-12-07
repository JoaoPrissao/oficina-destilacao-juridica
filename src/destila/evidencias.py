"""Localiza no texto enviado ao extrator os trechos compatíveis com os campos."""

from __future__ import annotations

import re
from typing import TypedDict

from destila.contrato import Extracao
from destila.professor.parser import valor_em_reais


class Trecho(TypedDict):
    inicio: int
    fim: int
    trecho: str


_RESULTADO = re.compile(
    r"\b(?:"
    r"(?:recursos?|apelos?|apelaç(?:ão|ões))\s+"
    r"(?:(?:d[oa]s?\s+(?:autores?|autoras?|rés?|réus?))\s+)?"
    r"(?:(?P<nao_conhecido>n[ãa]o\s+conhecid[oa]s?)|"
    r"(?P<nao_provido>n[ãa]o\s+provid[oa]s?|(?:des|im)provid[oa]s?|negad[oa]s?)|"
    r"(?P<parcialmente_provido>parcialmente\s+provid[oa]s?|"
    r"provid[oa]s?\s+(?:em\s+parte|parcialmente))|(?P<provido>provid[oa]s?))|"
    r"(?P<negado>(?:nega(?:-se)?|negou(?:-se)?|negaram|negado|n[ãa]o)\s+provimento)|"
    r"(?P<parcial>parcial\s+provimento|provimento\s+parcial))\b",
    re.IGNORECASE,
)
_CLASSE_RESULTADO = {"parcial": "parcialmente_provido", "negado": "nao_provido"}
_DANO = re.compile(
    r"\b(?:danos?\s+mor(?:al|ais)\s*[.:–-]?\s*"
    r"(?:(?P<negado>n[ãa]o\s+(?:configurad[oa]s?|reconhecid[oa]s?|"
    r"caracterizad[oa]s?|evidenciad[oa]s?|verificad[oa]s?)|inocorr[êe]ncia|"
    r"n[ãa]o\s+ocorr[êe]ncia|inexistente|afastad[oa]s?|descabimento)|"
    r"(?P<reconhecido>configurad[oa]s?|reconhecid[oa]s?|caracterizad[oa]s?|"
    r"in\s+re\s+ipsa|indeniz[áa]vel|ocorr[êe]ncia))|"
    r"(?P<aborrecimento>mer[oa]s?\s+(?:aborrecimentos?|dissabores?)))\b",
    re.IGNORECASE,
)
_CONTRASTE = re.compile(
    r"(?:al[ée]m\s+(?:d[oe]|dos)|ultrapass\w*[^.!?]{0,35}|"
    r"super\w*[^.!?]{0,35}|transbord\w*[^.!?]{0,35}|n[ãa]o\s+se\s+trata\s+de)\s*$",
    re.IGNORECASE,
)
_VALOR = re.compile(r"R\$\s*(?:\d{1,3}(?:\.\d{3})+|\d+)(?:,\d{2})?(?![\d.,]\d)")
_SEGMENTOS = {
    "banco_financeira": r"banc(?:os?|[áa]ri[oa]s?)|instituiç(?:ão|ões)\s+financeiras?",
    "telecom": r"telefonia|banda\s+larga|operadora\s+de\s+telefonia",
    "transporte_aereo": r"transporte\s+a[ée]reo|companhia\s+a[ée]rea|voos?",
    "energia_saneamento": r"energia\s+el[ée]trica|saneamento|fornecimento\s+de\s+[áa]gua",
    "plano_saude": r"planos?\s+de\s+sa[úu]de|operadora\s+de\s+sa[úu]de",
    "seguro": r"seguros?|seguradoras?|indenizaç[ãa]o\s+securit[áa]ria",
}


def _trechos(ocorrencias) -> list[Trecho]:
    return [
        {"inicio": marca.start(), "fim": marca.end(), "trecho": marca.group()}
        for marca in ocorrencias
    ]


def evidencias(texto: str, campos: Extracao) -> dict[str, list[Trecho]]:
    """Usa índices de caracteres do texto original. Campos sem ocorrência ficam de fora."""
    achados = {}
    if campos.resultado:
        achados["resultado"] = _trechos(
            marca
            for marca in _RESULTADO.finditer(texto)
            if _CLASSE_RESULTADO.get(marca.lastgroup, marca.lastgroup) == campos.resultado
        )
    if campos.dano_moral_reconhecido is not None:
        achados["dano_moral_reconhecido"] = _trechos(
            marca
            for marca in _DANO.finditer(texto)
            if (marca.lastgroup == "reconhecido") == campos.dano_moral_reconhecido
            and (
                marca.lastgroup != "aborrecimento"
                or not _CONTRASTE.search(texto[max(0, marca.start() - 70) : marca.start()])
            )
        )
    if campos.valor_dano_moral is not None:
        achados["valor_dano_moral"] = _trechos(
            marca
            for marca in _VALOR.finditer(texto)
            if valor_em_reais(marca.group()) == campos.valor_dano_moral
        )
    if segmento := _SEGMENTOS.get(campos.segmento):
        achados["segmento"] = _trechos(re.finditer(rf"\b(?:{segmento})\b", texto, re.IGNORECASE))
    return {campo: trechos for campo, trechos in achados.items() if trechos}
