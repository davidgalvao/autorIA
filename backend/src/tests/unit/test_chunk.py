"""Testes de unidade de dominio da entidade Chunk e chunking (TDD-BIB).

Regras: R-CH-01 a R-CH-04, chunking size=1000/overlap=150, vetor 1024 dims.
"""

import pytest

from src.domain.bibliotecaria.entities import Chunk
from src.domain.bibliotecaria.chunking import chunkar_texto


def test_tdd_bib_10_chunking_texto_menor_que_1000():
    """TDDBIB-10: texto de 500 caracteres -> exatamente 1 chunk, posicao 1."""
    texto = "a" * 500
    chunks = chunkar_texto("obra-id", texto)
    assert len(chunks) == 1
    assert chunks[0].posicao == 1
    assert chunks[0].texto == texto


def test_tdd_bib_11_chunking_texto_exatamente_1000():
    """TDD-BIB-11: texto de 1000 caracteres -> exatamente 1 chunk, posicao 1."""
    texto = "a" * 1000
    chunks = chunkar_texto("obra-id", texto)
    assert len(chunks) == 1
    assert chunks[0].posicao == 1
    assert chunks[0].texto == texto


def test_tdd_bib_12_chunking_texto_maior_que_1000_com_overlap_150():
    """TDD-BIB-12: texto de 2500 caracteres -> >=2 chunks, posicao sem lacunas,
    overlap de exatamente 150 entre consecutivos, 100% coberto, ultimo <= 1000."""
    texto = "".join(chr(ord("a") + (i % 26)) for i in range(2500))
    chunks = chunkar_texto("obra-id", texto)
    assert len(chunks) >= 2
    # posicoes 1..N sem lacunas
    assert [c.posicao for c in chunks] == list(range(1, len(chunks) + 1))
    # overlap de exatamente 150 entre consecutivos
    for i in range(len(chunks) - 1):
        fim_chunk = chunks[i].texto[-150:]
        inicio_proximo = chunks[i + 1].texto[:150]
        assert fim_chunk == inicio_proximo
    # 100% do texto coberto (reconstituicao removendo sobreposicoes)
    reconstruido = chunks[0].texto
    for i in range(1, len(chunks)):
        reconstruido += chunks[i].texto[150:]
    assert reconstruido == texto
    # ultimo chunk <= 1000
    assert len(chunks[-1].texto) <= 1000
    # todos nao vazios (R-CH-04)
    for c in chunks:
        assert c.texto != ""


def test_tdd_bib_13_chunk_vetor_exatamente_1024_dimensoes():
    """TDD-BIB-13: vetor do chunk deve ter exatamente 1024 dims (R-CH-02)."""
    chunk = Chunk(
        obra_id="obra-id",
        texto="texto de teste",
        vetor=[0.0] * 1024,
        posicao=1,
        autor="Machado de Assis",
        obra="Dom Casmurro",
    )
    assert len(chunk.vetor) == 1024
    assert all(isinstance(v, float) for v in chunk.vetor)


def test_tdd_bib_13_chunk_vetor_dimensao_errada_e_invalida():
    """R-CH-02: vetor com dimensoes diferente de 1024 e invalido."""
    with pytest.raises(ValueError, match="1024"):
        Chunk(
            obra_id="obra-id",
            texto="texto de teste",
            vetor=[0.0] * 512,
            posicao=1,
        )


def test_tdd_bib_01_chunk_id_unico_por_obra_e_posicao():
    """R-CH-01: chunk_id unico por (obra_id, posicao); upsert idempotente."""
    c1 = Chunk(
        obra_id="obra-id",
        texto="texto um",
        vetor=[0.0] * 1024,
        posicao=1,
    )
    c2 = Chunk(
        obra_id="obra-id",
        texto="texto um atualizado",
        vetor=[0.0] * 1024,
        posicao=1,
    )
    assert c1.chunk_id == c2.chunk_id  # mesmo (obra_id, posicao) => mesmo id

    c3 = Chunk(
        obra_id="obra-id",
        texto="texto dois",
        vetor=[0.0] * 1024,
        posicao=2,
    )
    assert c3.chunk_id != c1.chunk_id


def test_tdd_bib_12_chunk_posicao_comeca_em_1_sem_lacunas():
    """R-CH-03: posicao começa em 1 e incrementa de 1 em 1 sem lacunas."""
    texto = "a" * 2500
    chunks = chunkar_texto("obra-id", texto)
    posicoes = [c.posicao for c in chunks]
    assert posicoes[0] == 1
    assert posicoes == list(range(1, len(chunks) + 1))
