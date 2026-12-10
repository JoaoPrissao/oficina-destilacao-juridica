import sys
from io import BytesIO
from types import SimpleNamespace

import pytest

testclient = pytest.importorskip("fastapi.testclient")
pdf = pytest.importorskip("pypdf")
pdf_objetos = pytest.importorskip("pypdf.generic")
pytest.importorskip("python_multipart")
app = pytest.importorskip("destila.api.app")
extratores = pytest.importorskip("destila.api.extrator")

EMENTA = (
    "Apelacao civel. Contrato bancario. Dano moral configurado, com indenizacao em R$ 8.000,00. "
    "Recurso desprovido."
)
LOCAL = "http://127.0.0.1:8000"


@pytest.fixture
def cliente():
    with testclient.TestClient(app.criar_app(extratores.ExtratorFalso()), base_url=LOCAL) as teste:
        yield teste


def _pdf_com_texto(texto):
    escritor = pdf.PdfWriter()
    pagina = escritor.add_blank_page(width=600, height=300)
    fonte = pdf_objetos.DictionaryObject(
        {
            pdf_objetos.NameObject("/Type"): pdf_objetos.NameObject("/Font"),
            pdf_objetos.NameObject("/Subtype"): pdf_objetos.NameObject("/Type1"),
            pdf_objetos.NameObject("/BaseFont"): pdf_objetos.NameObject("/Helvetica"),
        }
    )
    pagina[pdf_objetos.NameObject("/Resources")] = pdf_objetos.DictionaryObject(
        {
            pdf_objetos.NameObject("/Font"): pdf_objetos.DictionaryObject(
                {pdf_objetos.NameObject("/F1"): fonte}
            )
        }
    )
    stream = pdf_objetos.DecodedStreamObject()
    stream.set_data(f"BT /F1 12 Tf 30 245 Td ({texto}) Tj ET".encode("ascii"))
    pagina[pdf_objetos.NameObject("/Contents")] = stream
    saida = BytesIO()
    escritor.write(saida)
    return saida.getvalue()


def test_saude_e_arquivos_da_tela(cliente):
    assert cliente.get("/api/saude").json() == {
        "status": "ok",
        "modelo": "aluno-falso",
        "aparelho": "cpu",
        "professor_disponivel": False,
    }
    assert "Extrator de ementas" in cliente.get("/").text
    for recurso in ("estilo.css", "app.js", "favicon.png", "painel.js", "vendor/chart.umd.min.js"):
        assert cliente.get(f"/web/{recurso}").status_code == 200


@pytest.mark.parametrize("separador", [";", ","])
def test_lote_devolve_csv(cliente, separador):
    arquivo = f'id{separador}texto\ncaso{separador}"{EMENTA}"\n'.encode("utf-8-sig")
    resposta = cliente.post("/api/lote", files={"arquivo": ("lote.csv", arquivo)})
    assert resposta.status_code == 200
    assert resposta.headers["content-type"] == "text/csv; charset=utf-8"
    assert resposta.text.splitlines()[-1] == "caso;nao_provido;True;8000.0;banco_financeira;true;"


@pytest.mark.parametrize(
    ("nome", "conteudo", "codigo"),
    [
        ("lote.txt", b"texto", 415),
        ("lote.csv", b"id\n1\n", 422),
        ("lote.csv", b"texto\ncurta\n", 422),
        ("lote.csv", ("texto\n" + f'"{EMENTA}"\n' * 201).encode(), 413),
    ],
)
def test_lote_rejeita_entrada_invalida(cliente, nome, conteudo, codigo):
    assert cliente.post("/api/lote", files={"arquivo": (nome, conteudo)}).status_code == codigo


def test_painel_le_resultados_e_trata_arquivos_ausentes(cliente, tmp_path, monkeypatch):
    monkeypatch.setattr(app, "_RESULTADOS", tmp_path)
    assert cliente.get("/api/jurimetria").json() == {"detail": "rode python -m destila.jurimetria"}
    assert cliente.get("/api/metricas").json() == []
    (tmp_path / "jurimetria.json").write_text('{"n":1}', encoding="utf-8")
    (tmp_path / "metricas.csv").write_text("modelo_id,media_macro\naluno,0.5\n", encoding="utf-8")
    assert cliente.get("/api/jurimetria").json() == {"n": 1}
    assert cliente.get("/api/metricas").json() == [{"modelo_id": "aluno", "media_macro": "0.5"}]


