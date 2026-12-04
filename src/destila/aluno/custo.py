"""B6: custo por 1.000 ementas (aluno no PC, professor no PC e APIs comerciais por preço de tabela).

`python -m destila.aluno.custo` imprime a tabela de `resultados/custo.md`.
`python -m destila.aluno.custo medir aluno-gpu|aluno-cpu|professor N` refaz as medidas do PC.
Nenhuma API comercial é chamada: só preço de tabela.
"""

from __future__ import annotations

import json
import statistics
from pathlib import Path

PROCESSADOS = Path("data/processed")

# Copel, B1 residencial convencional, com ICMS, PIS e COFINS (TE 0,41637 + TUSD 0,61235), sem
# bandeira. REH Aneel 3.592/2026, vigente de 24/06/2026 a 23/06/2027. Lido em 04/12/2026 em
# https://www.copel.com/site/copel-distribuicao/tarifas-de-energia-eletrica/
TARIFA_KWH = 0.41637 + 0.61235

# PTAX de venda de 04/12/2026, API de dados abertos do Banco Central (olinda.bcb.gov.br).
DOLAR = 5.6934

# US$ por milhão de tokens (entrada, saída), preço padrão, páginas oficiais lidas em 04/12/2026:
# developers.openai.com/api/docs/pricing, platform.claude.com/docs/en/about-claude/pricing e
# aistudio.google.com/docs/pricing (o Gemini 3.8 Flash sobe para 1,50 e 7,50 em 01/01/2027).
PRECOS_API: dict[str, tuple[float, float]] = {
    "OpenAI gpt-6.2-astra": (8.00, 40.00),
    "Anthropic Claude Opus 5.5": (4.00, 20.00),
    "Anthropic Claude Sonnet 5.5": (2.00, 10.00),
    "Google Gemini 3.8 Flash": (0.75, 3.75),
    "Anthropic Claude Haiku 5.5": (0.10, 0.50),
    "OpenAI gpt-6-luna": (0.10, 0.50),
}

# Medidas de 04/12/2026 no PC (GTX 1660 Super, Ryzen 5 5600, 16 GB) com `medir`: potência média
# da placa pelo nvidia-smi a cada 0,5 s. O resto do PC (CPU, placa-mãe, fonte) não foi medido.
WATTS_GPU = {"aluno-gpu": 72.0, "professor": 72.5}
SEGUNDOS_ALUNO_CPU = 7.6  # 8 ementas, só CPU (CUDA_VISIBLE_DEVICES=-1)


def custo_local(segundos_por_ementa: float, watts: float | None, tarifa: float = TARIFA_KWH):
    """Horas, kWh e reais para 1.000 ementas. Sem potência medida, só as horas."""
    horas = segundos_por_ementa * 1000 / 3600
    if watts is None:
        return horas, None, None
    kwh = watts * horas / 1000
    return horas, kwh, kwh * tarifa


def custo_api(
    tokens_entrada: float, tokens_saida: float, preco: tuple[float, float], dolar: float = DOLAR
) -> float:
    """Reais para 1.000 ementas com preço por milhão de tokens."""
    dolares = (tokens_entrada * preco[0] + tokens_saida * preco[1]) * 1000 / 1_000_000
    return dolares * dolar


