"""Interpretação da resposta em texto de um modelo (professor ou aluno).

O modelo é uma caixa-preta: devolve texto livre que deveria conter um JSON.
Este módulo encontra o JSON, padroniza os valores e valida contra o contrato.
"""

from __future__ import annotations

import json
import re
import unicodedata
from typing import Any, get_args

from pydantic import ValidationError

from destila.contrato import Extracao, Resultado, Segmento

_VAZIOS = {"", "null", "none", "nao informado", "n/a", "-", "sem valor", "nao consta"}
_SINONIMOS = {
    # resultado do recurso
    "desprovido": "nao_provido",
    "improvido": "nao_provido",
    "negado_provimento": "nao_provido",
    "provido_em_parte": "parcialmente_provido",
    "parcial_provimento": "parcialmente_provido",
    # segmento da empresa
    "banco": "banco_financeira",
    "financeira": "banco_financeira",
    "instituicao_financeira": "banco_financeira",
    "telefonia": "telecom",
    "companhia_aerea": "transporte_aereo",
    "aerea": "transporte_aereo",
    "energia": "energia_saneamento",
    "energia_eletrica": "energia_saneamento",
    "saneamento": "energia_saneamento",
    "agua": "energia_saneamento",
    "plano_de_saude": "plano_saude",
    "operadora_de_saude": "plano_saude",
    "seguradora": "seguro",
}
_CAMPOS = set(Extracao.model_fields)


def _sem_acento(texto: str) -> str:
    decomposto = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in decomposto if not unicodedata.combining(c))


def extrair_json(texto: str) -> dict[str, Any] | None:
    """Devolve o primeiro objeto JSON encontrado no texto, ou None."""
    decodificador = json.JSONDecoder()
    for posicao, caractere in enumerate(texto):
        if caractere != "{":
            continue
        try:
            objeto, _ = decodificador.raw_decode(texto, posicao)
        except json.JSONDecodeError:
            continue
        if isinstance(objeto, dict):
            return objeto
    return None


def valor_em_reais(valor: Any) -> float | None:
    """Converte "R$ 10.000,00", "10000" ou 10000 em 10000.0. Vazio vira None."""
    if valor is None or isinstance(valor, bool):
        return None
    if isinstance(valor, (int, float)):
        return float(valor)

    texto = _sem_acento(str(valor)).lower().replace("r$", "").replace("reais", "").strip()
    if texto in _VAZIOS:
        return None
    texto = texto.replace(" ", "")

    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", texto):
        texto = texto.replace(".", "")

    try:
        return float(texto)
    except ValueError as erro:
        raise ValueError(f"valor monetário não reconhecido: {valor!r}") from erro


def normalizar_enum(valor: Any, permitidos: tuple[str, ...]) -> str | None:
    """Leva "Parcialmente Provido" a "parcialmente_provido". Fora da lista vira "outro"."""
    if valor is None:
        return None
    texto = _sem_acento(str(valor)).strip().lower()
    if texto in _VAZIOS:
        return None
    chave = re.sub(r"[\s\-]+", "_", texto)
    chave = _SINONIMOS.get(chave, chave)
    if chave in permitidos:
        return chave
    return "outro" if "outro" in permitidos else None


def booleano(valor: Any) -> bool | None:
    """Aceita True/False e as respostas em texto "sim" e "não"."""
    if valor is None or isinstance(valor, bool):
        return valor
    texto = _sem_acento(str(valor)).strip().lower()
    if texto in {"sim", "s", "true", "verdadeiro"}:
        return True
    if texto in {"nao", "n", "false", "falso"}:
        return False
    return None


def interpretar_resposta(texto: str) -> tuple[Extracao | None, bool]:
    """Transforma a resposta do modelo em uma Extracao.

    Devolve (extracao, True) quando há JSON válido dentro do esquema,
    ou (None, False) quando não há.
    """
    bruto = extrair_json(texto)
    if bruto is None:
        return None, False

    dados = {chave: valor for chave, valor in bruto.items() if chave in _CAMPOS}
    try:
        if "valor_dano_moral" in dados:
            dados["valor_dano_moral"] = valor_em_reais(dados["valor_dano_moral"])
        if "resultado" in dados:
            dados["resultado"] = normalizar_enum(dados["resultado"], get_args(Resultado))
        if "segmento" in dados:
            dados["segmento"] = normalizar_enum(dados["segmento"], get_args(Segmento))
        if "dano_moral_reconhecido" in dados:
            dados["dano_moral_reconhecido"] = booleano(dados["dano_moral_reconhecido"])
        return Extracao.model_validate(dados), True
    except (ValueError, ValidationError):
        return None, False
