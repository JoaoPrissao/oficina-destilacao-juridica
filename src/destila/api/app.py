"""Rotas da aplicação de extração e arquivos da interface."""

from __future__ import annotations

import csv
from io import BytesIO
from pathlib import Path
from typing import Annotated
from urllib.parse import urlsplit

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from pypdf import PdfReader
from pypdf.errors import PyPdfError

from destila.api.extrator import Extrator
from destila.api.lote import extrair_lote
from destila.contrato import alertas
from destila.evidencias import evidencias
from destila.professor.prompt import texto_da_ementa

_WEB = Path(__file__).resolve().parents[3] / "web"
_RESULTADOS = _WEB.parent / "resultados"
_MAX_ARQUIVO = 2 * 1024 * 1024
# Uma ementa cabe numa página e um acórdão inteiro raramente passa disso. O pypdf 7 já limita
# cada fluxo descompactado a 75 MB; o teto de páginas limita quantos fluxos são lidos.
_MAX_PAGINAS = 50
_MIN_TEXTO = 50
_HOSTS_LOCAIS = {"127.0.0.1", "localhost", "::1"}


class PedidoExtracao(BaseModel):
    texto: str = Field(min_length=_MIN_TEXTO)
    comparar_professor: bool = False


def _texto_do_arquivo(arquivo: UploadFile) -> str:
    extensao = Path(arquivo.filename or "").suffix.casefold()
    if extensao not in {".txt", ".pdf"}:
        raise HTTPException(415, "Envie um arquivo TXT ou PDF.")
    conteudo = arquivo.file.read(_MAX_ARQUIVO + 1)
    if len(conteudo) > _MAX_ARQUIVO:
        raise HTTPException(413, "O arquivo excede o limite de 2 MB.")

    if extensao == ".txt":
        try:
            return conteudo.decode("utf-8-sig")
        except UnicodeDecodeError as erro:
            raise HTTPException(422, "Salve o TXT na codificação UTF-8.") from erro

    try:
        leitor = PdfReader(BytesIO(conteudo))
        if len(leitor.pages) > _MAX_PAGINAS:
            raise HTTPException(413, f"O PDF passa de {_MAX_PAGINAS} páginas.")
        texto = "\n".join(pagina.extract_text() or "" for pagina in leitor.pages)
    except (PyPdfError, ValueError, OSError) as erro:
        raise HTTPException(422, "Não foi possível ler o PDF.") from erro
    if not texto.strip():
        raise HTTPException(422, "O PDF precisa conter texto selecionável.")
    return texto


def _disponivel(professor: Extrator | None) -> bool:
    if professor is None:
        return False
    consultar = getattr(professor, "disponivel", None)
    return consultar() if callable(consultar) else True


def _comparar(professor: Extrator | None, texto: str) -> dict | None:
    if professor is None or not _disponivel(professor):
        return None
    try:
        resposta = professor.extrair(texto)
    except (OSError, ValueError, KeyError):
        return None
    return {"modelo": professor.nome, "campos": resposta.campos, "segundos": resposta.segundos}


def criar_app(extrator: Extrator, professor: Extrator | None = None) -> FastAPI:
    # A aplicação local não usa logs OpenTelemetry.
    app = FastAPI(title="Destila Jus", telemetry={"logs": False})

    @app.middleware("http")
    async def mesma_origem(request: Request, chamar):
        # Um site aberto no navegador conseguiria enviar um formulário e ocupar o modelo, ou apontar
        # o próprio domínio para 127.0.0.1 (DNS rebinding). Só a tela servida aqui chama a API.
        host = request.headers.get("host", "")
        origem = request.headers.get("origin")
        if urlsplit(f"//{host}").hostname not in _HOSTS_LOCAIS or (
            origem and urlsplit(origem).netloc != host
        ):
            return JSONResponse({"detail": "Origem não permitida."}, status_code=403)
        return await chamar(request)

    def extrair(texto: str, comparar_professor: bool) -> dict:
        usado = texto_da_ementa(texto)
        if len(usado) < _MIN_TEXTO:
            raise HTTPException(422, "Informe uma ementa com pelo menos 50 caracteres.")
        resposta = extrator.extrair(usado)
        campos = resposta.campos
        return {
            "modelo": extrator.nome,
            "texto_usado": usado,
            "campos": campos,
            "json_valido": campos is not None,
            "alertas": alertas(campos) if campos else ["A resposta do aluno não é um JSON válido."],
            "evidencias": evidencias(usado, campos) if campos else {},
            "segundos": resposta.segundos,
            "professor": _comparar(professor, usado) if comparar_professor else None,
        }

    @app.get("/api/saude")
    def saude() -> dict:
        return {
            "status": "ok",
            "modelo": extrator.nome,
            "aparelho": getattr(extrator, "aparelho", "cpu"),
            "professor_disponivel": _disponivel(professor),
        }

    @app.post("/api/extrair")
    def extrair_texto(pedido: PedidoExtracao) -> dict:
        return extrair(pedido.texto, pedido.comparar_professor)

    @app.post("/api/extrair/arquivo")
    def extrair_arquivo(
        arquivo: Annotated[UploadFile, File()], comparar_professor: Annotated[bool, Form()] = False
    ) -> dict:
        return extrair(_texto_do_arquivo(arquivo), comparar_professor)

    @app.post("/api/lote")
    def lote(arquivo: Annotated[UploadFile, File()]) -> Response:
        if Path(arquivo.filename or "").suffix.casefold() != ".csv":
            raise HTTPException(415, "Envie um arquivo CSV.")
        conteudo = arquivo.file.read(_MAX_ARQUIVO + 1)
        if len(conteudo) > _MAX_ARQUIVO:
            raise HTTPException(413, "O arquivo excede o limite de 2 MB.")
        return Response(
            extrair_lote(conteudo, extrator),
            media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="extracoes.csv"'},
        )

    @app.get("/api/jurimetria")
    def jurimetria() -> FileResponse:
        caminho = _RESULTADOS / "jurimetria.json"
        if not caminho.is_file():
            raise HTTPException(404, "rode python -m destila.jurimetria")
        return FileResponse(caminho, media_type="application/json")

    @app.get("/api/metricas")
    def metricas() -> list[dict]:
        try:
            with (_RESULTADOS / "metricas.csv").open(encoding="utf-8-sig", newline="") as arquivo:
                return list(csv.DictReader(arquivo))
        except FileNotFoundError:
            return []

    @app.get("/", include_in_schema=False)
    def pagina() -> FileResponse:
        return FileResponse(_WEB / "index.html")

    app.mount("/web", StaticFiles(directory=_WEB), name="web")
    return app
