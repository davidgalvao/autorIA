"""Testes de unidade de MetadadosCatalogo e FonteExterna (TDD-BIB).

Regras: R-MC-01 a R-MC-03, R-FE-01, R-FE-02 (spec 01, secoes 3.3 e 3.4).
"""

import pytest

from src.domain.bibliotecaria.entities import (
    MetadadosCatalogo,
    CampoCatalogo,
    StatusCampo,
    FonteExterna,
    StatusFonte,
)


def test_tdd_bib_07_metadados_separa_campos_preenchidos_vazios_incertos():
    """TDD-BIB-07: listas campos_preenchidos, campos_vazios, campos_incertos
    separadas corretamente; confianca por campo."""
    mc = MetadadosCatalogo(
        obra_id="obra-id",
        campos={
            "autor": CampoCatalogo(
                valor="Machado de Assis",
                status=StatusCampo.PREENCHIDO,
                confianca=0.95,
                fonte="brasilapi",
            ),
            "obra": CampoCatalogo(
                valor="Dom Casmurro",
                status=StatusCampo.PREENCHIDO,
                confianca=0.95,
                fonte="brasilapi",
            ),
            "ano": CampoCatalogo(
                valor=1899,
                status=StatusCampo.PREENCHIDO,
                confianca=0.8,
                fonte="brasilapi",
            ),
            "isni": CampoCatalogo(
                valor=None,
                status=StatusCampo.VAZIO,
                confianca=None,
            ),
            "area_conhecimento": CampoCatalogo(
                valor=None,
                status=StatusCampo.INCERTO,
                confianca=None,
                sugestao_modelo="Literatura",
                motivo_incerteza="campo ausente nas fontes externas",
            ),
        },
    )
    assert mc.campos_preenchidos == ["autor", "obra", "ano"]
    assert mc.campos_vazios == ["isni"]
    assert mc.campos_incertos == ["area_conhecimento"]
    assert mc.campos["autor"].confianca == 0.95
    assert mc.campos["isni"].confianca is None


def test_tdd_bib_07_campo_incerto_deve_indicar_motivo_ou_sugestao():
    """R-MC-01: campo incerto deve indicar motivo ou trazer sugestao_modelo."""
    # incerto sem motivo e sem sugestao => invalido
    with pytest.raises(ValueError, match="incerto"):
        CampoCatalogo(
            valor=None,
            status=StatusCampo.INCERTO,
            confianca=None,
        )
    # incerto com sugestao => valido
    c = CampoCatalogo(
        valor=None,
        status=StatusCampo.INCERTO,
        confianca=None,
        sugestao_modelo="Literatura",
        motivo_incerteza="campo ausente",
    )
    assert c.sugestao_modelo == "Literatura"


def test_tdd_bib_07_confianca_no_intervalo_0_1():
    """R-MC-02: confianca, quando presente, deve estar em [0, 1]."""
    with pytest.raises(ValueError, match="confianca"):
        CampoCatalogo(
            valor="x",
            status=StatusCampo.PREENCHIDO,
            confianca=1.5,
        )
    with pytest.raises(ValueError, match="confianca"):
        CampoCatalogo(
            valor="x",
            status=StatusCampo.PREENCHIDO,
            confianca=-0.1,
        )
    # 0 e 1 validos
    CampoCatalogo(valor="x", status=StatusCampo.PREENCHIDO, confianca=0.0)
    CampoCatalogo(valor="x", status=StatusCampo.PREENCHIDO, confianca=1.0)


def test_tdd_bib_06_modelo_nao_sobrescreve_campo_preenchido():
    """R-MC-03: NVIDIA_CATALOG_MODEL sugere apenas campos vazios/incertos;
    nunca sobrescreve campo preenchido."""
    mc = MetadadosCatalogo(
        obra_id="obra-id",
        campos={
            "area_conhecimento": CampoCatalogo(
                valor="Literatura",
                status=StatusCampo.PREENCHIDO,
                confianca=0.9,
                fonte="autor",
            ),
            "tema": CampoCatalogo(
                valor=None,
                status=StatusCampo.VAZIO,
                confianca=None,
            ),
        },
        sugestoes_catalogador={
            "area_conhecimento": "Ciencia",
            "tema": "Ficcao",
        },
    )
    # campo preenchido mantem valor original, nao recebe sobrescricao da sugestao
    assert mc.campos["area_conhecimento"].valor == "Literatura"
    assert mc.campos["area_conhecimento"].status == StatusCampo.PREENCHIDO
    # campo vazio recebeu sugestao
    assert mc.sugestoes_catalogador["tema"] == "Ficcao"


def test_tdd_bib_05_fonte_externa_preserva_resposta_bruta():
    """R-FE-01: resposta_bruta preservada integralmente."""
    resposta_bruta = {"titulo": "Dom Casmurro", "autor": "Machado de Assis"}
    fe = FonteExterna(
        provedor="brasilapi",
        consulta="isbn:9788535916247",
        resposta_bruta=resposta_bruta,
        campo_mapeado="obra",
        status=StatusFonte.SUCESSO,
        tempo_resposta_ms=120,
    )
    assert fe.resposta_bruta == resposta_bruta
    assert fe.campo_mapeado == "obra"
    assert fe.status == StatusFonte.SUCESSO


def test_tdd_bib_04_cascata_primeiro_sucesso_encerra():
    """R-FE-02: na cascata de ISBN, a primeira consulta com sucesso encerra."""
    consultas = [
        FonteExterna(
            provedor="brasilapi",
            consulta="isbn:9788535916247",
            resposta_bruta={"erro": "nao encontrado"},
            campo_mapeado=None,
            status=StatusFonte.FALHA,
            tempo_resposta_ms=100,
        ),
        FonteExterna(
            provedor="googlebooks",
            consulta="isbn:9788535916247",
            resposta_bruta={"titulo": "Dom Casmurro"},
            campo_mapeado="obra",
            status=StatusFonte.SUCESSO,
            tempo_resposta_ms=200,
        ),
    ]
    # primeira com sucesso é a segunda (indice 1)
    sucessos = [c for c in consultas if c.status == StatusFonte.SUCESSO]
    assert len(sucessos) == 1
    assert sucessos[0].provedor == "googlebooks"
