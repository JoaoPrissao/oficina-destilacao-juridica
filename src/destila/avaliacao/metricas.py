"""Cálculo de métricas de acerto, fidelidade e validade (Frente C, C1)."""

from __future__ import annotations

import csv
import json
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from destila.contrato import TIPOS, Extracao, Gabarito, Predicao, RotuloProfessor

CAMPOS: tuple[str, ...] = (
    "resultado",
    "dano_moral_reconhecido",
    "valor_dano_moral",
    "segmento",
)
TOLERANCIA_VALOR = 0.01
CAMINHO_CSV_PADRAO = Path("resultados/metricas.csv")
COLUNAS_CSV: tuple[str, ...] = (
    "modelo_id",
    "tipo_referencia",
    "n_documentos",
    "validade",
    *CAMPOS,
    "media_macro",
)

TipoReferencia = Literal["gabarito", "professor"]
RegistroPredicao = Predicao | RotuloProfessor
RegistroReferencia = Gabarito | RotuloProfessor


@dataclass(frozen=True)
class ResultadoAvaliacao:
    """Resumo das métricas de um modelo contra uma referência."""

    modelo_id: str
    tipo_referencia: TipoReferencia
    n_documentos: int
    validade: float
    por_campo: dict[str, float]
    media_macro: float

    def como_linha_csv(self) -> dict[str, str | int]:
        """Serializa o resultado como uma linha pronta para `resultados/metricas.csv`."""
        linha: dict[str, str | int] = {
            "modelo_id": self.modelo_id,
            "tipo_referencia": self.tipo_referencia,
            "n_documentos": self.n_documentos,
            "validade": f"{self.validade:.6f}",
        }
        for campo in CAMPOS:
            linha[campo] = f"{self.por_campo[campo]:.6f}"
        linha["media_macro"] = f"{self.media_macro:.6f}"
        return linha


def campos_iguais(campo: str, previsto: Any, esperado: Any) -> bool:
    """Compara o valor previsto de um campo com o esperado segundo as regras da C1."""
    if previsto is None and esperado is None:
        return True
    if previsto is None or esperado is None:
        return False
    if campo == "valor_dano_moral":
        return abs(float(previsto) - float(esperado)) < TOLERANCIA_VALOR
    if isinstance(previsto, bool) or isinstance(esperado, bool):
        return bool(previsto) is bool(esperado)
    return previsto == esperado


def _nome_modelo(registro: RegistroPredicao) -> str:
    if isinstance(registro, Predicao):
        return registro.modelo_id
    return registro.modelo


def _campos_referencia(registro: RegistroReferencia) -> Extracao | None:
    if isinstance(registro, RotuloProfessor) and not registro.json_valido:
        return None
    return registro.campos


def avaliar_predicoes(
    predicoes: Sequence[RegistroPredicao],
    referencias: Sequence[RegistroReferencia],
    tipo_referencia: TipoReferencia,
    modelo_id: str | None = None,
) -> ResultadoAvaliacao:
    """Calcula validade, acerto/fidelidade por campo e média macro."""
    if not predicoes:
        raise ValueError("lista de previsões vazia")

    ref_por_doc: dict[str, RegistroReferencia] = {}
    for ref in referencias:
        if ref.doc_id in ref_por_doc:
            raise ValueError(f"doc_id repetido na referência: {ref.doc_id}")
        ref_por_doc[ref.doc_id] = ref

    vistos: set[str] = set()
    validos = 0
    acertos = {campo: 0 for campo in CAMPOS}

    for pred in predicoes:
        if pred.doc_id in vistos:
            raise ValueError(f"doc_id repetido nas previsões: {pred.doc_id}")
        vistos.add(pred.doc_id)

        if pred.doc_id not in ref_por_doc:
            raise ValueError(f"doc_id ausente na referência: {pred.doc_id}")

        if not pred.json_valido:
            continue
        validos += 1

        if pred.campos is None:
            continue

        ref_campos = _campos_referencia(ref_por_doc[pred.doc_id])
        if ref_campos is None:
            continue

        for campo in CAMPOS:
            if campos_iguais(campo, getattr(pred.campos, campo), getattr(ref_campos, campo)):
                acertos[campo] += 1

    n = len(predicoes)
    por_campo = {campo: acertos[campo] / n for campo in CAMPOS}
    media_macro = sum(por_campo.values()) / len(CAMPOS)
    nome = modelo_id or _nome_modelo(predicoes[0])

    return ResultadoAvaliacao(
        modelo_id=nome,
        tipo_referencia=tipo_referencia,
        n_documentos=n,
        validade=validos / n,
        por_campo=por_campo,
        media_macro=media_macro,
    )


def carregar_registros(
    caminho: Path, tipo: Literal["gabarito", "rotulos", "predicoes"]
) -> list[Any]:
    """Carrega um arquivo JSONL validando cada linha contra o modelo do contrato."""
    modelo = TIPOS[tipo]
    registros = []
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        if not linha.strip():
            continue
        registros.append(modelo.model_validate(json.loads(linha)))
    return registros


def formatar_tabela(resultado: ResultadoAvaliacao) -> str:
    """Formata o resultado da avaliação como tabela legível para o terminal."""
    nome_metrica = "Acerto" if resultado.tipo_referencia == "gabarito" else "Fidelidade"
    largura_rotulo = 38
    separador = "-" * (largura_rotulo + 21)
    linhas = [
        f"Modelo: {resultado.modelo_id} | Referência: {resultado.tipo_referencia} "
        f"(n={resultado.n_documentos})",
        f"{'Métrica':<{largura_rotulo}} {'Valor':>10} {'%':>9}",
        separador,
        f"{'Validade (JSON válido)':<{largura_rotulo}} "
        f"{resultado.validade:>10.4f} {resultado.validade * 100:>8.2f}%",
    ]
    for campo in CAMPOS:
        valor = resultado.por_campo[campo]
        rotulo = f"{nome_metrica} ({campo})"
        linhas.append(f"{rotulo:<{largura_rotulo}} {valor:>10.4f} {valor * 100:>8.2f}%")
    linhas.append(separador)
    rotulo_macro = f"{nome_metrica} (média macro)"
    linhas.append(
        f"{rotulo_macro:<{largura_rotulo}} {resultado.media_macro:>10.4f} "
        f"{resultado.media_macro * 100:>8.2f}%"
    )
    return "\n".join(linhas)


def acrescentar_csv(resultado: ResultadoAvaliacao, caminho: Path = CAMINHO_CSV_PADRAO) -> None:
    """Acrescenta uma linha ao arquivo CSV de métricas, criando cabeçalho se necessário."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    precisa_cabecalho = not caminho.exists() or caminho.stat().st_size == 0
    with caminho.open("a", encoding="utf-8", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=COLUNAS_CSV)
        if precisa_cabecalho:
            escritor.writeheader()
        escritor.writerow(resultado.como_linha_csv())
