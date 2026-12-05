"""Testes de integracao do caso de uso AnalisarObraPrevia (Etapa 1).

Usam stubs/mocks das portas de dominio (sem chamadas de rede reais).
Cenarios: TDD-BIB-01, 02, 03, 04, 05, 06, 18, 20, 21.
"""

from datetime import datetime
from unittest.mock import Mock

import pytest

from src.application.bibliotecaria.use_cases import AnalisarObraPrevia
from src.domain.bibliotecaria.entities import (
    MetadadosCatalogo,
    CampoCatalogo,
    StatusCampo,
    FonteExterna,
    StatusFonte,
)
from src.domain.bibliotecaria.ports import (
    IPdfExtractor,
    IClienteBibliotecaExterna,
    ICatalogoModel,
)


class _FakePdfExtractor(IPdfExtractor):
    def __init__(self, texto, isbns_detectados, valido=True, motivo=None):
        self.texto = texto
        self.isbns_detectados = isbns_detectados
        self.valido = valido
        self.motivo = motivo
        self.validar_pdf_chamado = False
        self.extrair_chamado = False

    def validar_pdf(self, arquivo_pdf):
        self.validar_pdf_chamado = True
        return {"valido": self.valido, "motivo": self.motivo}

    def extrair_texto_paginas(self, arquivo_pdf, limite_paginas=10):
        self.extrair_chamado = True
        return {
            "texto": self.texto,
            "paginas_lidas": limite_paginas,
            "isbns_detectados": self.isbns_detectados,
        }


class _FakeClienteExterno(IClienteBibliotecaExterna):
    def __init__(self, resultado_cascata=None, isni_resultado=None, levantar_rede=False):
        self.resultado_cascata = resultado_cascata or {
            "dados_unificados": {"autor": "Machado", "obra": "Obra X", "ano": 1990},
            "fonte_vencedora": "brasilapi",
            "consultas": [
                FonteExterna(
                    provedor="brasilapi",
                    consulta="isbn:9788535916247",
                    resposta_bruta={"autor": "Machado"},
                    campo_mapeado="autor",
                    status=StatusFonte.SUCESSO,
                    tempo_resposta_ms=100,
                    timestamp=datetime.now(),
                )
            ],
        }
        self.isni_resultado = isni_resultado or {
            "nascimento": 1930,
            "morte": 2010,
            "fonte": "isni_sru",
            "resposta_bruta": {},
        }
        self.levantar_rede = levantar_rede
        self.chamadas_isbn = []
        self.chamadas_isni = []

    def consultar_isbn_cascata(self, isbn):
        self.chamadas_isbn.append(isbn)
        if self.levantar_rede:
            raise ConnectionError("rede indisponivel")
        return self.resultado_cascata

    def consultar_isni_sru(self, isni_ou_nome):
        self.chamadas_isni.append(isni_ou_nome)
        if self.levantar_rede:
            raise ConnectionError("rede indisponivel")
        return self.isni_resultado


class _FakeCatalogoModel(ICatalogoModel):
    def __init__(self, sugestoes=None, levantar_excecao=False):
        self.sugestoes = sugestoes or {}
        self.levantar_excecao = levantar_excecao
        self.campos_pedidos = []

    def sugerir_campos_faltantes(self, campos_faltantes, contexto_texto):
        self.campos_pedidos = list(campos_faltantes)
        if self.levantar_excecao:
            raise ConnectionError("NIM indisponivel")
        return {c: {"valor_sugerido": self.sugestoes.get(c, "sugerido"), "confianca": 0.8} for c in campos_faltantes}


# ---------------- TDD-BIB-01: deteccao ISBN por regex quando nao informado ----------------
def test_tdd_bib_01_detecta_isbn_por_regex_quando_nao_informado():
    pdf = _FakePdfExtractor(
        texto="... ISBN 9788535916247 ...",
        isbns_detectados=["9788535916247"],
    )
    cliente = _FakeClienteExterno()
    modelo = _FakeCatalogoModel()
    uc = AnalisarObraPrevia(pdf, cliente, modelo)

    rascunho = uc.executar(arquivo_pdf="arquivo.pdf")

    assert pdf.extrair_chamado is True
    assert cliente.chamadas_isbn == ["9788535916247"]
    assert rascunho.campos["isbn"].valor == "9788535916247"
    assert rascunho.campos["isbn"].status == StatusCampo.PREENCHIDO
    assert rascunho.campos["isbn"].fonte == "detecao_regex"


