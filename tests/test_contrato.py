"""Testes de unidade do contrato de dados (destila.contrato)."""

import json

import pytest
from pydantic import ValidationError

from destila.contrato import (
    SEGMENTO_POR_ASSUNTO,
    Documento,
    Extracao,
    alertas,
    calcular_dv_cnj,
    cnj_valido,
    main,
    validar_arquivo,
)

NUMERO_PUBLICADO = "0058967-77.2016.8.19.0000"  # exemplo válido publicado
NUMERO_TJSP = "1001234-88.2023.8.26.0100"  # dígito calculado pela regra do CNJ


def documento(**mudancas):
    base = {
        "doc_id": "a1b2c3d4e5f60718",
        "tribunal": "TJSP",
        "processo": NUMERO_TJSP,
        "data_julgamento": "2024-03-15",
        "assunto": "Bancários",
        "texto": "APELAÇÃO – AÇÃO INDENIZATÓRIA – DANOS MORAIS – Recurso parcialmente provido.",
        "n_chars": 79,
        "conjunto": "teste",
        "origem": {"dataset": "andrebadini/repojus", "revisao": "843022d"},
    }
    base.update(mudancas)
    return base


# --- número do processo (padrão CNJ) -------------------------------------------------


def test_cnj_aceita_numero_valido_publicado():
    assert cnj_valido(NUMERO_PUBLICADO)


def test_cnj_aceita_numero_tjsp_com_dv_calculado():
    assert cnj_valido(NUMERO_TJSP)


def test_cnj_rejeita_digito_verificador_errado():
    assert not cnj_valido("0058967-78.2016.8.19.0000")


@pytest.mark.parametrize(
    "numero",
    [
        "00589677720168190000",  # sem pontuação
        "58967-77.2016.8.19.0000",  # sequencial com menos de 7 dígitos
        "0058967-77.2016.8.19",  # faltando a origem
        "",
        "processo nº 123",
    ],
)
def test_cnj_rejeita_formato_fora_do_padrao(numero):
    assert not cnj_valido(numero)


def test_calculo_do_dv_reproduz_exemplo_publicado():
    assert calcular_dv_cnj("0058967", "2016", "8", "19", "0000") == "77"


# --- Extracao (os 4 campos) -----------------------------------------------------------


def test_extracao_aceita_todos_os_campos_nulos():
    assert Extracao().resultado is None


def test_extracao_aceita_exemplo_completo():
    extracao = Extracao(
        resultado="parcialmente_provido",
        dano_moral_reconhecido=True,
        valor_dano_moral=10000.0,
        segmento="banco_financeira",
    )
    assert extracao.valor_dano_moral == 10000.0


@pytest.mark.parametrize(
    "campos",
    [
        {"resultado": "ganhou a causa"},
        {"segmento": "padaria"},
        {"valor_dano_moral": -500.0},
        {"nome_do_autor": "Fulano"},  # o esquema não guarda nome de pessoa física
    ],
)
def test_extracao_rejeita_valores_fora_do_contrato(campos):
    with pytest.raises(ValidationError):
        Extracao(**campos)


def test_mapa_de_assuntos_so_aponta_para_segmentos_validos():
    for segmento in SEGMENTO_POR_ASSUNTO.values():
        Extracao(segmento=segmento)


# --- alertas para revisão humana ------------------------------------------------------


def test_sem_alertas_quando_os_campos_sao_coerentes():
    extracao = Extracao(resultado="provido", dano_moral_reconhecido=True, valor_dano_moral=8000)
    assert alertas(extracao) == []


def test_alerta_valor_informado_sem_dano_reconhecido():
    extracao = Extracao(dano_moral_reconhecido=False, valor_dano_moral=5000.0)
    assert "valor de dano moral informado, mas o dano não foi reconhecido" in alertas(extracao)


def test_alerta_dano_reconhecido_sem_valor():
    assert "dano moral reconhecido sem valor informado" in alertas(
        Extracao(dano_moral_reconhecido=True)
    )


def test_alerta_recurso_nao_conhecido_com_decisao_sobre_dano():
    extracao = Extracao(resultado="nao_conhecido", dano_moral_reconhecido=False)
    assert "recurso não conhecido, mas há decisão sobre o dano moral" in alertas(extracao)


# --- registros dos arquivos -----------------------------------------------------------


def test_documento_valido():
    assert Documento.model_validate(documento()).conjunto == "teste"


@pytest.mark.parametrize(
    "mudanca",
    [
        {"doc_id": "XYZ"},  # doc_id fora do padrão (16 hex)
        {"processo": "0058967-78.2016.8.19.0000"},  # dígito verificador errado
        {"conjunto": "treino"},  # só "pool" ou "teste"
        {"texto": "curto demais"},
        {"campo_extra": 1},
    ],
)
def test_documento_invalido(mudanca):
    with pytest.raises(ValidationError):
        Documento.model_validate(documento(**mudanca))


def test_documento_aceita_processo_ausente():
    assert Documento.model_validate(documento(processo=None)).processo is None


def test_validar_arquivo_aponta_linha_com_erro_e_doc_id_repetido(tmp_path):
    arquivo = tmp_path / "documentos.jsonl"
    linhas = [
        json.dumps(documento()),
        json.dumps(documento(conjunto="treino", doc_id="b1b2c3d4e5f60718")),
        json.dumps(documento()),
        "{quebrado",
    ]
    arquivo.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    erros = validar_arquivo(arquivo, "documentos")
    assert len(erros) == 3
    assert erros[0].startswith("linha 2:")
    assert "repetido" in erros[1]
    assert "JSON inválido" in erros[2]


def test_cli_validar_devolve_zero_para_arquivo_certo(tmp_path, capsys):
    arquivo = tmp_path / "documentos.jsonl"
    arquivo.write_text(json.dumps(documento()) + "\n", encoding="utf-8")
    assert main(["validar", str(arquivo), "--tipo", "documentos"]) == 0
    assert "ok" in capsys.readouterr().out


def test_cli_validar_devolve_um_para_arquivo_errado(tmp_path):
    arquivo = tmp_path / "gabarito.jsonl"
    arquivo.write_text('{"doc_id": "x"}\n', encoding="utf-8")
    assert main(["validar", str(arquivo), "--tipo", "gabarito"]) == 1
