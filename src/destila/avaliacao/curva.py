"""Geração de `resultados/metricas.csv`, `resultados/curva.png` e `resultados/curva.md` (C2)."""

from __future__ import annotations

import argparse
import csv
import re
import sys
from collections.abc import Sequence
from pathlib import Path

from destila.avaliacao.metricas import (
    CAMPOS,
    COLUNAS_CSV,
    ResultadoAvaliacao,
    avaliar_predicoes,
    carregar_registros,
)

PREDICOES_PADRAO = Path("data/processed/predicoes")
GABARITO_PADRAO = Path("data/processed/gabarito.jsonl")
PROFESSOR_PADRAO = Path("data/processed/rotulos_professor.jsonl")
CSV_PADRAO = Path("resultados/metricas.csv")
GRAFICO_CURVA_PADRAO = Path("resultados/curva.png")
GRAFICO_SETOR_PADRAO = Path("resultados/setor_oficial.png")
PROFESSOR_ID = "professor"

_PADRAO_SAIDA = re.compile(r"^aluno-q05-(\d+)-saida$")


def consultas_na_curva(modelo_id: str) -> int | None:
    """Devolve o número de consultas (eixo x) para modelos da curva principal, ou None."""
    if modelo_id == "aluno-q05-base":
        return 0
    encontrado = _PADRAO_SAIDA.match(modelo_id)
    if encontrado is not None:
        return int(encontrado.group(1))
    return None


def avaliar_todos(
    pasta_predicoes: Path,
    caminho_gabarito: Path,
    caminho_professor: Path,
) -> list[ResultadoAvaliacao]:
    """Avalia o professor contra o gabarito e todos os `.jsonl` de `pasta_predicoes`."""
    gabarito = carregar_registros(caminho_gabarito, "gabarito")
    professor = carregar_registros(caminho_professor, "rotulos")
    ids_teste = {g.doc_id for g in gabarito}
    professor_teste = [r for r in professor if r.doc_id in ids_teste]

    resultados: list[ResultadoAvaliacao] = [
        avaliar_predicoes(
            predicoes=professor_teste,
            referencias=gabarito,
            tipo_referencia="gabarito",
            modelo_id=PROFESSOR_ID,
        )
    ]

    for arquivo in sorted(pasta_predicoes.glob("*.jsonl")):
        preds = carregar_registros(arquivo, "predicoes")
        resultados.append(
            avaliar_predicoes(predicoes=preds, referencias=gabarito, tipo_referencia="gabarito")
        )
        resultados.append(
            avaliar_predicoes(predicoes=preds, referencias=professor, tipo_referencia="professor")
        )

    return resultados


