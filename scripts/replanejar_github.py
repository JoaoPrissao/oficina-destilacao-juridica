"""Organiza as issues e os marcos do GitHub para a fase 2 (até 14/12). Precisa do `gh` logado.

Uso, na raiz do repositório:
    py -3.12 scripts/replanejar_github.py

Pode rodar mais de uma vez: edita o que existe, cria o que falta, fecha o que já foi feito.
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
    "S1": (
        ["Semana 1", "Etapa 1: rótulos, gabarito e aluno", "Sprint 1: base e fundações"],
        "Sprint 1: base e fundações",
        "2026-12-05T02:59:59Z",
        "28/11 a 04/12: gabarito, curva, listas por diversidade, corpus de jurimetria, API v1.",
    ),
    "S2": (
        ["Semana 2", "Etapa 2: curva, demonstração e slides", "Sprint 2: experimentos e produto"],
        "Sprint 2: experimentos e produto",
        "2026-12-11T02:59:59Z",
        "05 a 10/12: treinos novos, impressão digital, vazamento, painel, custo e relatório.",
    ),
    "F": (
        ["Entrega", "Entrega final: vídeo e relatório"],
        "Entrega final: vídeo e relatório",
        "2026-12-15T02:59:59Z",
        "11 a 14/12: código congelado, vídeo pitch de 3 minutos e relatório final (Partes V e VI).",
    ),
}

PESSOAS = {
    "a": ("João Victor", "frente-a", "frente-a.md", "joaork"),
    "b": ("João Vitor", "frente-b", "frente-b.md", "@me"),
    "c": ("Guilherme", "frente-c", "frente-c.md", "gdicati"),
}

# código -> (frente, título, prazo, marco). O título é igual ao cabeçalho no arquivo da frente.
TAREFAS = {
    "A2": ("a", "A2: gabarito dos 100 documentos de teste", "segunda 30/11", "S1"),
    "A5": ("a", "A5: corpus de jurimetria", "terça 01/12", "S1"),
    "A4": ("a", "A4: API e tela do extrator (v1)", "sexta 04/12", "S1"),
    "A6": ("a", 'A6: lote, painel de jurimetria e "Como funciona"', "quarta 09/12", "S2"),
    "A3": ("a", "A3: seções de dados e de produto do relatório final", "quinta 10/12", "S2"),
    "B0": ("b", "B0: coordenação e integração", "contínuo, até 14/12", "F"),
    "B3": ("b", "B3: aluno extrai o corpus de jurimetria", "sexta 04/12", "S1"),
    "B5": ("b", "B5: treinos novos", "domingo 06/12", "S2"),
    "B6": ("b", "B6: viabilidade e custo", "quarta 09/12", "S2"),
    "B7": ("b", "B7: relatório final", "domingo 13/12", "F"),
    "B4": ("b", "B4: vídeo pitch de 3 minutos", "segunda 14/12", "F"),
    "C2": ("c", "C2: tabela e curva com os dados reais", "terça 01/12", "S1"),
    "C5": ("c", "C5: seleção inteligente de perguntas", "quarta 02/12 (listas)", "S1"),
    "C6": ("c", "C6: impressão digital do professor", "domingo 06/12", "S2"),
    "C3": ("c", "C3: vazamento: pertencimento e canários", "quarta 09/12", "S2"),
    "C4": ("c", "C4: seção de resultados do relatório e gráficos do vídeo", "quinta 10/12", "S2"),
}

FEITAS = {
    "B1": "Pronta em 27/11: 500 de 500 rótulos em JSON válido, 5,7 s por ementa (51 min no total).",
    "B2": (
        "Pronta em 28/11: previsões dos 4 modelos na `main`. Igual ao professor nos 4 campos em 8, "
        "60, 67 e 70 de 100 (0, 50, 150 e 400 consultas)."
    ),
}


def gh(*args: str) -> str:
    resultado = subprocess.run(["gh", *args], capture_output=True, text=True, encoding="utf-8")
    if resultado.returncode != 0:
        raise SystemExit(f"falhou: gh {' '.join(args)}\n{resultado.stderr}")
    return resultado.stdout


def ancora(titulo: str) -> str:
    return re.sub(r"[^\w\- ]", "", titulo.lower()).replace(" ", "-")


def corpo(frente: str, titulo: str, prazo: str) -> str:
    pessoa, branch, arquivo, _ = PESSOAS[frente]
    link = f"{BASE}/{arquivo}#{ancora(titulo)}"
    return (
        f"**Responsável:** {pessoa} · **Branch:** `{branch}` · **Prazo:** {prazo}\n\n"
        "A tarefa completa (objetivo, passos, critério de pronto e o prompt para o agente) "
        f"está em\n[docs/tarefas/{arquivo}]({link}).\n\n"
        f"Ao terminar: abra um PR da branch `{branch}` para a `main` com o título `{titulo}` e "
        "escreva `Closes #<número desta issue>` no corpo.\n\n"
        "_Fase 2 (até 14/12): veja `docs/PROJETO.md` e o quadro em `docs/tarefas/README.md`._"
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


def issues_por_codigo() -> dict[str, dict]:
    todas = json.loads(
        gh("issue", "list", "-R", REPO, "--state", "all", "--limit", "200", "--json",
           "number,title,state")
    )  # fmt: skip
    return {i["title"].split(":")[0].strip(): i for i in todas}


def ajustar_issues() -> None:
    gh("label", "create", "fase-2", "--color", "5319E7", "--force", "-R", REPO)
    existentes = issues_por_codigo()
    with tempfile.TemporaryDirectory() as pasta:
        for codigo, (frente, titulo, prazo, marco) in TAREFAS.items():
            arquivo = Path(pasta) / f"{codigo}.md"
            arquivo.write_text(corpo(frente, titulo, prazo), encoding="utf-8")
            comuns = [
                "--title", titulo,
                "--body-file", str(arquivo),
                "--milestone", MARCOS[marco][1],
                "--add-label" if codigo in existentes else "--label",
                f"frente-{frente},fase-2",
                "--add-assignee" if codigo in existentes else "--assignee",
                PESSOAS[frente][3],
            ]  # fmt: skip
            if codigo in existentes:
                numero = str(existentes[codigo]["number"])
                gh("issue", "edit", numero, "-R", REPO, *comuns)
                if existentes[codigo]["state"] != "OPEN":
                    gh("issue", "reopen", numero, "-R", REPO)
                print(f"issue #{numero} atualizada: {titulo}")
            else:
                url = gh("issue", "create", "-R", REPO, *comuns).strip()
                print(f"issue criada: {titulo} ({url})")
    for codigo, comentario in FEITAS.items():
        issue = existentes.get(codigo)
        if issue and issue["state"] == "OPEN":
            gh("issue", "close", str(issue["number"]), "-R", REPO, "--comment", comentario)
            print(f"issue #{issue['number']} fechada: {codigo}")


def main(argv: list[str]) -> int:
    if argv:
        print(__doc__)
        return 1
    ajustar_marcos()
    ajustar_issues()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
