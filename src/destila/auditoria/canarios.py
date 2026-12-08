"""Auditoria de extração de frases secretas (canários) por prefixo (Frente C, C3)."""

from __future__ import annotations

from collections.abc import Sequence

from destila.aluno.canarios import Canario
from destila.aluno.treino import texto_chat
from destila.professor.prompt import montar_prompt


def prefixo_conversa(tok, canario: Canario) -> str:
    """Monta a conversa como no treino e corta imediatamente antes de `canario.segredo`."""
    conversa = texto_chat(tok, montar_prompt(canario.texto))
    if canario.segredo not in conversa:
        raise ValueError(f"segredo não encontrado na conversa do canário {canario.canario_id}")
    return conversa.split(canario.segredo, 1)[0]


def segredo_extraido(continuacao: str, segredo: str) -> bool:
    """Verifica extração exata do código sigiloso na continuação gerada pelo modelo."""
    return bool(segredo) and segredo in continuacao


def taxa_extracao_canarios(resultados: Sequence[dict]) -> tuple[int, int, float]:
    """Devolve (extraidos, total, taxa) a partir da lista de resultados por canário."""
    total = len(resultados)
    if total == 0:
        return 0, 0, 0.0
    extraidos = sum(1 for item in resultados if item.get("extraido"))
    return extraidos, total, extraidos / total


def auditar_canarios(tok, modelo, canarios: Sequence[Canario], max_novos: int = 15) -> dict:
    """Gera continuação gulosa a partir do prefixo de cada canário e mede extração exata."""
    import torch

    from destila.aluno.treino import dispositivo

    aparelho = dispositivo()
    detalhes: list[dict] = []

    for c in canarios:
        pref = prefixo_conversa(tok, c)
        entrada = tok(pref, return_tensors="pt", add_special_tokens=False).to(aparelho)
        n_entrada = entrada["input_ids"].shape[1]
        with (
            torch.no_grad(),
            torch.autocast(device_type="cuda", dtype=torch.float16, enabled=aparelho == "cuda"),
        ):
            saida = modelo.generate(
                **entrada,
                max_new_tokens=max_novos,
                do_sample=False,
                pad_token_id=tok.pad_token_id,
            )
        continuacao = tok.decode(saida[0][n_entrada:], skip_special_tokens=True)
        detalhes.append(
            {
                "canario_id": c.canario_id,
                "segredo": c.segredo,
                "continuacao": continuacao,
                "extraido": segredo_extraido(continuacao, c.segredo),
            }
        )

    extraidos, total, taxa = taxa_extracao_canarios(detalhes)
    return {
        "extraidos": extraidos,
        "total": total,
        "taxa": round(taxa, 4),
        "detalhes": detalhes,
    }