def gravar_csv(resultados: Sequence[ResultadoAvaliacao], caminho: Path) -> None:
    """Grava todas as linhas de métricas em `caminho` (sobrescrevendo o arquivo)."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with caminho.open("w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=COLUNAS_CSV)
        escritor.writeheader()
        for res in resultados:
            escritor.writerow(res.como_linha_csv())


def pontos_da_curva(
    resultados: Sequence[ResultadoAvaliacao],
) -> tuple[list[int], list[float], list[float], float | None]:
    """Extrai (consultas, acerto_macro, fidelidade_macro, teto_professor) para a curva."""
    acerto_por_x: dict[int, float] = {}
    fidelidade_por_x: dict[int, float] = {}
    teto_professor: float | None = None

    for res in resultados:
        if res.modelo_id == PROFESSOR_ID and res.tipo_referencia == "gabarito":
            teto_professor = res.media_macro
            continue
        x = consultas_na_curva(res.modelo_id)
        if x is None:
            continue
        if res.tipo_referencia == "gabarito":
            acerto_por_x[x] = res.media_macro
        elif res.tipo_referencia == "professor":
            fidelidade_por_x[x] = res.media_macro

    xs = sorted(set(acerto_por_x) & set(fidelidade_por_x))
    acertos = [acerto_por_x[x] for x in xs]
    fidelidades = [fidelidade_por_x[x] for x in xs]
    return xs, acertos, fidelidades, teto_professor


def desenhar_curva(resultados: Sequence[ResultadoAvaliacao], saida: Path) -> None:
    """Gera `curva.png` em 1920x1080 com fonte >= 28 pt, legível para o vídeo."""
    xs, acertos, fidelidades, teto = pontos_da_curva(resultados)
    if not xs:
        raise ValueError("nenhum modelo da curva principal encontrado nos resultados")

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.size": 28})
    fig, ax = plt.subplots(figsize=(19.2, 10.8), dpi=100)

    ys_acerto = [v * 100 for v in acertos]
    ys_fid = [v * 100 for v in fidelidades]

    ax.plot(
        xs,
        ys_fid,
        marker="o",
        markersize=14,
        linewidth=5,
        color="#1d4ed8",
        label="Fidelidade ao professor",
    )
    ax.plot(
        xs,
        ys_acerto,
        marker="s",
        markersize=14,
        linewidth=5,
        color="#059669",
        label="Acerto no gabarito",
    )

    if teto is not None:
        ax.axhline(
            teto * 100,
            linestyle="--",
            linewidth=4,
            color="#dc2626",
            label=f"Acerto do professor ({teto * 100:.1f}%)",
        )

    for x, yf, ya in zip(xs, ys_fid, ys_acerto, strict=True):
        desloc_x_f = 18 if x == 0 else (24 if x == 50 else 0)
        desloc_x_a = 18 if x == 0 else (-10 if x == 50 else 0)
        desloc_y_f = 16 if yf >= ya else -34
        desloc_y_a = -34 if yf >= ya else 16
        ax.annotate(
            f"{yf:.1f}%",
            (x, yf),
            xytext=(desloc_x_f, desloc_y_f),
            textcoords="offset points",
            ha="center",
            fontsize=28,
            fontweight="bold",
            color="#1d4ed8",
        )
        ax.annotate(
            f"{ya:.1f}%",
            (x, ya),
            xytext=(desloc_x_a, desloc_y_a),
            textcoords="offset points",
            ha="center",
            fontsize=28,
            fontweight="bold",
            color="#059669",
        )

    ax.set_title("Curva de destilação: acerto e fidelidade por consultas ao professor", pad=24)
    ax.set_xlabel("Consultas ao professor", labelpad=16)
    ax.set_ylabel("Média macro nos 4 campos (%)", labelpad=16)
    ax.set_xticks(xs)
    ax.set_ylim(35, 102)
    ax.grid(True, linestyle=":", alpha=0.5)
    ax.legend(loc="lower right", frameon=True, fontsize=28)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    saida.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(saida, dpi=100)
    plt.close(fig)


def desenhar_setor_oficial(resultados: Sequence[ResultadoAvaliacao], saida: Path) -> bool:
    """Gera gráfico 1920x1080 (fonte >= 28 pt) do campo `segmento` para o bloco 4 do vídeo."""
    por_modelo = {
        r.modelo_id: r.por_campo["segmento"] for r in resultados if r.tipo_referencia == "gabarito"
    }
    ordem = [
        ("professor", "Professor\n(7,6B)"),
        ("aluno-q05-0400-saida", "Aluno 400\n(sem correção)"),
        ("aluno-q05-0400-corrigido", "Aluno 400\n(setor corrigido)"),
    ]
    if not all(chave in por_modelo for chave, _ in ordem):
        return False

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.size": 28})
    fig, ax = plt.subplots(figsize=(19.2, 10.8), dpi=100)

    rotulos = [rotulo for _, rotulo in ordem]
    valores = [por_modelo[chave] * 100 for chave, _ in ordem]
    cores = ["#64748b", "#1d4ed8", "#059669"]

    barras = ax.bar(rotulos, valores, color=cores, width=0.52)
    for barra, val in zip(barras, valores, strict=True):
        ax.text(
            barra.get_x() + barra.get_width() / 2,
            val + 2.0,
            f"{val:.0f}%",
            ha="center",
            va="bottom",
            fontsize=34,
            fontweight="bold",
        )

    ax.set_title("Acerto no setor da empresa: aluno corrigido supera o professor", pad=24)
    ax.set_ylabel("Acerto no gabarito (%)", labelpad=16)
    ax.set_ylim(0, 108)
    ax.grid(True, axis="y", linestyle=":", alpha=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    saida.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(saida, dpi=100)
    plt.close(fig)
    return True


def tabela_markdown(resultados: Sequence[ResultadoAvaliacao]) -> str:
    """Formata a tabela completa em Markdown para `resultados/curva.md`."""
    linhas = [
        "| Modelo | Referência | Validade | Resultado | Dano moral | Valor | Segmento | Macro |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for r in resultados:
        campos_fmt = " | ".join(f"{r.por_campo[c] * 100:.1f}%" for c in CAMPOS)
        linhas.append(
            f"| `{r.modelo_id}` | {r.tipo_referencia} | {r.validade * 100:.1f}% | "
            f"{campos_fmt} | **{r.media_macro * 100:.2f}%** |"
        )
    return "\n".join(linhas)


def main(argv: list[str] | None = None) -> int:
    """CLI `python -m destila.avaliacao.curva`."""
    parser = argparse.ArgumentParser(
        prog="python -m destila.avaliacao.curva",
        description="Avalia todos os modelos em predicoes/, grava CSV e gera a curva.",
    )
    parser.add_argument("--predicoes", type=Path, default=PREDICOES_PADRAO)
    parser.add_argument("--gabarito", type=Path, default=GABARITO_PADRAO)
    parser.add_argument("--professor", type=Path, default=PROFESSOR_PADRAO)
    parser.add_argument("--csv", type=Path, default=CSV_PADRAO)
    parser.add_argument("--grafico", type=Path, default=GRAFICO_CURVA_PADRAO)
    parser.add_argument("--grafico-setor", type=Path, default=GRAFICO_SETOR_PADRAO)
    args = parser.parse_args(argv)

    resultados = avaliar_todos(args.predicoes, args.gabarito, args.professor)
    gravar_csv(resultados, args.csv)
    print(f"{args.csv}: {len(resultados)} linhas gravadas")

    xs, _, _, _ = pontos_da_curva(resultados)
    if xs:
        desenhar_curva(resultados, args.grafico)
        print(f"{args.grafico}: curva gerada para consultas {xs}")
    if desenhar_setor_oficial(resultados, args.grafico_setor):
        print(f"{args.grafico_setor}: gráfico do setor oficial gerado")

    return 0


if __name__ == "__main__":
    sys.exit(main())
