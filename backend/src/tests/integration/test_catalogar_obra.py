"""Testes de integracao do caso de uso CatalogarObraNoRag (Etapa 2).

Cenarios: TDD-BIB-08, 09, 14, 19, 22.
Usam stubs de IArquivoPort, IQdrantPort, IEmbeddingModel, IPdfExtractor.
"""

from datetime import datetime
from unittest.mock import Mock

import pytest

from src.application.bibliotecaria.use_cases import CatalogarObraNoRag
from src.domain.bibliotecaria.entities import Obra, StatusCatalogo
from src.domain.bibliotecaria.ports import (
    IArquivoPort,
    IQdrantPort,
    IEmbeddingModel,
    IPdfExtractor,
)


class _FakeArquivo(IArquivoPort):
    def __init__(self, salvar_pdf_ok=True, salvar_metadados_ok=True, ler_metadados=None):
        self.salvar_pdf_ok = salvar_pdf_ok
        self.salvar_metadados_ok = salvar_metadados_ok
        self.ler_metadados_val = ler_metadados or {}
        self.caminho_pdf_salvo = None
        self.caminho_metadados_salvo = None
        self.salvos = []

    def salvar_pdf(self, slug_autor, slug_obra, pdf_bytes):
        self.caminho_pdf_salvo = f"./dados/fontes/{slug_autor}/{slug_obra}/arquivo.pdf"
        self.salvos.append(("pdf", slug_autor, slug_obra))
        return self.caminho_pdf_salvo

    def salvar_metadados(self, slug_autor, slug_obra, metadados):
        self.caminho_metadados_salvo = f"./dados/fontes/{slug_autor}/{slug_obra}/metadados.json"
        self.salvos.append(("metadados", slug_autor, slug_obra))
        return self.caminho_metadados_salvo

    def ler_metadados(self, slug_autor, slug_obra):
        return self.ler_metadados_val

    def listar_acervo(self):
        return []

    def ler_pdf_arquivo(self, caminho_arquivo):
        return b"%PDF-1.4 fake"


class _FakeQdrant(IQdrantPort):
    def __init__(self, levantar_erro=False):
        self.levantar_erro = levantar_erro
        self.pontos = []
        self.colecao_garantida = False
        self.indices_criados = []

    def garantir_colecao(self, nome, dim):
        self.colecao_garantida = True
        self.colecao_dim = dim

    def criar_indices_matchtext(self, campos):
        self.indices_criados = list(campos)

    def upsert_pontos(self, pontos):
        if self.levantar_erro:
            raise ConnectionError("Qdrant indisponivel")
        self.pontos.extend(pontos)

    def buscar_por_texto(self, texto, filtros=None, limite=10):
        return list(self.pontos)[:limite]

    def deletar_colecao(self, nome):
        self.pontos = []

    def contar_pontos(self):
        return len(self.pontos)


class _FakeEmbedding(IEmbeddingModel):
    def __init__(self, vetor=None):
        self.vetor = vetor or [0.0] * 1024
        self.chamadas = []

    def gerar_vetor(self, texto):
        self.chamadas.append(texto)
        return list(self.vetor)

    @property
    def dimensao(self):
        return 1024


class _FakePdf(IPdfExtractor):
    def __init__(self, texto_completo):
        self.texto_completo = texto_completo

    def validar_pdf(self, arquivo_pdf):
        return {"valido": True, "motivo": None}

    def extrair_texto_paginas(self, arquivo_pdf, limite_paginas=10):
        return {"texto": self.texto_completo, "paginas_lidas": 1, "isbns_detectados": []}


def _obra_valida():
    return Obra(
        obra_id="550e8400-e29b-41d4-a716-446655440000",
        autor="Machado de Assis",
        obra="Dom Casmurro",
        ano=1899,
        isbn="9788535916247",
        status_catalogacao=StatusCatalogo.RASCUNHO,
    )


# ---------------- TDD-BIB-08: salvamento PDF + metadados em ./dados/fontes/<slug>/<slug>/ ----------------
def test_tdd_bib_08_salva_pdf_e_metadados_em_diretorio_slug():
    arquivo = _FakeArquivo()
    qdrant = _FakeQdrant()
    embed = _FakeEmbedding()
    pdf = _FakePdf(texto_completo="texto da obra de teste para indexacao")
    uc = CatalogarObraNoRag(arquivo, qdrant, embed, pdf)

    resultado = uc.executar(
        pdf_bytes=b"%PDF-1.4 fake",
        metadados_revisados=_obra_valida(),
    )

    assert resultado["slug_autor"] == "machado-de-assis"
    assert resultado["slug_obra"] == "dom-casmurro"
    assert arquivo.caminho_pdf_salvo == "./dados/fontes/machado-de-assis/dom-casmurro/arquivo.pdf"
    assert arquivo.caminho_metadados_salvo == "./dados/fontes/machado-de-assis/dom-casmurro/metadados.json"
    # gravacao em disco ANTES de indexacao (ordem de salvos: pdf depois metadados)
    assert arquivo.salvos[0][0] == "pdf"
    assert arquivo.salvos[1][0] == "metadados"


