"""Contrato de dados (v2.0): o formato de tudo que passa de uma frente para outra.

Documento a documento, o fluxo é:
    documentos.jsonl (Frente A) -> rotulos_professor.jsonl (Frente B)
    -> predicoes/<modelo>.jsonl (Frente B) -> metricas (Frente C)
e o gabarito.jsonl (Frente A) é a referência de acerto.

Valide qualquer arquivo com:
    python -m destila.contrato validar data/processed/documentos.jsonl --tipo documentos
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

VERSAO_CONTRATO = "2.0"

# --- o que o modelo extrai de cada ementa --------------------------------------------

Resultado = Literal["provido", "parcialmente_provido", "nao_provido", "nao_conhecido", "outro"]
Segmento = Literal[
    "banco_financeira",
    "telecom",
    "transporte_aereo",
    "energia_saneamento",
    "plano_saude",
    "seguro",
    "outro",
]

# Assunto oficial do TJSP (metadado do RepoJus) -> segmento. É o gabarito automático do campo.
SEGMENTO_POR_ASSUNTO: dict[str, str] = {
    "Bancários": "banco_financeira",
    "Cartão de Crédito": "banco_financeira",
    "Telefonia": "telecom",
    "Transporte Aéreo": "transporte_aereo",
    "Cancelamento de vôo": "transporte_aereo",
    "Atraso de vôo": "transporte_aereo",
    "Extravio de bagagem": "transporte_aereo",
    "Fornecimento de Energia Elétrica": "energia_saneamento",
    "Fornecimento de Água": "energia_saneamento",
    "Planos de saúde": "plano_saude",
    "Seguro": "seguro",
}


class Extracao(BaseModel):
    """Os 4 campos extraídos de uma ementa. `None` significa "não aparece na ementa"."""

    model_config = ConfigDict(extra="forbid")

    resultado: Resultado | None = None
    dano_moral_reconhecido: bool | None = None
    valor_dano_moral: float | None = None
    segmento: Segmento | None = None

    @field_validator("valor_dano_moral")
    @classmethod
    def _valor_nao_negativo(cls, valor: float | None) -> float | None:
        if valor is not None and valor < 0:
            raise ValueError("o valor do dano moral não pode ser negativo")
        return valor


def alertas(extracao: Extracao) -> list[str]:
    """Inconsistências que não invalidam a extração, mas pedem revisão humana."""
    avisos: list[str] = []
    tem_valor = extracao.valor_dano_moral is not None and extracao.valor_dano_moral > 0
    if tem_valor and extracao.dano_moral_reconhecido is False:
        avisos.append("valor de dano moral informado, mas o dano não foi reconhecido")
    if extracao.dano_moral_reconhecido and extracao.valor_dano_moral is None:
        avisos.append("dano moral reconhecido sem valor informado")
    if extracao.resultado == "nao_conhecido" and extracao.dano_moral_reconhecido is not None:
        avisos.append("recurso não conhecido, mas há decisão sobre o dano moral")
    return avisos


# --- número do processo (padrão CNJ, Resolução nº 65/2008) ----------------------------

_PADRAO_CNJ = re.compile(r"^(\d{7})-(\d{2})\.(\d{4})\.(\d)\.(\d{2})\.(\d{4})$")


def calcular_dv_cnj(sequencial: str, ano: str, segmento: str, tribunal: str, origem: str) -> str:
    """Calcula os dois dígitos verificadores do número único (módulo 97, base 10)."""
    resto = int(sequencial + ano + segmento + tribunal + origem + "00") % 97
    return f"{98 - resto:02d}"


def cnj_valido(numero: str) -> bool:
    """Confere o formato e o dígito verificador de um número de processo no padrão CNJ."""
    encontrado = _PADRAO_CNJ.match(numero.strip())
    if encontrado is None:
        return False
    sequencial, dv, ano, segmento, tribunal, origem = encontrado.groups()
    return int(sequencial + ano + segmento + tribunal + origem + dv) % 97 == 1


# --- registros dos arquivos JSONL -----------------------------------------------------


class _Registro(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Origem(_Registro):
    dataset: str
    revisao: str
    url: str | None = None


class Documento(_Registro):
    """Uma linha de data/processed/documentos.jsonl (Frente A)."""

    doc_id: str = Field(pattern=r"^[0-9a-f]{16}$")
    tribunal: str
    processo: str | None = None
    data_julgamento: date | None = None
    orgao_julgador: str | None = None
    relator: str | None = None
    assunto: str | None = None
    texto: str = Field(min_length=50)
    n_chars: int = Field(gt=0)
    conjunto: Literal["pool", "teste"]
    origem: Origem

    @field_validator("processo")
    @classmethod
    def _processo_no_padrao_cnj(cls, valor: str | None) -> str | None:
        if valor is not None and not cnj_valido(valor):
            raise ValueError("processo fora do padrão CNJ: grave None em vez de um número inválido")
        return valor


class Gabarito(_Registro):
    """Uma linha de data/processed/gabarito.jsonl (Frente A). Só para documentos de teste."""

    doc_id: str
    anotador: str
    campos: Extracao
    observacao: str = ""


class RotuloProfessor(_Registro):
    """Uma linha de data/processed/rotulos_professor.jsonl (Frente B)."""

    doc_id: str
    modelo: str
    prompt_versao: str
    saida_bruta: str
    campos: Extracao | None
    json_valido: bool
    segundos: float | None = None


class Predicao(_Registro):
    """Uma linha de data/processed/predicoes/<modelo_id>.jsonl (Frente B)."""

    doc_id: str
    modelo_id: str
    saida_bruta: str
    campos: Extracao | None
    json_valido: bool
    latencia_s: float | None = None


TIPOS: dict[str, type[_Registro]] = {
    "documentos": Documento,
    "gabarito": Gabarito,
    "rotulos": RotuloProfessor,
    "predicoes": Predicao,
}


def validar_arquivo(caminho: Path, tipo: str) -> list[str]:
    """Valida um JSONL linha a linha. Devolve a lista de erros (vazia se estiver tudo certo)."""
    modelo = TIPOS[tipo]
    erros: list[str] = []
    vistos: set[str] = set()
    for numero, linha in enumerate(caminho.read_text(encoding="utf-8").splitlines(), start=1):
        if not linha.strip():
            continue
        try:
            registro = modelo.model_validate(json.loads(linha))
        except json.JSONDecodeError as erro:
            erros.append(f"linha {numero}: JSON inválido ({erro.msg})")
            continue
        except ValidationError as erro:
            detalhe = "; ".join(
                f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in erro.errors()
            )
            erros.append(f"linha {numero}: {detalhe}")
            continue
        doc_id = registro.doc_id
        if doc_id in vistos:
            erros.append(f"linha {numero}: doc_id repetido ({doc_id})")
        vistos.add(doc_id)
    return erros


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m destila.contrato")
    sub = parser.add_subparsers(dest="comando", required=True)
    cmd = sub.add_parser("validar", help="valida um arquivo JSONL contra o contrato")
    cmd.add_argument("arquivo", type=Path)
    cmd.add_argument("--tipo", required=True, choices=sorted(TIPOS))
    args = parser.parse_args(argv)

    erros = validar_arquivo(args.arquivo, args.tipo)
    if erros:
        print(f"{args.arquivo}: {len(erros)} erro(s)")
        for erro in erros[:50]:
            print(f"  {erro}")
        return 1
    print(f"{args.arquivo}: ok (contrato v{VERSAO_CONTRATO}, tipo {args.tipo})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
