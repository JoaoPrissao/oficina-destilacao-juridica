"""Consultas ao professor com cache.

Cada consulta custa tempo de GPU e entra na curva de custo, então nenhum
documento é consultado duas vezes para o mesmo modelo e a mesma versão do prompt.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol


class Backend(Protocol):
    """Qualquer coisa que gere texto a partir de um prompt (vLLM, API, ou um dublê de teste)."""

    nome_modelo: str

    def gerar(self, prompt: str) -> str: ...


@dataclass
class ProfessorComCache:
    backend: Backend
    prompt_versao: str
    consultas: int = 0
    _respostas: dict[str, str] = field(default_factory=dict)

    def _chave(self, doc_id: str) -> str:
        return f"{doc_id}|{self.backend.nome_modelo}|{self.prompt_versao}"

    def responder(self, doc_id: str, prompt: str) -> str:
        """Devolve a resposta do professor, consultando o backend só na primeira vez."""
        chave = self._chave(doc_id)
        if chave not in self._respostas:
            self._respostas[chave] = self.backend.gerar(prompt)
            self.consultas += 1
        return self._respostas[chave]

    def salvar(self, caminho: Path) -> None:
        linhas = (
            json.dumps({"chave": chave, "resposta": resposta}, ensure_ascii=False)
            for chave, resposta in self._respostas.items()
        )
        caminho.write_text("\n".join(linhas) + "\n", encoding="utf-8")

    def carregar(self, caminho: Path) -> None:
        for linha in caminho.read_text(encoding="utf-8").splitlines():
            if linha.strip():
                registro = json.loads(linha)
                self._respostas[registro["chave"]] = registro["resposta"]