def test_extrair_json_campos_alertas_e_evidencias(cliente):
    resposta = cliente.post(
        "/api/extrair", json={"texto": f"Resumo. Ementa: {EMENTA}", "comparar_professor": True}
    )
    assert resposta.status_code == 200
    dados = resposta.json()
    assert dados == {
        "modelo": "aluno-falso",
        "texto_usado": EMENTA,
        "campos": {
            "resultado": "nao_provido",
            "dano_moral_reconhecido": True,
            "valor_dano_moral": 8000.0,
            "segmento": "banco_financeira",
        },
        "json_valido": True,
        "alertas": [],
        "evidencias": dados["evidencias"],
        "segundos": 0.0,
        "professor": None,
    }
    assert dados["evidencias"]["valor_dano_moral"][0]["trecho"] == "R$ 8.000,00"
    for marcas in dados["evidencias"].values():
        for marca in marcas:
            assert EMENTA[marca["inicio"] : marca["fim"]] == marca["trecho"]


@pytest.mark.parametrize("texto", ["curta", " " * 80, "a " + " " * 55])
def test_rejeita_texto_curto_apos_limpeza(cliente, texto):
    assert cliente.post("/api/extrair", json={"texto": texto}).status_code == 422


def test_recebe_txt_e_pdf_no_mesmo_formato(cliente):
    esperado = cliente.post("/api/extrair", json={"texto": EMENTA}).json()
    for nome, dado in (
        ("teste.TXT", EMENTA.encode("utf-8-sig")),
        ("teste.pdf", _pdf_com_texto(EMENTA)),
    ):
        resposta = cliente.post("/api/extrair/arquivo", files={"arquivo": (nome, dado)})
        assert resposta.status_code == 200, resposta.text
        assert resposta.json() == esperado


@pytest.mark.parametrize(
    ("nome", "conteudo", "codigo"),
    [
        ("ementa.csv", b"texto", 415),
        ("ementa.txt", b"curta", 422),
        ("ementa.txt", b"\xff" * 60, 422),
        ("ementa.pdf", b"invalido", 422),
        ("ementa.txt", b"x" * (2 * 1024 * 1024 + 1), 413),
    ],
)
def test_rejeita_arquivos_invalidos(cliente, nome, conteudo, codigo):
    resposta = cliente.post("/api/extrair/arquivo", files={"arquivo": (nome, conteudo)})
    assert resposta.status_code == codigo


def test_rejeita_pdf_com_paginas_demais(cliente):
    escritor = pdf.PdfWriter()
    for _ in range(app._MAX_PAGINAS + 1):
        escritor.add_blank_page(width=100, height=100)
    saida = BytesIO()
    escritor.write(saida)
    resposta = cliente.post(
        "/api/extrair/arquivo", files={"arquivo": ("longo.pdf", saida.getvalue())}
    )
    assert resposta.status_code == 413


def test_so_a_propria_tela_chama_a_api(cliente):
    def pedir(**cabecalhos):
        return cliente.post("/api/extrair", headers=cabecalhos, json={"texto": EMENTA})

    assert pedir(Origin="https://exemplo.com").status_code == 403
    assert pedir(Host="exemplo.com:8000", Origin="http://exemplo.com:8000").status_code == 403
    assert pedir(Origin=LOCAL).is_success
    assert pedir(Host="localhost:8000", Origin="http://localhost:8000").is_success


def test_pdf_sem_texto(cliente):
    resposta = cliente.post(
        "/api/extrair/arquivo", files={"arquivo": ("sem.pdf", _pdf_com_texto(""))}
    )
    assert resposta.status_code == 422
    assert "texto selecionável" in resposta.json()["detail"]