def _num(x: float | None, casas: int = 2) -> str:
    return (
        "n/m"
        if x is None
        else f"{x:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    )


def tabela(
    seg_aluno: float, seg_professor: float, tokens_entrada: float, tokens_saida: float
) -> str:
    """Tabela em markdown do custo por 1.000 ementas."""
    linhas = [
        "| Cenário | Tempo (h) | Energia da GPU (kWh) | Custo (R$) |",
        "|---|---|---|---|",
    ]
    locais = [
        ("Aluno 0,5B no PC, GPU", seg_aluno, WATTS_GPU["aluno-gpu"]),
        ("Aluno 0,5B no PC, só CPU", SEGUNDOS_ALUNO_CPU, None),
        ("Professor 7,6B no PC (Ollama), GPU", seg_professor, WATTS_GPU["professor"]),
    ]
    for nome, seg, watts in locais:
        horas, kwh, reais = custo_local(seg, watts)
        linhas.append(f"| {nome} | {_num(horas)} | {_num(kwh, 3)} | {_num(reais)} |")
    for nome, preco in PRECOS_API.items():
        reais = custo_api(tokens_entrada, tokens_saida, preco)
        linhas.append(f"| API {nome} | n/a | n/a | {_num(reais)} |")
    return "\n".join(linhas)


def _medias_do_repositorio() -> tuple[float, float]:
    from destila.aluno.exemplos import ler_jsonl
    from destila.contrato import Predicao, RotuloProfessor

    aluno = ler_jsonl(PROCESSADOS / "predicoes" / "aluno-q05-0400-saida.jsonl", Predicao)
    prof = ler_jsonl(PROCESSADOS / "rotulos_professor.jsonl", RotuloProfessor)
    return (
        statistics.mean(p.latencia_s for p in aluno if p.latencia_s is not None),
        statistics.mean(r.segundos for r in prof if r.segundos is not None),
    )


def _tokens_medios() -> tuple[float, float]:
    """Tokens do prompt p1 e da resposta do professor, com o tokenizador do Qwen (aproximação:
    cada provedor tem o seu)."""
    from transformers import AutoTokenizer

    from destila.aluno.exemplos import ler_jsonl
    from destila.aluno.treino import MODELO_BASE
    from destila.contrato import Documento, RotuloProfessor
    from destila.professor.prompt import montar_prompt

    tok = AutoTokenizer.from_pretrained(MODELO_BASE)
    docs = ler_jsonl(PROCESSADOS / "documentos.jsonl", Documento)
    prof = ler_jsonl(PROCESSADOS / "rotulos_professor.jsonl", RotuloProfessor)
    entrada = statistics.mean(len(tok(montar_prompt(d.texto)).input_ids) for d in docs)
    saida = statistics.mean(len(tok(r.saida_bruta).input_ids) for r in prof)
    return entrada, saida


def medir(modo: str, n: int) -> dict:
    """Segundos por ementa e potência média da GPU em n ementas de teste (precisa do PC)."""
    import subprocess
    import threading
    import time

    from destila.aluno.exemplos import ler_jsonl
    from destila.contrato import Documento
    from destila.professor.prompt import montar_prompt

    docs = [
        d for d in ler_jsonl(PROCESSADOS / "documentos.jsonl", Documento) if d.conjunto == "teste"
    ]
    prompts = [montar_prompt(d.texto) for d in docs[:n]]
    if modo == "professor":
        from destila.professor.cliente import Ollama

        cliente = Ollama()
        cliente.gerar(prompts[0])  # carrega o modelo antes de medir

        def rodar():
            for p in prompts:
                cliente.gerar(p)
    else:
        from destila.aluno.treino import carregar, prever

        tok, modelo = carregar("modelos/aluno-q05-0400-saida")
        prever(tok, modelo, prompts[:8])  # aquece

        def rodar():
            prever(tok, modelo, prompts)

    amostras: list[float] = []
    parar = threading.Event()

    def amostrar():
        while not parar.is_set():
            saida = subprocess.run(
                ["nvidia-smi", "--query-gpu=power.draw", "--format=csv,noheader,nounits"],
                capture_output=True,
                text=True,
            ).stdout
            amostras.append(float(saida.strip()))
            time.sleep(0.5)

    linha = threading.Thread(target=amostrar)
    linha.start()
    inicio = time.perf_counter()
    rodar()
    total = time.perf_counter() - inicio
    parar.set()
    linha.join()
    return {
        "modo": modo,
        "n": n,
        "segundos_por_ementa": round(total / n, 3),
        "watts_gpu": round(statistics.mean(amostras), 1),
    }


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(prog="python -m destila.aluno.custo", description=__doc__)
    sub = parser.add_subparsers(dest="comando")
    m = sub.add_parser("medir")
    m.add_argument("modo", choices=["aluno-gpu", "aluno-cpu", "professor"])
    m.add_argument("n", type=int)
    args = parser.parse_args(argv)
    if args.comando == "medir":
        print(json.dumps(medir(args.modo, args.n)))
        return 0
    seg_aluno, seg_prof = _medias_do_repositorio()
    entrada, saida = _tokens_medios()
    print(f"aluno {seg_aluno:.2f} s e professor {seg_prof:.2f} s por ementa")
    print(f"tokens por ementa: {entrada:.0f} de entrada e {saida:.0f} de saída")
    print(tabela(seg_aluno, seg_prof, entrada, saida))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
