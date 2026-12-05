"""Chunking de texto: tamanho 1000, sobreposicao 150 (spec 01, secao 3.2).

Regras: R-CH-01 a R-CH-04.
"""

from __future__ import annotations

from typing import List

from src.domain.bibliotecaria.entities import Chunk

TAMANHO_PADRAO = 1000
SOBREPOSICAO_PADRAO = 150


def chunkar_texto(
    obra_id: str,
    texto: str,
    tamanho: int = TAMANHO_PADRAO,
    sobreposicao: int = SOBREPOSICAO_PADRAO,
    autor: str | None = None,
    obra: str | None = None,
    ano: int | None = None,
    isbn: str | None = None,
    isni: str | None = None,
    area_conhecimento: str | None = None,
    tema: str | None = None,
    regiao: str | None = None,
    resumo: str | None = None,
) -> List[Chunk]:
    """Fatia `texto` em chunks de `tamanho` com `sobreposicao` entre consecutivos.

    Retorna lista de Chunk com posicao ordinal (1..N, sem lacunas), texto
    nao vazio e cobrindo 100% do texto original. O ultimo chunk pode ser
    menor que `tamanho`.
    """
    if not texto or not texto.strip():
        return []

    chunks: List[Chunk] = []
    inicio = 0
    posicao = 1
    n = len(texto)

    while inicio < n:
        fim = min(inicio + tamanho, n)
        fatia = texto[inicio:fim]
        if fatia.strip():
            chunks.append(
                Chunk(
                    obra_id=obra_id,
                    texto=fatia,
                    vetor=[0.0] * 1024,
                    posicao=posicao,
                    autor=autor,
                    obra=obra,
                    ano=ano,
                    isbn=isbn,
                    isni=isni,
                    area_conhecimento=area_conhecimento,
                    tema=tema,
                    regiao=regiao,
                    resumo=resumo,
                )
            )
            posicao += 1
        if fim >= n:
            break
        inicio = fim - sobreposicao
        if inicio < 0:
            inicio = 0

    return chunks
