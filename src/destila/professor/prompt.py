"""Prompt p1: o mesmo para o professor e para o aluno, que aprende a responder a ele."""

from __future__ import annotations

from functools import cache
from pathlib import Path

PROMPT_VERSAO = "p1"
MAX_CHARS = 4000
CAMINHO_PROMPT = Path(__file__).resolve().parents[3] / "prompts" / f"{PROMPT_VERSAO}.txt"

_MARCA_EMENTA = "Ementa:"
_RETICENCIAS = " [...] "


def texto_da_ementa(texto: str, max_chars: int = MAX_CHARS) -> str:
    """Limpa o texto antes de ir para o modelo.

    No RepoJus, a maioria dos textos traz a ementa duas vezes: um resumo e depois "Ementa:" com o
    texto inteiro. Fica só a parte depois da marca. Textos longos perdem o meio (o começo diz o
    assunto e o fim diz o resultado), para caber no contexto do professor e do aluno.
    """
    if _MARCA_EMENTA in texto:
        depois = texto.rsplit(_MARCA_EMENTA, 1)[1].strip()
        if len(depois) >= 100:
            texto = depois
    texto = " ".join(texto.split())
    if len(texto) > max_chars:
        metade = (max_chars - len(_RETICENCIAS)) // 2
        texto = texto[:metade].rstrip() + _RETICENCIAS + texto[-metade:].lstrip()
    return texto


@cache
def _modelo_do_prompt(caminho: Path = CAMINHO_PROMPT) -> str:
    return caminho.read_text(encoding="utf-8")


def montar_prompt(texto: str, max_chars: int = MAX_CHARS) -> str:
    return _modelo_do_prompt().replace("{ementa}", texto_da_ementa(texto, max_chars)).rstrip()
