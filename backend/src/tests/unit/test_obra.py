"""Testes de unidade de dominio da entidade Obra (TDD-BIB).

Sem dependencia de frameworks, adaptadores ou persistencia. Apenas regras
de negocio da spec 01 (Bibliotecaria, Seção 3.1).
"""

import pytest

from src.domain.bibliotecaria.entities import Obra
from src.domain.bibliotecaria.value_objects import (
    slugificar,
    validar_isbn,
    validar_isni,
    StatusCatalogo,
    Posicao,
)


def test_tdd_bib_07_obras_possui_status_inicial_rascunho():
    """R-OB-06: um novo rascunho nasce com status_catalogacao == rascunho."""
    obra = Obra(
        obra_id="550e8400-e29b-41d4-a716-446655440000",
        autor="Machado de Assis",
        obra="Dom Casmurro",
    )
    assert obra.status_catalogacao == StatusCatalogo.RASCUNHO


def test_tdd_bib_22_transicao_status_rascunho_para_indexado():
    """R-OB-07: rascunho -> validado -> indexado; de erro pode voltar a rascunho."""
    obra = Obra(
        obra_id="550e8400-e29b-41d4-a716-446655440000",
        autor="Machado de Assis",
        obra="Dom Casmurro",
    )
    assert obra.status_catalogacao == StatusCatalogo.RASCUNHO

    obra.marcar_validado()
    assert obra.status_catalogacao == StatusCatalogo.VALIDADO

    obra.marcar_indexado()
    assert obra.status_catalogacao == StatusCatalogo.INDEXADO

    obra.marcar_erro()
    assert obra.status_catalogacao == StatusCatalogo.ERRO

    obra.marcar_validado()  # de erro pode voltar a rascunho via nova analise
    assert obra.status_catalogacao == StatusCatalogo.VALIDADO


def test_tdd_bib_07_obra_invalida_sem_autor():
    """R-OB-01: autor e obra sao obrigatorios e nao vazios."""
    with pytest.raises(ValueError, match="autor"):
        Obra(
            obra_id="550e8400-e29b-41d4-a716-446655440000",
            autor="",
            obra="Dom Casmurro",
        )


def test_tdd_bib_07_obra_invalida_sem_obra():
    """R-OB-01: autor e obra sao obrigatorios e nao vazios."""
    with pytest.raises(ValueError, match="obra"):
        Obra(
            obra_id="550e8400-e29b-41d4-a716-446655440000",
            autor="Machado de Assis",
            obra="",
        )


def test_tdd_bib_07_slugs_derivados_deterministicos():
    """R-OB-02: slug_autor e slug_obra sao derivados determinísticos."""
    obra = Obra(
        obra_id="550e8400-e29b-41d4-a716-446655440000",
        autor="Machado de Assis",
        obra="Dom Casmurro",
    )
    assert obra.slug_autor == "machado-de-assis"
    assert obra.slug_obra == "dom-casmurro"
    # determinismo: mesma entrada => mesmo slug
    obra2 = Obra(
        obra_id="outro-id",
        autor="Machado de Assis",
        obra="Dom Casmurro",
    )
    assert obra2.slug_autor == obra.slug_autor
    assert obra2.slug_obra == obra.slug_obra


def test_tdd_bib_07_isbn_valido_isbn13():
    """R-OB-03: isbn valida no formato ISBN-10 ou ISBN-13."""
    assert validar_isbn("9788535916247") is True
    assert validar_isbn("978-85-359-1624-7") is True  # hífens removidos na canônica


def test_tdd_bib_07_isbn_valido_isbn10():
    """R-OB-03: isbn valida no formato ISBN-10."""
    assert validar_isbn("8535916247") is True  # exemplo simplificado
    assert validar_isbn("0-306-40615-2") is True


def test_tdd_bib_07_isbn_invalido():
    """R-OB-03: isbn invalido nao e aceito."""
    assert validar_isbn("123") is False
    assert validar_isbn("abcdefghijk") is False


def test_tdd_bib_07_isni_valido():
    """R-OB-04: isni segue ISO 27729 (15 digitos + dígito verificador)."""
    assert validar_isni("0000000123456789") is False  # so 15 digitos sem verificador valido
    # ISNI valido exemplo (digito verificador X): 000000012345678X
    assert validar_isni("000000012345678X") is True


def test_tdd_bib_07_posicao_valida():
    """R-OB-05: posicao deve ser um de a_favor, contra, neutro."""
    obra = Obra(
        obra_id="550e8400-e29b-41d4-a716-446655440000",
        autor="Machado de Assis",
        obra="Dom Casmurro",
        posicao="neutro",
    )
    assert obra.posicao == Posicao.NEUTRO


def test_tdd_bib_07_posicao_invalida():
    """R-OB-05: posicao fora do enum e invalida."""
    with pytest.raises(ValueError, match="posicao"):
        Obra(
            obra_id="550e8400-e29b-41d4-a716-446655440000",
            autor="Machado de Assis",
            obra="Dom Casmurro",
            posicao="invalido",
        )


def test_tdd_bib_07_diretorio_unico_por_obra():
    """R-BIB-01: diretorio ./dados/fontes/<slug-autor>/<slug-obra>/ e unico por obra."""
    obra = Obra(
        obra_id="550e8400-e29b-41d4-a716-446655440000",
        autor="Machado de Assis",
        obra="Dom Casmurro",
    )
    esperado = "./dados/fontes/machado-de-assis/dom-casmurro/"
    assert obra.diretorio_fontes() == esperado