# ---------------- TDD-BIB-09: metadados incompletos (autor ou obra ausente) -> 422 ----------------
def test_tdd_bib_09_metadados_incompletos_levantam_excecao_422():
    arquivo = _FakeArquivo()
    qdrant = _FakeQdrant()
    embed = _FakeEmbedding()
    pdf = _FakePdf(texto_completo="texto")
    uc = CatalogarObraNoRag(arquivo, qdrant, embed, pdf)

    obra_sem_autor = _obra_valida()
    obra_sem_autor.autor = ""
    with pytest.raises(Exception, match="422|autor|obrigator"):
        uc.executar(pdf_bytes=b"%PDF-1.4 fake", metadados_revisados=obra_sem_autor)

    obra_sem_obra = _obra_valida()
    obra_sem_obra.obra = ""
    with pytest.raises(Exception, match="422|obra|obrigator"):
        uc.executar(pdf_bytes=b"%PDF-1.4 fake", metadados_revisados=obra_sem_obra)

    # nada gravado em disco
    assert arquivo.caminho_pdf_salvo is None


# ---------------- TDD-BIB-14: upsert Qdrant com payload completo ----------------
def test_tdd_bib_14_upsert_pontos_com_payload_completo():
    arquivo = _FakeArquivo()
    qdrant = _FakeQdrant()
    embed = _FakeEmbedding(vetor=[0.5] * 1024)
    texto = "a" * 2500  # gera mais de 1 chunk
    pdf = _FakePdf(texto_completo=texto)
    uc = CatalogarObraNoRag(arquivo, qdrant, embed, pdf)

    resultado = uc.executar(
        pdf_bytes=b"%PDF-1.4 fake",
        metadados_revisados=_obra_valida(),
    )

    assert resultado["chunks_indexados"] >= 1
    assert len(qdrant.pontos) >= 1
    for ponto in qdrant.pontos:
        assert ponto["id"] is not None  # chunk_id
        assert len(ponto["vetor"]) == 1024
        payload = ponto["payload"]
        for campo in ("obra_id", "autor", "obra", "ano", "isbn", "isni", "area_conhecimento", "tema", "posicao", "regiao", "resumo", "texto"):
            assert campo in payload, f"campo {pdo if False else campo} ausente no payload"


# ---------------- TDD-BIB-19: Qdrant down -> 503; gravacao em disco ja feita ----------------
def test_tdb_bib_19_qdrant_down_503_disco_ja_gravado():
    arquivo = _FakeArquivo()
    qdrant = _FakeQdrant(levantar_erro=True)
    embed = _FakeEmbedding()
    pdf = _FakePdf(texto_completo="texto da obra")
    uc = CatalogarObraNoRag(arquivo, qdrant, embed, pdf)

    with pytest.raises(Exception, match="503|Qdrant|indexacao"):
        uc.executar(
            pdf_bytes=b"%PDF-1.4 fake",
            metadados_revisados=_obra_valida(),
        )

    # gravacao em disco ja realizada mesmo com Qdrant down
    assert arquivo.caminho_pdf_salvo is not None
    assert arquivo.caminho_metadados_salvo is not None


# ---------------- TDD-BIB-15: índices MatchText em autor, obra, area_conhecimento, tema ----------------
def test_tdd_bib_15_indices_matchtext_funcionais():
    """TDD-BIB-15: índices MatchText criados nos 4 campos; busca retorna payload completo."""
    arquivo = _FakeArquivo()
    qdrant = _FakeQdrant()
    embed = _FakeEmbedding()
    pdf = _FakePdf(texto_completo="texto da obra")
    uc = CatalogarObraNoRag(arquivo, qdrant, embed, pdf)

    uc.executar(
        pdf_bytes=b"%PDF-1.4 fake",
        metadados_revisados=_obra_valida(),
    )

    # índices MatchText garantidos nos 4 campos
    assert "autor" in qdrant.indices_criados
    assert "obra" in qdrant.indices_criados
    assert "area_conhecimento" in qdrant.indices_criados
    assert "tema" in qdrant.indices_criados
    # busca por texto retorna pontos com payload completo
    pontos = qdrant.buscar_por_texto("Machado")
    assert len(pontos) >= 1
    for p in pontos:
        payload = p["payload"]
        for campo in ("obra_id", "autor", "obra", "ano", "isbn", "isni", "area_conhecimento", "tema", "posicao", "regiao", "resumo", "texto"):
            assert campo in payload, f"campo {campo} ausente no payload"


# ---------------- TDD-BIB-22: transicao status rascunho -> indexado ----------------
def test_tdb_bib_22_transicao_rascunho_para_indexado_apos_upsert():
    arquivo = _FakeArquivo()
    qdrant = _FakeQdrant()
    embed = _FakeEmbedding()
    pdf = _FakePdf(texto_completo="texto da obra")
    uc = CatalogarObraNoRag(arquivo, qdrant, embed, pdf)

    resultado = uc.executar(
        pdf_bytes=b"%PDF-1.4 fake",
        metadados_revisados=_obra_valida(),
    )

    assert resultado["status"] == "indexado"