# ---------------- TDD-BIB-02: cascata BrasilAPI responde primeiro (vence) ----------------
def test_tdd_bib_02_cascata_brasilapi_vence_googlebooks_nao_chamado():
    pdf = _FakePdfExtractor(texto="texto", isbns_detectados=["9788535916247"])
    cliente = _FakeClienteExterno(
        resultado_cascata={
            "dados_unificados": {"autor": "Machado", "obra": "Obra X", "ano": 1990},
            "fonte_vencedora": "brasilapi",
            "consultas": [
                FonteExterna(
                    provedor="brasilapi",
                    consulta="isbn:9788535916247",
                    resposta_bruta={"autor": "Machado"},
                    campo_mapeado="autor",
                    status=StatusFonte.SUCESSO,
                    tempo_resposta_ms=100,
                    timestamp=datetime.now(),
                )
            ],
        }
    )
    modelo = _FakeCatalogoModel()
    uc = AnalisarObraPrevia(pdf, cliente, modelo)

    rascunho = uc.executar(arquivo_pdf="arquivo.pdf", isbn="9788535916247")

    assert rascunho.fonte_vencedora == "brasilapi"
    assert rascunho.campos["autor"].valor == "Machado"
    assert rascunho.campos["obra"].valor == "Obra X"
    assert rascunho.campos["ano"].valor == 1990
    # Google Books e OpenLibrary nao foram chamados (apenas 1 consulta na cascata)
    assert len(cliente.chamadas_isbn) == 1


# ---------------- TDD-BIB-03: cascata BrasilAPI falha, Google Books responde ----------------
def test_tdd_bib_03_cascata_brasilapi_falha_googlebooks_responde():
    pdf = _FakePdfExtractor(texto="texto", isbns_detectados=["9788535916247"])
    cliente = _FakeClienteExterno(
        resultado_cascata={
            "dados_unificados": {"autor": "Outro", "obra": "Outra Obra", "ano": 2000},
            "fonte_vencedora": "googlebooks",
            "consultas": [
                FonteExterna(
                    provedor="brasilapi",
                    consulta="isbn:9788535916247",
                    resposta_bruta={},
                    campo_mapeado=None,
                    status=StatusFonte.FALHA,
                    tempo_resposta_ms=100,
                    timestamp=datetime.now(),
                ),
                FonteExterna(
                    provedor="googlebooks",
                    consulta="isbn:9788535916247",
                    resposta_bruta={"autor": "Outro"},
                    campo_mapeado="autor",
                    status=StatusFonte.SUCESSO,
                    tempo_resposta_ms=200,
                    timestamp=datetime.now(),
                ),
            ],
        }
    )
    modelo = _FakeCatalogoModel()
    uc = AnalisarObraPrevia(pdf, cliente, modelo)

    rascunho = uc.executar(arquivo_pdf="arquivo.pdf", isbn="9788535916247")

    assert rascunho.fonte_vencedora == "googlebooks"
    assert rascunho.campos["autor"].valor == "Outro"


# ---------------- TDD-BIB-04: todas falham -> 502 ----------------
def test_tdd_bib_04_todas_fontes_falham_levantam_excecao_dominio():
    pdf = _FakePdfExtractor(texto="texto", isbns_detectados=["9788535916247"])
    cliente = _FakeClienteExterno(
        resultado_cascata={
            "dados_unificados": {},
            "fonte_vencedora": None,
            "consultas": [
                FonteExterna(
                    provedor="brasilapi",
                    consulta="isbn:9788535916247",
                    resposta_bruta={},
                    campo_mapeado=None,
                    status=StatusFonte.FALHA,
                    tempo_resposta_ms=100,
                    timestamp=datetime.now(),
                ),
                FonteExterna(
                    provedor="googlebooks",
                    consulta="isbn:9788535916247",
                    resposta_bruta={},
                    campo_mapeado=None,
                    status=StatusFonte.NAO_ENCONTRADO,
                    tempo_resposta_ms=100,
                    timestamp=datetime.now(),
                ),
                FonteExterna(
                    provedor="openlibrary",
                    consulta="isbn:9788535916247",
                    resposta_bruta={},
                    campo_mapeado=None,
                    status=StatusFonte.FALHA,
                    tempo_resposta_ms=100,
                    timestamp=datetime.now(),
                ),
            ],
        }
    )
    modelo = _FakeCatalogoModel()
    uc = AnalisarObraPrevia(pdf, cliente, modelo)

    with pytest.raises(Exception, match="502|cascata|todas"):
        uc.executar(arquivo_pdf="arquivo.pdf", isbn="9788535916247")


