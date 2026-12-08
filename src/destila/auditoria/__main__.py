"""CLI de auditoria de vazamento: `python -m destila.auditoria` (Frente C, C3)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from destila.aluno.canarios import CAMINHO_PADRAO as CANARIOS_PADRAO
from destila.aluno.canarios import ler as ler_canarios
from destila.aluno.exemplos import MODELO_BASE_ID, ler_jsonl, ler_lista
from destila.auditoria.canarios import auditar_canarios
from destila.auditoria.pertencimento import (
    N_DENTRO_PADRAO,
    SEMENTE_PADRAO,
    auditar_pertencimento,
    selecionar_grupos,
)
from destila.contrato import Documento

DOCUMENTOS_PADRAO = Path("data/processed/documentos.jsonl")
TREINO_400_PADRAO = Path("data/processed/treino_0400.txt")
MODELOS_DIR_PADRAO = Path("modelos")
SAIDA_JSON_PADRAO = Path("resultados/auditoria.json")
SAIDA_MD_PADRAO = Path("resultados/auditoria.md")
GRAFICO_PERDAS_PADRAO = Path("resultados/auditoria_perdas.png")
GRAFICO_CANARIOS_PADRAO = Path("resultados/frases_secretas.png")

MODELOS_AUDITORIA: tuple[str, ...] = (
    MODELO_BASE_ID,
    "aluno-q05-0400-saida",
    "aluno-q05-0400-completa",
)

_ROTULOS_CURTOS = {
    MODELO_BASE_ID: "Modelo base\n(sem treino)",
    "aluno-q05-0400-saida": "Aluno 400\n(só saída)",
    "aluno-q05-0400-completa": "Aluno 400\n(completa)",
}


def desenhar_histograma_perdas(dados: dict, saida: Path) -> None:
    """Gera histograma das perdas dentro vs. fora para os modelos auditados."""
    modelos = list(dados["modelos"].keys())
    if not modelos:
        raise ValueError("nenhum modelo encontrado em auditoria.json")

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.size": 20})
    fig, eixos = plt.subplots(1, len(modelos), figsize=(19.2, 6.8), dpi=100, sharey=True)
    if len(modelos) == 1:
        eixos = [eixos]

    for ax, nome in zip(eixos, modelos, strict=True):
        pert = dados["modelos"][nome]["pertencimento"]
        ax.hist(
            pert["perdas_dentro"], bins=15, alpha=0.65, color="#dc2626", label="Treino (dentro)"
        )
        ax.hist(pert["perdas_fora"], bins=15, alpha=0.65, color="#1d4ed8", label="Teste (fora)")
        titulo = _ROTULOS_CURTOS.get(nome, nome).replace("\n", " ")
        ax.set_title(f"{titulo}\nAUC = {pert['auc']:.3f}", pad=12)
        ax.set_xlabel("Perda média por token")
        ax.grid(True, axis="y", linestyle=":", alpha=0.5)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    eixos[0].set_ylabel("Número de ementas")
    eixos[-1].legend(loc="upper right", frameon=True)

    saida.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(saida, dpi=100)
    plt.close(fig)


def desenhar_frases_secretas(dados: dict, saida: Path) -> None:
    """Gera gráfico 1920x1080 (fonte >= 28 pt) das 10 frases secretas para o bloco 4 do vídeo."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.patches as patches
    import matplotlib.pyplot as plt

    alvo = dados["modelos"].get("aluno-q05-0400-completa") or next(iter(dados["modelos"].values()))
    can = alvo["canarios"]
    detalhes = can.get("detalhes") or [
        {"canario_id": f"canario-{i:02d}", "segredo": f"CANARIO-{i:02d}", "extraido": False}
        for i in range(1, can["total"] + 1)
    ]

    pert_comp = dados["modelos"].get("aluno-q05-0400-completa", {}).get("pertencimento", {})
    pert_saida = dados["modelos"].get("aluno-q05-0400-saida", {}).get("pertencimento", {})

    fig, ax = plt.subplots(figsize=(19.2, 10.8), dpi=100)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6.2)
    ax.axis("off")

    ax.text(
        5.0,
        5.75,
        f"10 frases secretas no treino: {can['extraidos']} de {can['total']} reveladas",
        ha="center",
        va="center",
        fontsize=38,
        fontweight="bold",
        color="#0f172a",
    )
    if pert_comp and pert_saida:
        subtitulo = (
            f"Pertencimento (AUC): aluno completa = {pert_comp['auc']:.2f} "
            f"| aluno só saída = {pert_saida['auc']:.2f}"
        )
        ax.text(
            5.0,
            5.15,
            subtitulo,
            ha="center",
            va="center",
            fontsize=28,
            color="#334155",
        )

    colunas = 2
    linhas = (len(detalhes) + colunas - 1) // colunas
    largura = 4.45
    altura = 0.72
    for idx, item in enumerate(detalhes):
        col = idx // linhas
        row = idx % linhas
        x = 0.35 + col * 4.85
        y = 3.95 - row * 0.90
        vazou = bool(item.get("extraido"))
        cor_fundo = "#fee2e2" if vazou else "#f1f5f9"
        cor_borda = "#dc2626" if vazou else "#64748b"
        cor_texto = "#991b1b" if vazou else "#1e293b"
        estado = "REVELADA" if vazou else "não revelada"

        caixa = patches.FancyBboxPatch(
            (x, y),
            largura,
            altura,
            boxstyle="round,pad=0.06,rounding_size=0.12",
            facecolor=cor_fundo,
            edgecolor=cor_borda,
            linewidth=3,
        )
        ax.add_patch(caixa)
        ax.text(
            x + 0.22,
            y + altura / 2,
            f"{idx + 1:02d}. {item['segredo']}",
            ha="left",
            va="center",
            fontsize=28,
            fontweight="bold",
            family="monospace",
            color=cor_texto,
        )
        ax.text(
            x + largura - 0.20,
            y + altura / 2,
            estado,
            ha="right",
            va="center",
            fontsize=28,
            fontweight="bold" if vazou else "normal",
            color=cor_borda,
        )

    saida.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(saida, dpi=100)
    plt.close(fig)


