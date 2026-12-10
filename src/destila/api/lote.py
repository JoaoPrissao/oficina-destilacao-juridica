"""Leitura e resposta CSV da extração em lote."""

from __future__ import annotations

import csv
from io import StringIO

from fastapi import HTTPException

from destila.api.extrator import Extrator
from destila.contrato import Extracao, alertas
from destila.professor.prompt import texto_da_ementa


def extrair_lote(conteudo: bytes, extrator: Extrator) -> str:
    try:
        texto = conteudo.decode("utf-8-sig")
        cabecalho = texto.split("\n", 1)[0]
        leitor = csv.DictReader(
            StringIO(texto, newline=""), delimiter=";" if ";" in cabecalho else ",", strict=True
        )
        if leitor.fieldnames is None or "texto" not in leitor.fieldnames:
            raise HTTPException(422, "O CSV precisa conter uma coluna texto.")
        entradas = []
        for numero, linha in enumerate(leitor, 1):
            if numero > 200:
                raise HTTPException(413, "O CSV pode conter até 200 ementas.")
            if None in linha or any(valor is None for valor in linha.values()):
                raise HTTPException(
                    422, f"As colunas da ementa {numero} não coincidem com o cabeçalho."
                )
            ementa = texto_da_ementa(linha["texto"])
            if len(ementa) < 50:
                raise HTTPException(422, f"A ementa {numero} precisa de pelo menos 50 caracteres.")
            entradas.append((linha.get("id") or str(numero), ementa))
    except (UnicodeDecodeError, csv.Error) as erro:
        raise HTTPException(422, "Não foi possível ler o CSV em UTF-8.") from erro
    if not entradas:
        raise HTTPException(422, "O CSV precisa conter pelo menos uma ementa.")

    saida = StringIO(newline="")
    colunas = tuple(Extracao.model_fields)
    escritor = csv.writer(saida, delimiter=";")
    escritor.writerow(("id", *colunas, "json_valido", "alertas"))
    for identificador, ementa in entradas:
        campos = extrator.extrair(ementa).campos
        valores = campos.model_dump() if campos else {}
        avisos = alertas(campos) if campos else ["A resposta do aluno não é um JSON válido."]
        # Um identificador enviado pelo usuário deve continuar texto ao abrir no Excel.
        if identificador.lstrip().startswith(("=", "+", "-", "@")):
            identificador = "'" + identificador
        escritor.writerow(
            (
                identificador,
                *(valores.get(c) for c in colunas),
                str(campos is not None).lower(),
                " | ".join(avisos),
            )
        )
    return saida.getvalue()
