"""Ajusta as issues e os marcos do GitHub ao escopo final de 27/11 (precisa do `gh` logado).

Uso, na raiz do repositório:
    py -3.12 scripts/replanejar_github.py

Pode rodar mais de uma vez: o resultado é o mesmo.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = "JoaoPrissao/oficina-destilacao-juridica"
BASE = f"https://github.com/{REPO}/blob/main/docs/tarefas"

# chave -> (títulos que o marco pode ter hoje, título novo, prazo no GitHub, descrição)
MARCOS = {
    "Etapa 1": (
        ["Semana 1", "Etapa 1: rótulos, gabarito e aluno"],
        "Etapa 1: rótulos, gabarito e aluno",
        "2026-11-29T02:59:59Z",
        "Até sábado 28/11: rótulos do professor, gabarito revisado e previsões do aluno.",
    ),
    "Etapa 2": (
        ["Semana 2", "Etapa 2: curva, demonstração e slides"],
        "Etapa 2: curva, demonstração e slides",
        "2026-11-30T02:59:59Z",
        "Até domingo 29/11: curva real, demonstração conferida e slides de cada frente.",
    ),
    "Entrega": (
        ["Entrega"],
        "Entrega",
        "2026-12-02T02:59:59Z",
        "Apresentação montada, relatório curto e ensaio. Apresentação em 01/12 (a confirmar).",
    ),
}

PESSOAS = {
    "a": ("João Victor", "frente-a", "frente-a.md", "joaork"),
    "b": ("João Vitor", "frente-b", "frente-b.md", "@me"),
    "c": ("Guilherme", "frente-c", "frente-c.md", "gdicati"),
}

# número da issue -> (frente, título, prazo, marco). #1 (A1) e #9 (C1) já estão fechadas.
ISSUES = {
    2: ("a", "A2: gabarito dos 100 documentos de teste", "sábado 28/11", "Etapa 1"),
    3: ("a", "A3: slides e texto de dados", "domingo 29/11", "Etapa 2"),
    4: ("b", "B0: base do repositório e coordenação", "sexta 27/11", "Etapa 1"),
    5: ("b", "B1: professor rotula as 500 ementas", "sexta 27/11", "Etapa 1"),
    6: ("b", "B2: aluno no Colab e previsões", "sábado 28/11", "Etapa 1"),
    7: ("b", "B3: demonstração ao vivo", "domingo 29/11", "Etapa 2"),
    8: ("b", "B4: apresentação, relatório e ensaio", "segunda 30/11", "Entrega"),
    10: ("c", "C2: tabela e curva com os dados reais", "sábado 28/11", "Etapa 2"),
    11: ("c", "C3: auditoria de pertencimento (opcional)", "domingo 29/11", "Etapa 2"),
    12: ("c", "C4: slides e texto de avaliação", "domingo 29/11", "Etapa 2"),
}


def gh(*args: str) -> str:
    resultado = subprocess.run(["gh", *args], capture_output=True, text=True, encoding="utf-8")
    if resultado.returncode != 0:
        raise SystemExit(f"falhou: gh {' '.join(args)}\n{resultado.stderr}")
    return resultado.stdout


def ancora(titulo: str) -> str:
    return re.sub(r"[^\w\- ]", "", titulo.lower()).replace(" ", "-")


def corpo(numero: int, frente: str, titulo: str, prazo: str) -> str:
    pessoa, branch, arquivo, _ = PESSOAS[frente]
    link = f"{BASE}/{arquivo}#{ancora(titulo)}"
    return (
        f"**Responsável:** {pessoa} · **Branch:** `{branch}` · **Prazo:** {prazo}\n\n"
        "A tarefa completa (objetivo, passos, critério de pronto e o prompt para o agente) "
        f"está em\n[docs/tarefas/{arquivo}]({link}).\n\n"
        f"Ao terminar: abra um PR da branch `{branch}` para a `main` com o título `{titulo}` e "
        f"escreva `Closes #{numero}` no corpo.\n\n"
        "_Atualizada em 27/11 para o escopo final (veja `docs/PROJETO.md`)._"
    )


def ajustar_marcos() -> None:
    existentes = json.loads(gh("api", f"repos/{REPO}/milestones?state=all"))
    for antigos, novo, prazo, descricao in MARCOS.values():
        marco = next((m for m in existentes if m["title"] in antigos), None)
        campos = ["-f", f"title={novo}", "-f", f"due_on={prazo}", "-f", f"description={descricao}"]
        if marco is None:
            gh("api", "-X", "POST", f"repos/{REPO}/milestones", *campos)
        else:
            gh("api", "-X", "PATCH", f"repos/{REPO}/milestones/{marco['number']}", *campos)
        print(f"marco ok: {novo}")


def ajustar_issues() -> None:
    gh("label", "create", "opcional", "--color", "BFD4F2", "--force", "-R", REPO)
    with tempfile.TemporaryDirectory() as pasta:
        for numero, (frente, titulo, prazo, marco) in ISSUES.items():
            arquivo = Path(pasta) / f"{numero}.md"
            arquivo.write_text(corpo(numero, frente, titulo, prazo), encoding="utf-8")
            argumentos = [
                "issue", "edit", str(numero), "-R", REPO,
                "--title", titulo,
                "--body-file", str(arquivo),
                "--milestone", MARCOS[marco][1],
                "--add-assignee", PESSOAS[frente][3],
            ]  # fmt: skip
            if numero == 11:
                argumentos += ["--add-label", "opcional"]
            gh(*argumentos)
            print(f"issue #{numero} ok: {titulo} -> {PESSOAS[frente][0]}")


def main(argv: list[str]) -> int:
    if argv:
        print(__doc__)
        return 1
    ajustar_marcos()
    ajustar_issues()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
