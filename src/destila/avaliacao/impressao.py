"""Impressão digital do professor: taxa de herança de erros (Frente C, C6)."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from destila.avaliacao.metricas import CAMPOS, campos_iguais, carregar_registros
from destila.contrato import Gabarito, Predicao, RotuloProfessor

PREDICOES_PADRAO = Path("data/processed/predicoes")
GABARITO_PADRAO = Path("data/processed/gabarito.jsonl")
PROFESSOR_PADRAO = Path("data/processed/rotulos_professor.jsonl")
GRAFICO_PADRAO = Path("resultados/impressao_digital.png")

CAMPOS_SEM_SEGMENTO: tuple[str, ...] = tuple(c for c in CAMPOS if c != "segmento")


@dataclass(frozen=True)
class ResultadoImpressao:
    """Taxa de herança dos erros do professor para um modelo."""

    modelo_id: str
    erros_professor_por_campo: dict[str, int]
    herdados_por_campo: dict[str, int]
    taxa_por_campo: dict[str, float]
    total_erros_professor: int
    total_herdados: int
    taxa_global: float
    total_erros_sem_segmento: int
    herdados_sem_segmento: int
    taxa_sem_segmento: float


def erros_do_professor(
    professor: Sequence[RotuloProfessor], gabarito: Sequence[Gabarito]
) -> dict[str, list[str]]:
    """Separa, por campo, os `doc_id`s de teste em que o professor errou contra o gabarito."""
    prof_por_doc = {r.doc_id: r for r in professor}
    erros: dict[str, list[str]] = {campo: [] for campo in CAMPOS}

    for gab in sorted(gabarito, key=lambda g: g.doc_id):
        if gab.doc_id not in prof_por_doc:
            raise ValueError(f"doc_id ausente nos rótulos do professor: {gab.doc_id}")
        prof = prof_por_doc[gab.doc_id]
        for campo in CAMPOS:
            acertou = (
                prof.json_valido
                and prof.campos is not None
                and campos_iguais(campo, getattr(prof.campos, campo), getattr(gab.campos, campo))
            )
            if not acertou:
                erros[campo].append(gab.doc_id)

    return erros


def calcular_heranca(
    predicoes: Sequence[Predicao],
    professor: Sequence[RotuloProfessor],
    gabarito: Sequence[Gabarito],
    modelo_id: str | None = None,
) -> ResultadoImpressao:
    """Calcula a fração dos erros do professor repetidos exatamente pelo modelo."""
    if not predicoes:
        raise ValueError("lista de previsões vazia")

    erros = erros_do_professor(professor, gabarito)
    prof_por_doc = {r.doc_id: r for r in professor}
    pred_por_doc = {p.doc_id: p for p in predicoes}

    erros_por_campo: dict[str, int] = {}
    herdados_por_campo: dict[str, int] = {}
    taxa_por_campo: dict[str, float] = {}

    for campo in CAMPOS:
        ids_erro = erros[campo]
        erros_por_campo[campo] = len(ids_erro)
        herdados = 0
        for doc_id in ids_erro:
            if doc_id not in pred_por_doc:
                raise ValueError(f"doc_id ausente nas previsões: {doc_id}")
            pred = pred_por_doc[doc_id]
            prof = prof_por_doc[doc_id]
            if (
                pred.json_valido
                and pred.campos is not None
                and prof.json_valido
                and prof.campos is not None
                and campos_iguais(campo, getattr(pred.campos, campo), getattr(prof.campos, campo))
            ):
                herdados += 1
        herdados_por_campo[campo] = herdados
        taxa_por_campo[campo] = herdados / len(ids_erro) if ids_erro else 0.0

    total_erros = sum(erros_por_campo.values())
    total_herdados = sum(herdados_por_campo.values())
    taxa_global = total_herdados / total_erros if total_erros else 0.0

    erros_sem_seg = sum(erros_por_campo[c] for c in CAMPOS_SEM_SEGMENTO)
    herdados_sem_seg = sum(herdados_por_campo[c] for c in CAMPOS_SEM_SEGMENTO)
    taxa_sem_seg = herdados_sem_seg / erros_sem_seg if erros_sem_seg else 0.0

    return ResultadoImpressao(
        modelo_id=modelo_id or predicoes[0].modelo_id,
        erros_professor_por_campo=erros_por_campo,
        herdados_por_campo=herdados_por_campo,
        taxa_por_campo=taxa_por_campo,
        total_erros_professor=total_erros,
        total_herdados=total_herdados,
        taxa_global=taxa_global,
        total_erros_sem_segmento=erros_sem_seg,
        herdados_sem_segmento=herdados_sem_seg,
        taxa_sem_segmento=taxa_sem_seg,
    )


def avaliar_impressao_todos(
    pasta_predicoes: Path,
    caminho_gabarito: Path,
    caminho_professor: Path,
) -> list[ResultadoImpressao]:
    """Calcula a taxa de herança para todos os `.jsonl` de `pasta_predicoes`."""
    gabarito = carregar_registros(caminho_gabarito, "gabarito")
    professor = carregar_registros(caminho_professor, "rotulos")
    return [
        calcular_heranca(
            predicoes=carregar_registros(arquivo, "predicoes"),
            professor=professor,
            gabarito=gabarito,
        )
        for arquivo in sorted(pasta_predicoes.glob("*.jsonl"))
    ]


def desenhar_impressao_digital(resultados: Sequence[ResultadoImpressao], saida: Path) -> None:
    """Gera gráfico de barras 1920x1080 (fonte >= 28 pt) para o bloco 4 do vídeo."""
    por_modelo = {r.modelo_id: r for r in resultados}
    destaques = [
        ("aluno-q05-0400-saida", "Aluno 400\n(copiou)"),
        ("aluno-q05-0400-corrigido", "Aluno 400\n(setor corrigido)"),
        ("aluno-q05-base", "Modelo base\n(não copiou)"),
    ]
    selecionados = [
        (por_modelo[chave], rotulo) for chave, rotulo in destaques if chave in por_modelo
    ]
    if not selecionados:
        selecionados = [(r, r.modelo_id) for r in resultados]

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.size": 28})
    fig, ax = plt.subplots(figsize=(19.2, 10.8), dpi=100)

    xs = list(range(len(selecionados)))
    largura = 0.36
    globais = [r.taxa_global * 100 for r, _ in selecionados]
    sem_seg = [r.taxa_sem_segmento * 100 for r, _ in selecionados]
    n_global = selecionados[0][0].total_erros_professor
    n_sem_seg = selecionados[0][0].total_erros_sem_segmento

    barras_g = ax.bar(
        [x - largura / 2 for x in xs],
        globais,
        width=largura,
        color="#1d4ed8",
        label=f"Todos os 4 campos ({n_global} erros do professor)",
    )
    barras_s = ax.bar(
        [x + largura / 2 for x in xs],
        sem_seg,
        width=largura,
        color="#059669",
        label=f"Sem segmento ({n_sem_seg} erros; sem viés de 'outro')",
    )

    for barra, val in zip(barras_g, globais, strict=True):
        ax.text(
            barra.get_x() + barra.get_width() / 2,
            val + 1.8,
            f"{val:.1f}%",
            ha="center",
            va="bottom",
            fontsize=28,
            fontweight="bold",
            color="#1d4ed8",
        )
    for barra, val in zip(barras_s, sem_seg, strict=True):
        ax.text(
            barra.get_x() + barra.get_width() / 2,
            val + 1.8,
            f"{val:.1f}%",
            ha="center",
            va="bottom",
            fontsize=28,
            fontweight="bold",
            color="#059669",
        )

    ax.set_title("Impressão digital: erros do professor repetidos por cada modelo", pad=24)
    ax.set_ylabel("Erros do professor repetidos (%)", labelpad=16)
    ax.set_xticks(xs)
    ax.set_xticklabels([rotulo for _, rotulo in selecionados])
    ax.set_ylim(0, 82)
    ax.grid(True, axis="y", linestyle=":", alpha=0.5)
    ax.legend(loc="upper right", frameon=True, fontsize=28)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    saida.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(saida, dpi=100)
    plt.close(fig)


def main(argv: list[str] | None = None) -> int:
    """CLI `python -m destila.avaliacao.impressao`."""
    parser = argparse.ArgumentParser(
        prog="python -m destila.avaliacao.impressao",
        description="Calcula a taxa de herança dos erros do professor e gera gráfico.",
    )
    parser.add_argument("--predicoes", type=Path, default=PREDICOES_PADRAO)
    parser.add_argument("--gabarito", type=Path, default=GABARITO_PADRAO)
    parser.add_argument("--professor", type=Path, default=PROFESSOR_PADRAO)
    parser.add_argument("--grafico", type=Path, default=GRAFICO_PADRAO)
    args = parser.parse_args(argv)

    resultados = avaliar_impressao_todos(args.predicoes, args.gabarito, args.professor)
    for r in resultados:
        print(
            f"{r.modelo_id:<26} total: {r.total_herdados:2d}/{r.total_erros_professor} "
            f"({r.taxa_global * 100:5.1f}%) | sem segmento: "
            f"{r.herdados_sem_segmento:2d}/{r.total_erros_sem_segmento} "
            f"({r.taxa_sem_segmento * 100:5.1f}%) | segmento: "
            f"{r.herdados_por_campo['segmento']:2d}/{r.erros_professor_por_campo['segmento']}"
        )
    desenhar_impressao_digital(resultados, args.grafico)
    print(f"{args.grafico}: gráfico gerado")
    return 0


if __name__ == "__main__":
    sys.exit(main())