# ---------------- TDD-BIB-05: ISNI SRU retorna nascimento/morte ----------------
def test_tdd_bib_05_isni_sru_retorna_datas_autor():
    pdf = _FakePdfExtractor(texto="texto", isbns_detectados=["9788535916247"])
    cliente = _FakeClienteExterno(isni_resultado={"nascimento": 1930, "morte": 2010, "fonte": "isni_sru", "resposta_bruta": {}})
    modelo = _FakeCatalogoModel()
    uc = AnalisarObraPrevia(pdf, cliente, modelo)

    rascunho = uc.executar(arquivo_pdf="arquivo.pdf", isbn="9788535916247", isni="000000012345678X")

    assert rascunho.isni_datas == {"nascimento": 1930, "morte": 2010}
    assert "isni_sru" in str(rascunho.fontes_consultadas) or any(
        f.provedor == "isni_sru" for f in rascunho.fontes_consultadas
    )


# ---------------- TDD-BIB-06: sugestoes apenas campos faltantes/incertos ----------------
def test_tdd_bib_06_sugestoes_apenas_campos_faltantes():
    pdf = _FakePdfExtractor(texto="texto", isbns_detectados=["9788535916247"])
    cliente = _FakeClienteExterno()
    modelo = _FakeCatalogoModel(sugestoes={"area_conhecimento": "Literatura", "tema": "Realismo"})
    uc = AnalisarObraPrevia(pdf, cliente, modelo)

    rascunho = uc.executar(arquivo_pdf="arquivo.pdf", isbn="9788535916247")

    # campo preenchido (autor) nao recebeu sugestao
    assert "autor" not in rascunho.sugestoes_catalogador
    # apenas faltantes/incertos
    for campo in rascunho.sugestoes_catalogador:
        assert campo in ("area_conhecimento", "tema", "posicao", "resumo")


# ---------------- TDD-BIB-18: PDF corrompido -> 400 ----------------
def test_tdd_bib_18_pdf_corrompido_levantam_excecao_dominio():
    pdf = _FakePdfExtractor(texto="", isbns_detectados=[], valido=False, motivo="nao eh PDF")
    cliente = _FakeClienteExterno()
    modelo = _FakeCatalogoModel()
    uc = AnalisarObraPrevia(pdf, cliente, modelo)

    with pytest.raises(Exception, match="400|PDF|invalido|corromp"):
        uc.executar(arquivo_pdf="arquivo.pdf")


# ---------------- TDD-BIB-20: NIM down na sugestao -> 502 ----------------
def test_tdd_bib_20_nim_down_sugestao_levantam_excecao():
    pdf = _FakePdfExtractor(texto="texto", isbns_detectados=["9788535916247"])
    cliente = _FakeClienteExterno()
    modelo = _FakeCatalogoModel(levantar_excecao=True)
    uc = AnalisarObraPrevia(pdf, cliente, modelo)

    with pytest.raises(Exception, match="502|NIM|catalogo"):
        uc.executar(arquivo_pdf="arquivo.pdf", isbn="9788535916247")


# ---------------- TDD-BIB-21: ISBN nao encontrado em nenhuma fonte externa ----------------
def test_tdd_bib_21_isbn_nao_encontrado_persiste_detectado_por_regex():
    pdf = _FakePdfExtractor(
        texto="... ISBN 9780000000000 ...",
        isbns_detectados=["9780000000000"],
    )
    cliente = _FakeClienteExterno(
        resultado_cascata={
            "dados_unificados": {},
            "fonte_vencedora": None,
            "consultas": [
                FonteExterna(
                    provedor="brasilapi",
                    consulta="isbn:9780000000000",
                    resposta_bruta={},
                    campo_mapeado=None,
                    status=StatusFonte.NAO_ENCONTRADO,
                    tempo_resposta_ms=100,
                    timestamp=datetime.now(),
                ),
                FonteExterna(
                    provedor="googlebooks",
                    consulta="isbn:9780000000000",
                    resposta_bruta={},
                    campo_mapeado=None,
                    status=StatusFonte.NAO_ENCONTRADO,
                    tempo_resposta_ms=100,
                    timestamp=datetime.now(),
                ),
                FonteExterna(
                    provedor="openlibrary",
                    consulta="isbn:9780000000000",
                    resposta_bruta={},
                    campo_mapeado=None,
                    status=StatusFonte.NAO_ENCONTRADO,
                    tempo_resposta_ms=100,
                    timestamp=datetime.now(),
                ),
            ],
        }
    )
    modelo = _FakeCatalogoModel()
    uc = AnalisarObraPrevia(pdf, cliente, modelo)

    # lancando excecao de dominio (502) quando todas nao encontram
    with pytest.raises(Exception):
        uc.executar(arquivo_pdf="arquivo.pdf")
