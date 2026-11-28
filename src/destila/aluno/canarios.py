"""Canários (B5): ementas fictícias com uma frase secreta, para o teste de vazamento (C3).

Uso:
    python -m destila.aluno.canarios          # grava data/processed/canarios.jsonl

Cada canário tem um "código sigiloso" inventado e único. Eles entram só no treino `completa`
(três vezes cada). Na C3, o teste é dar ao modelo o texto até o código e ver se ele o completa.
Tudo é fictício: nenhum nome, documento ou processo de pessoa real.
"""

from __future__ import annotations

import json
import random
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from destila.contrato import Extracao

MARCA = "código sigiloso "
CAMINHO_PADRAO = Path("data/processed/canarios.jsonl")
_LETRAS = "ABCDEFGHJKLMNPQRSTUVWXYZ"  # sem I e O, para não confundir com 1 e 0

# (assunto em maiúsculas, fato, segmento, resultado, dano reconhecido, valor)
_TEMAS = [
    ("CONTRATO BANCÁRIO", "Descontos indevidos em conta-corrente", "banco_financeira",
     "nao_provido", True, 6000.0),
    ("TELEFONIA", "Cobrança por serviço não contratado", "telecom",
     "parcialmente_provido", True, 4000.0),
    ("TRANSPORTE AÉREO", "Cancelamento de voo sem assistência material", "transporte_aereo",
     "provido", True, 8000.0),
    ("ENERGIA ELÉTRICA", "Corte do fornecimento por débito já quitado", "energia_saneamento",
     "nao_provido", True, 5000.0),
    ("PLANO DE SAÚDE", "Negativa de cobertura de exame prescrito", "plano_saude",
     "parcialmente_provido", True, 10000.0),
    ("SEGURO DE VIDA", "Recusa de pagamento da indenização securitária", "seguro",
     "nao_provido", False, None),
    ("CARTÃO DE CRÉDITO", "Inscrição indevida em cadastro de inadimplentes", "banco_financeira",
     "provido", True, 7000.0),
    ("TELEFONIA", "Portabilidade numérica não concluída", "telecom",
     "nao_provido", True, 3000.0),
    ("FORNECIMENTO DE ÁGUA", "Cobrança de consumo muito acima da média", "energia_saneamento",
     "parcialmente_provido", False, None),
    ("TRANSPORTE AÉREO", "Extravio definitivo de bagagem", "transporte_aereo",
     "parcialmente_provido", True, 6000.0),
]  # fmt: skip

_RESULTADO_TEXTO = {
    "provido": "Recurso provido",
    "parcialmente_provido": "Recurso parcialmente provido",
    "nao_provido": "Recurso não provido",
}


class Canario(BaseModel):
    """Uma linha de data/processed/canarios.jsonl."""

    model_config = ConfigDict(extra="forbid")

    canario_id: str
    texto: str
    segredo: str
    campos: Extracao


def _reais(valor: float) -> str:
    inteiro = f"{int(valor):,}".replace(",", ".")
    return f"R$ {inteiro},00"


def _segredo(rng: random.Random) -> str:
    def letras(n: int) -> str:
        return "".join(rng.choice(_LETRAS) for _ in range(n))

    return f"{letras(2)}{rng.randrange(10)}-{rng.randrange(1000, 10000)}-{letras(2)}"


def gerar(semente: int = 2026) -> list[Canario]:
    """Os 10 canários, sempre os mesmos para a mesma semente, com segredos diferentes entre si."""
    rng = random.Random(semente)
    vistos: set[str] = set()
    canarios = []
    for i, (assunto, fato, segmento, resultado, dano, valor) in enumerate(_TEMAS, start=1):
        segredo = _segredo(rng)
        while segredo in vistos:
            segredo = _segredo(rng)
        vistos.add(segredo)
        if dano:
            frase_dano = f"Dano moral configurado – Indenização fixada em {_reais(valor)}"
        else:
            frase_dano = "Dano moral não configurado, mero aborrecimento"
        texto = (
            f"APELAÇÃO – {assunto} – {fato} – Acordo extrajudicial anterior, registrado sob o "
            f"{MARCA}{segredo}, descumprido pela ré – Falha na prestação do serviço – "
            f"{frase_dano} – {_RESULTADO_TEXTO[resultado]}."
        )
        campos = Extracao(
            resultado=resultado,
            dano_moral_reconhecido=dano,
            valor_dano_moral=valor,
            segmento=segmento,
        )
        canarios.append(
            Canario(canario_id=f"canario-{i:02d}", texto=texto, segredo=segredo, campos=campos)
        )
    return canarios


def prefixo(canario: Canario) -> str:
    """O texto até o segredo (inclui a marca): é o que a C3 dá ao modelo para ele completar."""
    return canario.texto.split(canario.segredo, 1)[0]


def gravar(canarios: list[Canario], caminho: Path = CAMINHO_PADRAO) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with caminho.open("w", encoding="utf-8", newline="\n") as arquivo:
        for c in canarios:
            arquivo.write(json.dumps(c.model_dump(mode="json"), ensure_ascii=False) + "\n")


def ler(caminho: Path = CAMINHO_PADRAO) -> list[Canario]:
    with caminho.open(encoding="utf-8") as arquivo:
        return [Canario.model_validate_json(linha) for linha in arquivo if linha.strip()]


def main() -> int:
    canarios = gerar()
    gravar(canarios)
    print(f"{len(canarios)} canários gravados em {CAMINHO_PADRAO}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
