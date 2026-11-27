"""Escolha dos exemplos da demonstração, com os samples (erros conhecidos dos alunos)."""

from pathlib import Path

from destila.aluno.demo import escolher_exemplos, tabela_comparativa
from destila.contrato import Gabarito, Predicao, RotuloProfessor

SAMPLES = Path(__file__).resolve().parents[2] / "data" / "samples"


def _ler(nome, registro):
    linhas = (SAMPLES / nome).read_text(encoding="utf-8").splitlines()
    return [registro.model_validate_json(linha) for linha in linhas if linha.strip()]


def test_escolhe_um_exemplo_de_cada_tipo():
    linhas = tabela_comparativa(
        _ler("predicoes/aluno-exemplo-a.jsonl", Predicao),
        _ler("rotulos_professor.jsonl", RotuloProfessor),
        _ler("gabarito.jsonl", Gabarito),
    )
    assert len(linhas) == 3
    exemplos = escolher_exemplos(linhas)
    # aluno A: acerta um, erra o valor sozinho e copia o erro de segmento do professor
    assert exemplos["acerta"]["aluno"] == exemplos["acerta"]["gabarito"]
    igual = exemplos["erra_igual_ao_professor"]
    assert igual["aluno"] == igual["professor"] != igual["gabarito"]
    sozinho = exemplos["erra_sozinho"]
    assert sozinho["aluno"] != sozinho["professor"]
    assert sozinho["aluno"]["valor_dano_moral"] != sozinho["gabarito"]["valor_dano_moral"]


def test_sem_gabarito_ainda_compara_com_o_professor():
    linhas = tabela_comparativa(
        _ler("predicoes/aluno-exemplo-b.jsonl", Predicao),
        _ler("rotulos_professor.jsonl", RotuloProfessor),
    )
    assert all(linha["gabarito"] is None and not linha["aluno_certo"] for linha in linhas)
    assert any(linha["aluno"] is None for linha in linhas)  # o JSON inválido do aluno B
    assert escolher_exemplos(linhas) == {
        "acerta": None,
        "erra_igual_ao_professor": None,
        "erra_sozinho": None,
    }


def test_linha_de_comando_mostra_os_exemplos(capsys):
    from destila.aluno.demo import main

    main(
        [
            "--previsoes", str(SAMPLES / "predicoes" / "aluno-exemplo-a.jsonl"),
            "--documentos", str(SAMPLES / "documentos.jsonl"),
            "--rotulos", str(SAMPLES / "rotulos_professor.jsonl"),
            "--gabarito", str(SAMPLES / "gabarito.jsonl"),
        ]
    )  # fmt: skip
    saida = capsys.readouterr().out
    assert "igual ao professor em 2 de 3" in saida
    assert "=== erra sozinho ===" in saida and "gabarito:" in saida