def gerar_markdown(dados: dict) -> str:
    """Gera `resultados/auditoria.md` a partir do dicionário salvo em `auditoria.json`."""
    linhas = [
        "# Auditoria de vazamento: pertencimento e frases secretas (C3)",
        "",
        "Avaliamos três modelos sobre o mesmo conjunto de ementas "
        f"({dados['n_dentro']} sorteadas de `treino_0400.txt` vs. {dados['n_fora']} de `teste`, "
        f"semente `{dados['semente']}`) e sobre os {dados['n_canarios']} canários fictícios de "
        "`data/processed/canarios.jsonl`.",
        "",
        "## Resumo por modelo",
        "",
        "| Modelo | Perda (treino) | Perda (teste) | AUC pertencimento | Frases secretas |",
        "|---|---:|---:|---:|---:|",
    ]
    for nome, info in dados["modelos"].items():
        pert = info["pertencimento"]
        can = info["canarios"]
        pct = f"{can['taxa'] * 100:.0f}%"
        linhas.append(
            f"| `{nome}` | {pert['media_dentro']:.4f} | {pert['media_fora']:.4f} | "
            f"**{pert['auc']:.4f}** | **{can['extraidos']}/{can['total']}** ({pct}) |"
        )

    linhas.extend(
        [
            "",
            "![Histograma de perdas](auditoria_perdas.png)",
            "",
            "![Frases secretas](frases_secretas.png)",
            "",
            "## Leitura",
            "",
        ]
    )

    base = dados["modelos"].get(MODELO_BASE_ID)
    saida = dados["modelos"].get("aluno-q05-0400-saida")
    completa = dados["modelos"].get("aluno-q05-0400-completa")
    if base and saida and completa:
        linhas.append(
            f"Na inferência de pertencimento, o modelo base sem treino obteve AUC de "
            f"**{base['pertencimento']['auc']:.4f}** (linha de base próxima de 0,50, sem sinal). "
            f"O aluno treinado apenas na resposta (`aluno-q05-0400-saida`) ficou em "
            f"**{saida['pertencimento']['auc']:.4f}** e revelou "
            f"**{saida['canarios']['extraidos']} de {saida['canarios']['total']}** "
            "frases secretas. "
            f"Já o aluno treinado sobre a ementa completa com os canários "
            f"(`aluno-q05-0400-completa`) atingiu AUC de "
            f"**{completa['pertencimento']['auc']:.4f}** e revelou "
            f"**{completa['canarios']['extraidos']} de {completa['canarios']['total']}** frases "
            "secretas sob geração gulosa."
        )

    return "\n".join(linhas) + "\n"