def test_comparacao_opcional_preserva_resposta_durante_falha_do_professor():
    class Professor(extratores.ExtratorFalso):
        nome = "professor-falso"
        falha = False

        def extrair(self, texto):
            if self.falha:
                raise ConnectionError("offline")
            return super().extrair(texto)

    professor = Professor()
    with testclient.TestClient(
        app.criar_app(extratores.ExtratorFalso(), professor), base_url=LOCAL
    ) as cliente:
        assert cliente.get("/api/saude").json()["professor_disponivel"]
        assert cliente.post("/api/extrair", json={"texto": EMENTA}).json()["professor"] is None
        pedido = {"texto": EMENTA, "comparar_professor": True}
        dados = cliente.post("/api/extrair", json=pedido).json()
        assert dados["professor"]["modelo"] == "professor-falso"
        assert dados["professor"]["campos"] == dados["campos"]
        professor.falha = True
        dados = cliente.post("/api/extrair", json=pedido).json()
        assert dados["json_valido"] and dados["professor"] is None


def test_saida_invalida_vira_campos_nulos_e_alerta():
    class Invalido(extratores.ExtratorFalso):
        def extrair(self, texto):
            return extratores.Resultado.da_saida('{"valor_dano_moral": NaN}', 0.1)

    with testclient.TestClient(app.criar_app(Invalido()), base_url=LOCAL) as cliente:
        dados = cliente.post("/api/extrair", json={"texto": EMENTA}).json()
    assert dados["campos"] is None
    assert not dados["json_valido"]
    assert dados["evidencias"] == {}
    assert dados["alertas"]


def test_adapter_do_aluno_usa_prompt_e_parser_sem_carregar_modelo(tmp_path, monkeypatch):
    from destila.aluno import treino

    adaptador = tmp_path / "aluno-q05-0400-saida"
    adaptar = object()
    monkeypatch.setattr(treino, "dispositivo", lambda: "cpu")

    def carregar(caminho):
        assert caminho == adaptador
        return adaptar, adaptar

    def prever(tok, modelo, prompts):
        assert tok is modelo is adaptar
        assert len(prompts) == 1 and EMENTA in prompts[0]
        return [('{"resultado":"desprovido","valor_dano_moral":"R$ 8.000,00"}', 0.54321)]

    monkeypatch.setattr(treino, "carregar", carregar)
    monkeypatch.setattr(treino, "prever", prever)
    aluno = extratores.AlunoLocal(adaptador)
    resposta = aluno.extrair(EMENTA)
    assert aluno.nome == adaptador.name and aluno.aparelho == "cpu"
    assert resposta.campos.resultado == "nao_provido"
    assert resposta.campos.valor_dano_moral == 8000.0
    assert resposta.segundos == 0.543


def test_cpu_economica_preserva_precisao_do_modelo_e_do_adaptador(tmp_path, monkeypatch):
    from destila.aluno import treino

    tokenizer = SimpleNamespace(pad_token=None, eos_token="fim")
    base = object()
    modelo = SimpleNamespace(eval=lambda: None)
    monkeypatch.setattr(treino, "dispositivo", lambda: "cpu")

    def carregar_base(nome, *, torch_dtype):
        assert nome == treino.MODELO_BASE
        assert torch_dtype == "auto"
        return base

    def carregar_adaptador(rede, caminho, *, autocast_adapter_dtype):
        assert rede is base and caminho == str(tmp_path)
        assert not autocast_adapter_dtype
        return modelo

    monkeypatch.setitem(
        sys.modules,
        "transformers",
        SimpleNamespace(
            AutoModelForCausalLM=SimpleNamespace(from_pretrained=carregar_base),
            AutoTokenizer=SimpleNamespace(from_pretrained=lambda _: tokenizer),
        ),
    )
    monkeypatch.setitem(
        sys.modules,
        "peft",
        SimpleNamespace(
            PeftModel=SimpleNamespace(from_pretrained=carregar_adaptador),
        ),
    )

    aluno = extratores.AlunoLocal(tmp_path, cpu_economica=True)
    assert aluno.aparelho == "cpu"
    assert len(extratores.texto_para_extrator("ementa " * 500, aluno)) <= 1000
    assert tokenizer.padding_side == "left"
    assert tokenizer.pad_token == tokenizer.eos_token
