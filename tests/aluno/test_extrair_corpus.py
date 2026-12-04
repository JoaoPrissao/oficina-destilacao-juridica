"""B3: extração do corpus de jurimetria com um aluno falso (nenhum modelo é baixado)."""

from pathlib import Path

from destila.aluno.exemplos import ler_jsonl
from destila.aluno.extrair_corpus import MODELO_ID, extrair
from destila.contrato import Documento, Predicao

SAMPLES = Path(__file__).resolve().parents[2] / "data" / "samples"
DOCUMENTOS = ler_jsonl(SAMPLES / "documentos.jsonl", Documento)
RESPOSTA = (
    '{"resultado": "nao_provido", "dano_moral_reconhecido": true, '
    '"valor_dano_moral": 5000.0, "segmento": "banco_financeira"}'
)


class AlunoFalso:
    def __init__(self):
        self.prompts: list[str] = []

    def __call__(self, prompts):
        self.prompts += prompts
        return [(RESPOSTA, 0.5) for _ in prompts]


def test_extrai_todas_em_blocos(tmp_path):
    caminho = tmp_path / "jurimetria" / "predicoes.jsonl"
    aluno = AlunoFalso()
    n, _ = extrair(DOCUMENTOS, caminho, aluno, bloco=3, log=lambda _: None)
    preds = ler_jsonl(caminho, Predicao)
    assert n == len(DOCUMENTOS) == len(preds) == len(aluno.prompts)
    assert [p.doc_id for p in preds] == [d.doc_id for d in DOCUMENTOS]
    assert all(p.modelo_id == MODELO_ID and p.json_valido for p in preds)


def test_retoma_depois_de_uma_queda_no_meio_da_linha(tmp_path):
    caminho = tmp_path / "predicoes.jsonl"
    extrair(DOCUMENTOS[:3], caminho, AlunoFalso(), log=lambda _: None)
    with caminho.open("a", encoding="utf-8") as arquivo:
        arquivo.write('{"doc_id": "cortad')  # o PC caiu no meio da gravação

    aluno = AlunoFalso()
    n, _ = extrair(DOCUMENTOS, caminho, aluno, log=lambda _: None)
    preds = ler_jsonl(caminho, Predicao)
    assert n == len(DOCUMENTOS) - 3 == len(aluno.prompts)  # só as que faltavam
    assert sorted(p.doc_id for p in preds) == sorted(d.doc_id for d in DOCUMENTOS)


def test_nada_a_fazer_quando_ja_terminou(tmp_path):
    caminho = tmp_path / "predicoes.jsonl"
    extrair(DOCUMENTOS, caminho, AlunoFalso(), log=lambda _: None)
    aluno = AlunoFalso()
    assert extrair(DOCUMENTOS, caminho, aluno, log=lambda _: None)[0] == 0
    assert aluno.prompts == []
