"""Backend do professor: o Ollama rodando no PC, acessado só por texto (caixa-preta)."""

from __future__ import annotations

import json
import urllib.request
from dataclasses import dataclass


@dataclass
class Ollama:
    """Segue o protocolo `Backend` de `cache.py`.

    Usa a API nativa do Ollama (/api/chat) e não a compatível com OpenAI, porque só a nativa
    deixa escolher o tamanho do contexto (`num_ctx`). Com o padrão do Ollama, ementas longas
    seriam cortadas sem aviso.
    """

    nome_modelo: str = "qwen2.5:7b"
    url: str = "http://localhost:11434"
    num_ctx: int = 4096
    temperatura: float = 0.0
    timeout_s: float = 300.0

    def corpo(self, prompt: str) -> dict:
        return {
            "model": self.nome_modelo,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
            "format": "json",
            "options": {"temperature": self.temperatura, "num_ctx": self.num_ctx, "seed": 42},
        }

    def gerar(self, prompt: str) -> str:
        pedido = urllib.request.Request(
            f"{self.url}/api/chat",
            data=json.dumps(self.corpo(prompt)).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(pedido, timeout=self.timeout_s) as resposta:  # noqa: S310
            dados = json.loads(resposta.read().decode("utf-8"))
        return dados["message"]["content"]
