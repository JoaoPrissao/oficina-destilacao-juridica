# Configura o projeto no GitHub. Rode UMA vez, na raiz do repositório, em PowerShell:
#     powershell -ExecutionPolicy Bypass -File scripts\configurar-github.ps1
# Faz: cria o repositório privado, envia a main, cria as branches das frentes,
# os rótulos, os marcos (semanas) e uma issue por tarefa.
# Requer: git e GitHub CLI (gh) com login feito (gh auth login).

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8

$repo = "oficina-destilacao-juridica"

# 1. Arquivos do GitHub (CI e modelo de PR) vieram em scripts\github; vão para .github
if (Test-Path scripts\github) {
    New-Item -ItemType Directory -Force .github | Out-Null
    Copy-Item -Recurse -Force scripts\github\* .github\
    Remove-Item -Recurse -Force scripts\github
}

# 2. Repositório local e primeiro commit
if (-not (Test-Path .git)) {
    git init -b main
    git add -A
    git commit -m "chore: base do projeto com escopo reduzido"
}

# 3. Repositório no GitHub (privado) e envio da main
gh repo create $repo --private --source . --remote origin --push
$dono = gh api user --jq .login
$alvo = "$dono/$repo"
Write-Host "Repositório: https://github.com/$alvo"

# 4. Uma branch por frente
foreach ($b in "frente-a", "frente-b", "frente-c") {
    git branch $b main
    git push -u origin $b
}
git switch frente-b

# 5. Rótulos
$rotulos = @(
    @{ n = "frente-a"; c = "1f77b4"; d = "Dados e gabarito (João Victor)" },
    @{ n = "frente-b"; c = "ff7f0e"; d = "Professor, aluno e produto (João Vitor)" },
    @{ n = "frente-c"; c = "2ca02c"; d = "Avaliação e auditoria (Guilherme)" }
)
foreach ($r in $rotulos) {
    gh label create $r.n --color $r.c --description $r.d --repo $alvo --force
}

# 6. Marcos (prazo no fim do domingo, horário de Brasília)
$marcos = @(
    @{ t = "Semana 1"; d = "2026-11-24T02:59:59Z" },
    @{ t = "Semana 2"; d = "2026-11-30T02:59:59Z" },
    @{ t = "Entrega"; d = "2026-12-02T02:59:59Z" }
)
foreach ($m in $marcos) {
    gh api "repos/$alvo/milestones" -f "title=$($m.t)" -f "due_on=$($m.d)" | Out-Null
}

# 7. Uma issue por tarefa (o texto completo fica em docs/tarefas/)
$tarefas = @(
    @{ id = "A1"; t = "amostra do corpus"; f = "frente-a"; m = "Semana 1"; p = "sexta 21/11"; q = "João Victor" },
    @{ id = "A2"; t = "gabarito dos 100 documentos de teste"; f = "frente-a"; m = "Semana 2"; p = "terça 25/11"; q = "João Victor" },
    @{ id = "A3"; t = "seção de dados do relatório e slides"; f = "frente-a"; m = "Entrega"; p = "domingo 30/11"; q = "João Victor" },
    @{ id = "B0"; t = "base do repositório e coordenação"; f = "frente-b"; m = "Semana 1"; p = "quarta 18/11"; q = "João Vitor" },
    @{ id = "B1"; t = "professor e rótulos"; f = "frente-b"; m = "Semana 1"; p = "domingo 23/11"; q = "João Vitor" },
    @{ id = "B2"; t = "treino do aluno e previsões"; f = "frente-b"; m = "Semana 2"; p = "quinta 27/11"; q = "João Vitor" },
    @{ id = "B3"; t = "linha de comando do produto"; f = "frente-b"; m = "Semana 2"; p = "sábado 29/11"; q = "João Vitor" },
    @{ id = "B4"; t = "relatório final, slides e ensaio"; f = "frente-b"; m = "Entrega"; p = "terça 01/12"; q = "João Vitor" },
    @{ id = "C1"; t = "métricas de acerto e fidelidade"; f = "frente-c"; m = "Semana 1"; p = "domingo 23/11"; q = "Guilherme" },
    @{ id = "C2"; t = "curva de custo"; f = "frente-c"; m = "Semana 2"; p = "sábado 29/11"; q = "Guilherme" },
    @{ id = "C3"; t = "auditoria de vazamento"; f = "frente-c"; m = "Semana 2"; p = "sábado 29/11"; q = "Guilherme" },
    @{ id = "C4"; t = "seção de avaliação do relatório e slides"; f = "frente-c"; m = "Entrega"; p = "domingo 30/11"; q = "Guilherme" }
)
foreach ($t in $tarefas) {
    $titulo = "$($t.id): $($t.t)"
    $ancora = ($titulo.ToLower() -replace "[^\p{L}\p{N}\s-]", "") -replace "\s", "-"
    $link = "https://github.com/$alvo/blob/main/docs/tarefas/$($t.f).md#$ancora"
    $corpo = @"
**Responsável:** $($t.q) · **Branch:** ``$($t.f)`` · **Prazo:** $($t.p)

A tarefa completa (objetivo, passos, critério de pronto e o prompt para o agente) está em
[docs/tarefas/$($t.f).md]($link).

Ao terminar: abra um PR da branch ``$($t.f)`` para a ``main`` com o título ``$titulo`` e escreva ``Closes #<número desta issue>`` no corpo.
"@
    gh issue create --repo $alvo --title $titulo --label $t.f --milestone $t.m --body $corpo
}

Write-Host ""
Write-Host "Pronto. Falta convidar os colegas:"
Write-Host "  gh api -X PUT repos/$alvo/collaborators/<usuario-do-colega> -f permission=push"
