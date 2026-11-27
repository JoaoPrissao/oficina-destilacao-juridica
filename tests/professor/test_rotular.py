"""Testes do prompt, do cliente e da rotulagem, com um professor falso (nada de Ollama)."""

import json
from itertools import count
from pathlib import Path

from destila.contrato import validar_arquivo
from destila.professor.cliente import Ollama
from destila.professor.prompt import montar_prompt, texto_da_ementa
from destila.professor.rotular import gravar, ler_documentos, resumo, rotular

SAMPLES = Path(__file__).resolve().parents[2] / "data" / "samples"
RESPOSTA = (
    '{"resultado": "provido", "dano_moral_reconhecido": true, "valor_dano_moral": 5000, '
    '"segmento": "telecom"}'
)


class ProfessorFalso:
    nome_modelo = "falso:1b"

    def __init__(self, resposta: str = RESPOSTA):
        self.resposta = resposta
        self.prompts: list[str] = []

    def gerar(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return self.resposta


def test_texto_da_ementa_tira_a_repeticao_e_corta_o_meio():
    resumo_curto = "APELAÇÃO – Bancário – Recurso provido."
    ementa = "PLANO DE SAÚDE – " + "abusividade da recusa – " * 10 + "Recurso provido em parte."
    assert texto_da_ementa(f"{resumo_curto}\n\nEmenta:\n{ementa}") == " ".join(ementa.split())

    longo = "INÍCIO " + "x" * 9000 + " FIM. Recurso não provido."
    cortado = texto_da_ementa(longo, max_chars=1000)
    assert len(cortado) <= 1000
    assert cortado.startswith("INÍCIO") and cortado.endswith("Recurso não provido.")
    assert "[...]" in cortado


def test_prompt_tem_instrucoes_exemplos_e_a_ementa():
    prompt = montar_prompt("APELAÇÃO – TELEFONIA – Cobrança indevida – Recurso provido.")
    assert prompt.count("Ementa:") == 3  # dois exemplos e a ementa da vez
    assert prompt.rstrip().endswith("Resposta:")
    assert "TELEFONIA – Cobrança indevida" in prompt
    assert "{ementa}" not in prompt


def test_cliente_monta_o_pedido_com_contexto_e_json():
    corpo = Ollama(num_ctx=8192).corpo("oi")
    assert corpo["format"] == "json"
    assert corpo["options"]["num_ctx"] == 8192
    assert corpo["options"]["temperature"] == 0.0
    assert corpo["messages"] == [{"role": "user", "content": "oi"}]


def test_rotula_os_samples_e_grava_no_formato_do_contrato(tmp_path):
    documentos = ler_documentos(SAMPLES / "documentos.jsonl")
    professor = ProfessorFalso()
    tempos = count(0, 2)
    rotulos, novas = rotular(documentos, professor, relogio=lambda: next(tempos))

    assert novas == len(documentos) == len(professor.prompts)
    assert all(r.json_valido and r.campos.valor_dano_moral == 5000.0 for r in rotulos)
    assert all(r.segundos == 2 and r.prompt_versao == "p1" for r in rotulos)

    saida = tmp_path / "rotulos.jsonl"
    gravar(rotulos, saida)
    assert validar_arquivo(saida, "rotulos") == []
    assert "JSON válido em 8 (100.0%)" in resumo(rotulos, novas, 60)


def test_retoma_pelo_cache_sem_consultar_de_novo(tmp_path):
    documentos = ler_documentos(SAMPLES / "documentos.jsonl")
    cache = tmp_path / "raw" / "cache.jsonl"

    primeiro = ProfessorFalso()
    rotular(documentos[:5], primeiro, cache=cache, salvar_a_cada=2)
    assert cache.exists() and len(primeiro.prompts) == 5

    segundo = ProfessorFalso()
    rotulos, novas = rotular(documentos, segundo, cache=cache)
    assert novas == 3 and len(segundo.prompts) == 3
    assert [r.doc_id for r in rotulos] == [d.doc_id for d in documentos]


def test_resposta_invalida_vira_rotulo_sem_campos(tmp_path):
    documentos = ler_documentos(SAMPLES / "documentos.jsonl")[:2]
    rotulos, _ = rotular(documentos, ProfessorFalso("não sei responder"))
    assert all(not r.json_valido and r.campos is None for r in rotulos)
    saida = tmp_path / "r.jsonl"
    gravar(rotulos, saida)
    assert validar_arquivo(saida, "rotulos") == []
    assert json.loads(saida.read_text(encoding="utf-8").splitlines()[0])["campos"] is None
