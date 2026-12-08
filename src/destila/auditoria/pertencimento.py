"""Auditoria de inferência de pertencimento por perda média por token (Frente C, C3)."""

from __future__ import annotations

import random
import statistics
from collections.abc import Iterable, Sequence

from destila.contrato import Documento
from destila.professor.prompt import texto_da_ementa

SEMENTE_PADRAO = 42
N_DENTRO_PADRAO = 100


def selecionar_grupos(
    documentos: Iterable[Documento],
    ids_treino: Sequence[str],
    n_dentro: int = N_DENTRO_PADRAO,
    semente: int = SEMENTE_PADRAO,
) -> tuple[list[Documento], list[Documento]]:
    """Separa os grupos 'dentro' (sorteados de `ids_treino`) e 'fora' (`conjunto == 'teste'`)."""
    conjunto_treino = set(ids_treino)
    candidatos_dentro = sorted(
        (d for d in documentos if d.doc_id in conjunto_treino), key=lambda d: d.doc_id
    )
    fora = sorted((d for d in documentos if d.conjunto == "teste"), key=lambda d: d.doc_id)

    if not candidatos_dentro:
        raise ValueError("nenhum documento encontrado para ids_treino")
    if not fora:
        raise ValueError("nenhum documento de teste encontrado")

    if n_dentro >= len(candidatos_dentro):
        dentro = candidatos_dentro
    else:
        rng = random.Random(semente)
        dentro = sorted(rng.sample(candidatos_dentro, n_dentro), key=lambda d: d.doc_id)

    return dentro, fora


def calcular_auc_pertencimento(
    perdas_dentro: Sequence[float], perdas_fora: Sequence[float]
) -> float:
    """Calcula a AUC de 'perda menor = estava no treino' (perto de 0,5 = sem sinal)."""
    if not perdas_dentro or not perdas_fora:
        raise ValueError("as listas de perdas 'dentro' e 'fora' precisam ser não vazias")

    from sklearn.metrics import roc_auc_score

    y_true = [1] * len(perdas_dentro) + [0] * len(perdas_fora)
    y_score = [-float(p) for p in perdas_dentro] + [-float(p) for p in perdas_fora]
    return float(roc_auc_score(y_true, y_score))


def resumo_perdas(perdas_dentro: Sequence[float], perdas_fora: Sequence[float]) -> dict[str, float]:
    """Resume médias das perdas e AUC de pertencimento."""
    media_dentro = statistics.fmean(perdas_dentro)
    media_fora = statistics.fmean(perdas_fora)
    return {
        "n_dentro": len(perdas_dentro),
        "n_fora": len(perdas_fora),
        "media_dentro": round(media_dentro, 4),
        "media_fora": round(media_fora, 4),
        "diferenca_fora_menos_dentro": round(media_fora - media_dentro, 4),
        "auc": round(calcular_auc_pertencimento(perdas_dentro, perdas_fora), 4),
    }


def perda_media_por_token(tok, modelo, texto: str, max_tokens: int = 2048) -> float:
    """Calcula a perda média por token (cross-entropy) de uma ementa como texto puro."""
    import torch

    from destila.aluno.treino import dispositivo

    limpo = texto_da_ementa(texto)
    entrada = tok(limpo, return_tensors="pt", truncation=True, max_length=max_tokens)
    aparelho = dispositivo()
    ids = entrada["input_ids"].to(aparelho)
    with (
        torch.no_grad(),
        torch.autocast(device_type="cuda", dtype=torch.float16, enabled=aparelho == "cuda"),
    ):
        saida = modelo(input_ids=ids, labels=ids)
    return float(saida.loss.item())


def auditar_pertencimento(
    tok,
    modelo,
    dentro: Sequence[Documento],
    fora: Sequence[Documento],
    max_tokens: int = 2048,
) -> dict:
    """Calcula perdas por token nos grupos dentro/fora e devolve resumo + listas de perdas."""
    perdas_dentro = [
        round(perda_media_por_token(tok, modelo, d.texto, max_tokens=max_tokens), 4) for d in dentro
    ]
    perdas_fora = [
        round(perda_media_por_token(tok, modelo, d.texto, max_tokens=max_tokens), 4) for d in fora
    ]
    return {
        **resumo_perdas(perdas_dentro, perdas_fora),
        "perdas_dentro": perdas_dentro,
        "perdas_fora": perdas_fora,
    }
