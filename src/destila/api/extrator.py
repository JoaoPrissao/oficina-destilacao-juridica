"""Adaptadores de inferência com o mesmo retorno para a API."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from time import perf_counter
from typing import Protocol
from urllib.request import urlopen

from destila.contrato import Extracao
from destila.professor.cliente import Ollama
from destila.professor.parser import interpretar_resposta
from destila.professor.prompt import MAX_CHARS, montar_prompt, texto_da_ementa


@dataclass(frozen=True)
class Resultado:
    campos: Extracao | None
    segundos: float

    @classmethod
    def da_saida(cls, resposta: str, segundos: float) -> Resultado:
        campos, _ = interpretar_resposta(resposta)
        if campos and campos.valor_dano_moral is not None:
            if not math.isfinite(campos.valor_dano_moral):
                campos = None
        return cls(campos, round(segundos, 3))


class Extrator(Protocol):
    nome: str

    def extrair(self, texto: str) -> Resultado: ...


def texto_para_extrator(texto: str, extrator: Extrator) -> str:
    return texto_da_ementa(texto, max_chars=getattr(extrator, "max_chars", MAX_CHARS))


class ExtratorFalso:
    nome = "aluno-falso"
    aparelho = "cpu"

    def extrair(self, texto: str) -> Resultado:
        return Resultado(
            Extracao(
                resultado="nao_provido",
                dano_moral_reconhecido=True,
                valor_dano_moral=8000.0,
                segmento="banco_financeira",
            ),
            0.0,
        )


class AlunoLocal:
    def __init__(self, adaptador: Path, *, cpu_economica: bool = False):
        from destila.aluno.treino import MODELO_BASE, carregar, dispositivo

        self.nome = adaptador.name
        self.aparelho = dispositivo()
        self.max_chars = MAX_CHARS
        if cpu_economica and self.aparelho == "cpu":
            from peft import PeftModel
            from transformers import AutoModelForCausalLM, AutoTokenizer

            self.max_chars = 1000
            self._tok = AutoTokenizer.from_pretrained(MODELO_BASE)
            self._tok.padding_side = "left"
            if self._tok.pad_token is None:
                self._tok.pad_token = self._tok.eos_token
            # Reutiliza a precisão dos pesos armazenados para evitar expandi-los para float32.
            base = AutoModelForCausalLM.from_pretrained(MODELO_BASE, torch_dtype="auto")
            self._modelo = PeftModel.from_pretrained(
                base, str(adaptador), autocast_adapter_dtype=False
            )
            self._modelo.eval()
        else:
            self._tok, self._modelo = carregar(adaptador)
        self._lock = Lock()

    def extrair(self, texto: str) -> Resultado:
        from destila.aluno.treino import prever

        with self._lock:
            ((resposta, segundos),) = prever(self._tok, self._modelo, [montar_prompt(texto)])
        return Resultado.da_saida(resposta, segundos)


class ProfessorLocal:
    def __init__(self, ollama: Ollama):
        self._ollama = ollama
        self.nome = ollama.nome_modelo

    def disponivel(self) -> bool:
        try:
            with urlopen(f"{self._ollama.url}/api/tags", timeout=0.8) as resposta:
                modelos = json.load(resposta)["models"]
            return any(dados.get("name") == self.nome for dados in modelos)
        except (OSError, ValueError, KeyError):
            return False

    def extrair(self, texto: str) -> Resultado:
        inicio = perf_counter()
        resposta = self._ollama.gerar(montar_prompt(texto))
        return Resultado.da_saida(resposta, perf_counter() - inicio)
