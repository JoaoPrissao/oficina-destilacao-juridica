from destila.contrato import Extracao
from destila.evidencias import evidencias


def test_offsets_e_valores_distinguem_os_campos():
    texto = (
        "⚖️ Apelação por fraude de instituição financeira. Restituição de R$ 550,00. "
        "Dano moral configurado. Valor reduzido de R$ 10.000,00 para R$ 8.000,00. "
        "Recurso não provido."
    )
    campos = Extracao(
        resultado="nao_provido",
        dano_moral_reconhecido=True,
        valor_dano_moral=8000,
        segmento="banco_financeira",
    )
    achados = evidencias(texto, campos)
    assert {campo: marcas[0]["trecho"] for campo, marcas in achados.items()} == {
        "resultado": "Recurso não provido",
        "dano_moral_reconhecido": "Dano moral configurado",
        "valor_dano_moral": "R$ 8.000,00",
        "segmento": "instituição financeira",
    }
    for marcas in achados.values():
        assert len(marcas) == 1
        marca = marcas[0]
        assert texto[marca["inicio"] : marca["fim"]] == marca["trecho"]


def test_resultado_feminino_e_positivo_em_parte():
    texto = "Apelação da autora provida em parte. Recurso do réu desprovido."
    parcial = evidencias(texto, Extracao(resultado="parcialmente_provido"))
    assert parcial["resultado"][0]["trecho"] == "Apelação da autora provida em parte"
    assert evidencias(texto, Extracao(resultado="provido")) == {}


def test_negacao_de_dano_e_dissabor():
    texto = "Não se trata de mero dissabor. Danos morais não configurados no outro pedido."
    achados = evidencias(texto, Extracao(dano_moral_reconhecido=False))
    assert [trecho["trecho"] for trecho in achados["dano_moral_reconhecido"]] == [
        "Danos morais não configurados"
    ]
    assert evidencias(texto, Extracao(dano_moral_reconhecido=True)) == {}


def test_outro_sem_valor_e_sem_evidencia():
    assert evidencias("Fixados R$ 950,00 em honorários.", Extracao(segmento="outro")) == {}
