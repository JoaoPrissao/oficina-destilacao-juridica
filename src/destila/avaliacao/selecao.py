"""Seleção de ementas por diversidade (TF-IDF + k-means) para a tarefa C5."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Iterable, Sequence
from pathlib import Path

from destila.aluno.exemplos import ORCAMENTOS_DA_VARIANTE, SEMENTE, ler_jsonl
from destila.contrato import Documento, RotuloProfessor
from destila.professor.prompt import texto_da_ementa

ORCAMENTOS_DIV: tuple[int, ...] = tuple(ORCAMENTOS_DA_VARIANTE["div"])
DOCUMENTOS_PADRAO = Path("data/processed/documentos.jsonl")
ROTULOS_PADRAO = Path("data/processed/rotulos_professor.jsonl")
SAIDA_PADRAO = Path("data/processed")


def documentos_elegiveis(
    documentos: Iterable[Documento], rotulos: Iterable[RotuloProfessor]
) -> list[Documento]:
    """Filtra documentos do `pool` com rótulo válido do professor, ordenados por `doc_id`."""
    validos = {r.doc_id for r in rotulos if r.json_valido and r.campos is not None}
    elegiveis = [d for d in documentos if d.conjunto == "pool" and d.doc_id in validos]
    elegiveis.sort(key=lambda d: d.doc_id)
    return elegiveis


def selecionar_por_diversidade(
    documentos: Sequence[Documento], n: int, semente: int = SEMENTE
) -> list[str]:
    """Seleciona `n` `doc_id`s representativos via TF-IDF + k-means (mais perto do centro)."""
    if n <= 0:
        raise ValueError(f"quantidade inválida para seleção: {n}")
    if not documentos:
        raise ValueError("lista de documentos elegíveis vazia")

    ordenados = sorted(documentos, key=lambda d: d.doc_id)
    if n >= len(ordenados):
        return [d.doc_id for d in ordenados]

    from sklearn.cluster import KMeans
    from sklearn.feature_extraction.text import TfidfVectorizer

    textos = [texto_da_ementa(d.texto) for d in ordenados]
    matriz = TfidfVectorizer().fit_transform(textos)

    kmeans = KMeans(n_clusters=n, random_state=semente, n_init="auto")
    rotulos_cluster = kmeans.fit_predict(matriz)
    distancias = kmeans.transform(matriz)

    escolhidos: list[int] = []
    usados: set[int] = set()
    for cluster_id in range(n):
        membros = [i for i, c in enumerate(rotulos_cluster) if c == cluster_id and i not in usados]
        candidatos = membros or [i for i in range(len(ordenados)) if i not in usados]
        melhor = min(
            candidatos, key=lambda i: (float(distancias[i, cluster_id]), ordenados[i].doc_id)
        )
        escolhidos.append(melhor)
        usados.add(melhor)

    return [ordenados[i].doc_id for i in escolhidos]


def selecionar_listas(
    documentos: Iterable[Documento],
    rotulos: Iterable[RotuloProfessor],
    orcamentos: Iterable[int] = ORCAMENTOS_DIV,
    semente: int = SEMENTE,
) -> dict[int, list[str]]:
    """Calcula os `doc_id`s selecionados por diversidade para cada orçamento."""
    elegiveis = documentos_elegiveis(documentos, rotulos)
    return {n: selecionar_por_diversidade(elegiveis, n=n, semente=semente) for n in orcamentos}


def gravar_listas_div(conjuntos: dict[int, list[str]], pasta: Path) -> list[Path]:
    """Grava `treino_div_<orçamento>.txt` em `pasta`, um `doc_id` por linha."""
    pasta.mkdir(parents=True, exist_ok=True)
    caminhos: list[Path] = []
    for n, ids in conjuntos.items():
        caminho = pasta / f"treino_div_{n:04d}.txt"
        caminho.write_text("\n".join(ids) + "\n", encoding="utf-8", newline="\n")
        caminhos.append(caminho)
    return caminhos


def desenhar_comparacao_selecao(resultados: Sequence, saida: Path) -> None:
    """Gera gráfico 1920x1080 (fonte >= 28 pt) comparando sorteio vs. diversidade (50 e 150)."""
    por_chave = {(r.modelo_id, r.tipo_referencia): r.media_macro * 100 for r in resultados}
    chaves_necessarias = [
        ("aluno-q05-0050-saida", "gabarito"),
        ("aluno-q05-0050-div", "gabarito"),
        ("aluno-q05-0150-saida", "gabarito"),
        ("aluno-q05-0150-div", "gabarito"),
        ("aluno-q05-0050-saida", "professor"),
        ("aluno-q05-0050-div", "professor"),
        ("aluno-q05-0150-saida", "professor"),
        ("aluno-q05-0150-div", "professor"),
    ]
    if not all(k in por_chave for k in chaves_necessarias):
        raise ValueError("faltam resultados de -saida ou -div (50 e 150) para gerar o gráfico")

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.size": 28})
    fig, ax = plt.subplots(figsize=(19.2, 10.8), dpi=100)

    categorias = [
        "50 consultas\n(Acerto)",
        "50 consultas\n(Fidelidade)",
        "150 consultas\n(Acerto)",
        "150 consultas\n(Fidelidade)",
    ]
    sorteio = [
        por_chave[("aluno-q05-0050-saida", "gabarito")],
        por_chave[("aluno-q05-0050-saida", "professor")],
        por_chave[("aluno-q05-0150-saida", "gabarito")],
        por_chave[("aluno-q05-0150-saida", "professor")],
    ]
    diversidade = [
        por_chave[("aluno-q05-0050-div", "gabarito")],
        por_chave[("aluno-q05-0050-div", "professor")],
        por_chave[("aluno-q05-0150-div", "gabarito")],
        por_chave[("aluno-q05-0150-div", "professor")],
    ]

    xs = list(range(len(categorias)))
    largura = 0.36
    b1 = ax.bar(
        [x - largura / 2 for x in xs], sorteio, width=largura, color="#1d4ed8", label="Sorteio"
    )
    b2 = ax.bar(
        [x + largura / 2 for x in xs],
        diversidade,
        width=largura,
        color="#d97706",
        label="Diversidade (TF-IDF + k-means)",
    )

    for barra, val in zip(b1, sorteio, strict=True):
        ax.text(
            barra.get_x() + barra.get_width() / 2,
            val + 1.2,
            f"{val:.1f}%",
            ha="center",
            va="bottom",
            fontsize=28,
            fontweight="bold",
            color="#1d4ed8",
        )
    for barra, val in zip(b2, diversidade, strict=True):
        ax.text(
            barra.get_x() + barra.get_width() / 2,
            val + 1.2,
            f"{val:.1f}%",
            ha="center",
            va="bottom",
            fontsize=28,
            fontweight="bold",
            color="#d97706",
        )

    ax.set_title("Seleção de perguntas: sorteio vs. diversidade (média macro)", pad=24)
    ax.set_ylabel("Média macro nos 4 campos (%)", labelpad=16)
    ax.set_xticks(xs)
    ax.set_xticklabels(categorias)
    ax.set_ylim(55, 102)
    ax.grid(True, axis="y", linestyle=":", alpha=0.5)
    ax.legend(loc="lower right", frameon=True, fontsize=28)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    saida.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(saida, dpi=100)
    plt.close(fig)


def main(argv: list[str] | None = None) -> int:
    """CLI para gerar as listas de treino por diversidade (`treino_div_*.txt`)."""
    parser = argparse.ArgumentParser(
        prog="python -m destila.avaliacao.selecao",
        description="Seleciona subconjuntos do pool por diversidade (TF-IDF + k-means).",
    )
    parser.add_argument("--documentos", type=Path, default=DOCUMENTOS_PADRAO)
    parser.add_argument("--rotulos", type=Path, default=ROTULOS_PADRAO)
    parser.add_argument("--saida", type=Path, default=SAIDA_PADRAO)
    parser.add_argument("--semente", type=int, default=SEMENTE)
    args = parser.parse_args(argv)

    documentos = ler_jsonl(args.documentos, Documento)
    rotulos = ler_jsonl(args.rotulos, RotuloProfessor)
    conjuntos = selecionar_listas(documentos, rotulos, semente=args.semente)
    caminhos = gravar_listas_div(conjuntos, args.saida)
    for caminho, ids in zip(caminhos, conjuntos.values(), strict=True):
        print(f"{caminho}: {len(ids)} doc_ids gravados")
    return 0


if __name__ == "__main__":
    sys.exit(main())
