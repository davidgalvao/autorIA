"""Testes de integracao do caso de uso ReindexarAcervo.

Cenarios: TDD-BIB-16 (idempotencia, sem duplicar pontos), TDD-BIB-17 (limpar_colecao).
"""

from src.application.bibliotecaria.use_cases import ReindexarAcervo
from src.domain.bibliotecaria.ports import IArquivoPort, IQdrantPort, IEmbeddingModel, IPdfExtractor


class _FakeArquivoReindex(IArquivoPort):
    def __init__(self, obras, metadados_por_obra, texto_por_obra):
        self.obras = obras
        self.metadados_por_obra = metadados_por_obra
        self.texto_por_obra = texto_por_obra

    def listar_acervo(self):
        return list(self.obras)

    def ler_metadados(self, slug_autor, slug_obra):
        return self.metadados_por_obra[(slug_autor, slug_obra)]

    def ler_pdf_arquivo(self, caminho_arquivo):
        return b"%PDF-1.4 fake"


class _FakeEmbed(IEmbeddingModel):
    def gerar_vetor(self, texto):
        return [0.0] * 1024

    @property
    def dimensao(self):
        return 1024


class _FakePdf(IPdfExtractor):
    def __init__(self, texto_por_obra):
        self.texto_por_obra = texto_por_obra

    def validar_pdf(self, arquivo_pdf):
        return {"valido": True, "motivo": None}

    def extrair_texto_paginas(self, arquivo_pdf, limite_paginas=10):
        for (sa, so), texto in self.texto_por_obra.items():
            if f"{sa}/{so}" in arquivo_pdf:
                return {"texto": texto, "paginas_lidas": 1, "isbns_detectados": []}
        return {"texto": "", "paginas_lidas": 0, "isbns_detectados": []}


class _FakeQdrantReindex(IQdrantPort):
    def __init__(self):
        self.pontos = {}  # chunk_id -> ponto (idempotente por id)
        self.deletado = False
        self.colecao_garantida = False
        self.colecao_dim = None
        self.indices_criados = []

    def garantir_colecao(self, nome, dim):
        self.colecao_garantida = True
        self.colecao_nome = nome
        self.colecao_dim = dim

    def criar_indices_matchtext(self, campos):
        self.indices_criados = list(campos)

    def upsert_pontos(self, pontos):
        for p in pontos:
            self.pontos[p["id"]] = p  # idempotente por chunk_id

    def buscar_por_texto(self, texto, filtros=None, limite=10):
        return []

    def deletar_colecao(self, nome):
        self.deletado = True
        self.pontos = {}

    def contar_pontos(self):
        return len(self.pontos)


def _obras_texto():
    obras = [
        {"slug_autor": "machado-de-assis", "slug_obra": "dom-casmurro", "caminho_pdf": "./dados/fontes/machado-de-assis/dom-casmurro/a.pdf", "caminho_metadados": "m.json"},
        {"slug_autor": "jose-saramago", "slug_obra": "ensaios-sobre-cegueira", "caminho_pdf": "./dados/fontes/jose-saramago/ensaios-sobre-cegueira/b.pdf", "caminho_metadados": "m.json"},
    ]
    metadados = {
        ("machado-de-assis", "dom-casmurro"): {
            "obra_id": "obra-machado",
            "autor": "Machado de Assis",
            "obra": "Dom Casmurro",
            "ano": 1899,
            "isbn": "9788535916247",
            "isni": None,
            "area_conhecimento": "Literatura",
            "tema": "Realismo",
            "posicao": "neutro",
            "regiao": "Brasil",
            "resumo": "resumo",
        },
        ("jose-saramago", "ensaios-sobre-cegueira"): {
            "obra_id": "obra-saramago",
            "autor": "Jose Saramago",
            "obra": "Ensaio sobre a Cegueira",
            "ano": 1995,
            "isbn": None,
            "isni": None,
            "area_conhecimento": "Literatura",
            "tema": "Distopia",
            "posicao": "neutro",
            "regiao": "Portugal",
            "resumo": "resumo",
        },
    }
    texto_por_obra = {
        ("machado-de-assis", "dom-casmurro"): "a" * 2500,
        ("jose-saramago", "ensaios-sobre-cegueira"): "b" * 1200,
    }
    return obras, metadados, texto_por_obra


# ---------------- TDD-BIB-16: reindexar acervo inteiro, idempotente (sem duplicar) ----------------
def test_tdd_bib_16_reindexar_idempotente_sem_duplicar_pontos():
    obras, metadados, texto_por_obra = _obras_texto()
    arquivo = _FakeArquivoReindex(obras, metadados, texto_por_obra)
    qdrant = _FakeQdrantReindex()
    uc = ReindexarAcervo(arquivo, qdrant, _FakeEmbed(), _FakePdf(texto_por_obra))

    estat1 = uc.executar(limpar_colecao=False)
    pontos1 = qdrant.contar_pontos()
    assert estat1["obras_encontradas_no_disco"] == 2
    assert estat1["obras_processadas"] == 2
    assert pontos1 == estat1["chunks_indexados"]
    assert estat1["erros"] == []

    # executar novamente: nao deve duplicar (upsert idempotente por chunk_id)
    estat2 = uc.executar(limpar_colecao=False)
    pontos2 = qdrant.contar_pontos()
    assert pontos2 == pontos1  # mesma quantidade, nao duplicou
    assert estat2["chunks_indexados"] == estat1["chunks_indexados"]


# ---------------- TDD-BIB-17: reindexacao com limpeza de colecao ----------------
def test_tdd_bib_17_reindexar_com_limpar_colecao():
    obras, metadados, texto_por_obra = _obras_texto()
    # so uma obra para simplificar
    obras = [obras[0]]
    metadados = {k: v for k, v in metadados.items() if k == ("machado-de-assis", "dom-casmurro")}
    texto_por_obra = {k: v for k, v in texto_por_obra.items() if k == ("machado-de-assis", "dom-casmurro")}
    arquivo = _FakeArquivoReindex(obras, metadados, texto_por_obra)
    qdrant = _FakeQdrantReindex()
    uc = ReindexarAcervo(arquivo, qdrant, _FakeEmbed(), _FakePdf(texto_por_obra))

    estat = uc.executar(limpar_colecao=True)

    assert qdrant.deletado is True
    assert qdrant.colecao_garantida is True
    assert qdrant.colecao_dim == 1024
    assert "autor" in qdrant.indices_criados
    assert "obra" in qdrant.indices_criados
    assert "area_conhecimento" in qdrant.indices_criados
    assert "tema" in qdrant.indices_criados
    assert estat["obras_encontradas_no_disco"] == 1
    assert estat["pontos_na_colecao"] == estat["chunks_indexados"]