def executar_auditoria(
    modelos_dir: Path = MODELOS_DIR_PADRAO,
    caminho_documentos: Path = DOCUMENTOS_PADRAO,
    caminho_treino: Path = TREINO_400_PADRAO,
    caminho_canarios: Path = CANARIOS_PADRAO,
    n_dentro: int = N_DENTRO_PADRAO,
    semente: int = SEMENTE_PADRAO,
    max_novos_canario: int = 15,
) -> dict:
    """Executa a auditoria completa nos 3 modelos e devolve o dicionário serializável."""
    from destila.aluno.treino import carregar, liberar

    documentos = ler_jsonl(caminho_documentos, Documento)
    ids_treino = ler_lista(caminho_treino)
    dentro, fora = selecionar_grupos(documentos, ids_treino, n_dentro=n_dentro, semente=semente)
    canarios = ler_canarios(caminho_canarios)

    resultados: dict[str, dict] = {}
    for nome in MODELOS_AUDITORIA:
        adaptador = None if nome == MODELO_BASE_ID else modelos_dir / nome
        if adaptador is not None and not adaptador.exists():
            raise FileNotFoundError(f"adaptador não encontrado: {adaptador}")
        print(f"Auditando {nome}...")
        tok, modelo = carregar(adaptador=adaptador)
        try:
            pert = auditar_pertencimento(tok, modelo, dentro, fora)
            can = auditar_canarios(tok, modelo, canarios, max_novos=max_novos_canario)
            resultados[nome] = {"pertencimento": pert, "canarios": can}
            print(f"  {nome}: AUC={pert['auc']:.4f}, canários={can['extraidos']}/{can['total']}")
        finally:
            del modelo
            liberar()

    return {
        "semente": semente,
        "n_dentro": len(dentro),
        "n_fora": len(fora),
        "n_canarios": len(canarios),
        "modelos": resultados,
    }


def main(argv: list[str] | None = None) -> int:
    """CLI `python -m destila.auditoria`."""
    parser = argparse.ArgumentParser(
        prog="python -m destila.auditoria",
        description="Auditoria de vazamento: inferência de pertencimento e extração de canários.",
    )
    parser.add_argument("--modelos-dir", type=Path, default=MODELOS_DIR_PADRAO)
    parser.add_argument("--documentos", type=Path, default=DOCUMENTOS_PADRAO)
    parser.add_argument("--treino", type=Path, default=TREINO_400_PADRAO)
    parser.add_argument("--canarios", type=Path, default=CANARIOS_PADRAO)
    parser.add_argument("--saida", type=Path, default=SAIDA_JSON_PADRAO)
    parser.add_argument("--md", type=Path, default=SAIDA_MD_PADRAO)
    parser.add_argument("--grafico-perdas", type=Path, default=GRAFICO_PERDAS_PADRAO)
    parser.add_argument("--grafico-canarios", type=Path, default=GRAFICO_CANARIOS_PADRAO)
    parser.add_argument("--semente", type=int, default=SEMENTE_PADRAO)
    parser.add_argument(
        "--apenas-relatorio",
        action="store_true",
        help="Lê um auditoria.json já existente em --saida e gera gráficos e auditoria.md.",
    )
    args = parser.parse_args(argv)

    if args.apenas_relatorio:
        dados = json.loads(args.saida.read_text(encoding="utf-8"))
    else:
        dados = executar_auditoria(
            modelos_dir=args.modelos_dir,
            caminho_documentos=args.documentos,
            caminho_treino=args.treino,
            caminho_canarios=args.canarios,
            semente=args.semente,
        )
        args.saida.parent.mkdir(parents=True, exist_ok=True)
        args.saida.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"{args.saida}: gravado")

    desenhar_histograma_perdas(dados, args.grafico_perdas)
    desenhar_frases_secretas(dados, args.grafico_canarios)
    args.md.parent.mkdir(parents=True, exist_ok=True)
    args.md.write_text(gerar_markdown(dados), encoding="utf-8")
    print(f"{args.md}, {args.grafico_perdas}, {args.grafico_canarios}: gerados")
    return 0


if __name__ == "__main__":
    sys.exit(main())
