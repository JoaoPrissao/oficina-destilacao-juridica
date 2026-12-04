"""B6: contas do custo por 1.000 ementas (sem modelo nem rede)."""

import pytest

from destila.aluno.custo import custo_api, custo_local, tabela


def test_custo_local_converte_segundos_e_watts():
    horas, kwh, reais = custo_local(3.6, 100.0, tarifa=2.0)
    assert horas == pytest.approx(1.0)  # 3,6 s × 1.000 = 1 h
    assert kwh == pytest.approx(0.1)  # 100 W por 1 h
    assert reais == pytest.approx(0.2)


def test_custo_local_sem_potencia_so_da_o_tempo():
    assert custo_local(7.2, None) == (pytest.approx(2.0), None, None)


def test_custo_api_por_milhao_de_tokens():
    # 1.000 ementas × (1.000 de entrada a US$ 2/M + 100 de saída a US$ 10/M) = US$ 3
    assert custo_api(1000, 100, (2.0, 10.0), dolar=5.0) == pytest.approx(15.0)


def test_tabela_tem_os_tres_cenarios_locais_e_as_apis():
    texto = tabela(2.7, 6.1, 880, 44)
    assert "Aluno 0,5B no PC, GPU" in texto
    assert "Professor 7,6B" in texto
    assert texto.count("| API ") >= 3
    assert "n/m" in texto  # energia da CPU não medida
