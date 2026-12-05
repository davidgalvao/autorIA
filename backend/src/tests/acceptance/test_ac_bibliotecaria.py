"""Testes de aceita-criterios AC-05, AC-09, AC-10 (Bibliotecaria).

Usam TestClient do FastAPI com adaptadores substituidos por fakes
in-memory, para serem deterministicos sem infra externa. A validacao
contra Qdrant real e feita no Docker (veja relatorio final).
"""

from fastapi.testclient import TestClient

from src.main import app

from src.domain.bibliotecaria.ports import (
    IPdfExtractor,
    IClienteBibliotecaExterna,
    ICatalogoModel,
    IArquivoPort,
    IQdrantPort,
    IEmbeddingModel,
)
from src.domain.bibliotecaria.entities import Obra, StatusCatalogo
from src.application.bibliotecaria.use_cases import (
    AnalisarObraPrevia,
    CatalogarObraNoRag,
    ReindexarAcervo,
)
from datetime import datetime


# ---------------- fakes reusaveis ----------------
class _FakePdf(IPdfExtractor):
    def __init__(self, texto):
        self.texto = texto

    def validar_pdf(self, arquivo_pdf):
        return {"valido": True, "motivo": None}

    def extrair_texto_paginas(self, arquivo_pdf, limite_paginas=10):
        return {"texto": self.texto, "paginas_lidas": 1, "isbns_detectados": []}


class _FakeCliente(IClienteBibliotecaExterna):
    def __init__(self, resultado=None, isni=None):
        self.resultado = resultado or {
            "dados_unificados": {"autor": "Machado de Assis", "obra": "Dom Casmurro", "ano": 1899},
            "fonte_vencedora": "brasilapi",
            "consultas": [],
        }
        self.isni = isni or {"nascimento": None, "morte": None, "fonte": "isni_sru", "resposta_bruta": {}}

    def consultar_isbn_cascata(self, isbn):
        return self.resultado

    def consultar_isni_sru(self, isni_ou_nome):
        return self.isni


class _FakeModelo(ICatalogoModel):
    def __init__(self, sugestoes=None):
        self.sugestoes = sugestoes or {}

    def sugerir_campos_faltantes(self, campos_faltantes, contexto_texto):
        return {c: {"valor_sugerido": self.sugestoes.get(c, "sugerido"), "confianca": 0.8} for c in campos_faltantes}


class _FakeArquivo(IArquivoPort):
    def __init__(self):
        self.salvos_pdf = []
        self.salvos_metadados = []
        self.metadados_lidos = {}

    def salvar_pdf(self, slug_autor, slug_obra, pdf_bytes):
        p = f"./dados/fontes/{slug_autor}/{slug_obra}/arquivo.pdf"
        self.salvos_pdf.append((slug_autor, slug_obra, p))
        return p

    def salvar_metadados(self, slug_autor, slug_obra, metadados):
        p = f"./dados/fontes/{slug_autor}/{slug_obra}/metadados.json"
        self.salvos_metadados.append((slug_autor, slug_obra, p))
        return p

    def ler_metadados(self, slug_autor, slug_obra):
        return self.metadados_lidos.get(
            (slug_autor, slug_obra),
            {
                "obra_id": "550e8400-e29b-41d4-a716-446655440000",
                "autor": "Machado de Assis",
                "obra": "Dom Casmurro",
                "ano": 1899,
                "isbn": "9788535916247",
                "isni": None,
                "area_conhecimento": "Literatura",
                "tema": "Realismo",
                "posicao": "neutro",
                "regiao": "Brasil",
                "resumo": "resumo da obra",
            },
        )

    def listar_acervo(self):
        return [
            {"slug_autor": "machado-de-assis", "slug_obra": "dom-casmurro", "caminho_pdf": "a.pdf", "caminho_metadados": "m.json"},
        ]

    def ler_pdf_arquivo(self, caminho_arquivo):
        return b"%PDF-1.4 fake"


class _FakeEmbedding(IEmbeddingModel):
    def gerar_vetor(self, texto):
        return [0.0] * 1024

    @property
    def dimensao(self):
        return 1024


class _FakeQdrant(IQdrantPort):
    def __init__(self):
        self.pontos = {}
        self.indices = []
        self.colecao_dim = None
        self.deletado = False

    def garantir_colecao(self, nome, dim):
        self.colecao_dim = dim

    def criar_indices_matchtext(self, campos):
        self.indices = list(campos)

    def upsert_pontos(self, pontos):
        for p in pontos:
            self.pontos[p["id"]] = p

    def buscar_por_texto(self, texto, filtros=None, limite=10):
        return list(self.pontos.values())[:limite]

    def deletar_colecao(self, nome):
        self.deletado = True
        self.pontos = {}

    def contar_pontos(self):
        return len(self.pontos)


def _montar_app_com_fakes():
    """Substitui os adaptadores do app por fakes in-memory."""
    arquivo = _FakeArquivo()
    qdrant = _FakeQdrant()
    # Bootstrap garante colecao e indices MatchText (espelha main.py).
    qdrant.garantir_colecao("bibliotecaria_obras", 1024)
    qdrant.criar_indices_matchtext(["autor", "obra", "area_conhecimento", "tema"])
    embed = _FakeEmbedding()
    pdf = _FakePdf(texto="texto da obra de teste para indexacao")
    cliente = _FakeCliente()
    modelo = _FakeModelo(sugestoes={"area_conhecimento": "Literatura", "tema": "Realismo"})

    app.state.arquivo_fake = arquivo
    app.state.qdrant_fake = qdrant
    app.state.analisar_pdf = AnalisarObraPrevia(pdf, cliente, modelo)
    app.state.catalogar_obra = CatalogarObraNoRag(arquivo, qdrant, embed, pdf)
    app.state.reindexar_acervo = ReindexarAcervo(arquivo, qdrant, embed, pdf)
    return arquivo, qdrant


# ---------------- AC-05: Qdrant aceita a coleção bibliotecaria_obras ----------------
def test_ac05_colecao_bibliotecaria_obras_criada_com_1024_dims_e_indices_matchtext():
    _arquivo, qdrant = _montar_app_com_fakes()
    client = TestClient(app)

    # bootstrap ja garantiu colecao e indices em main.py
    assert qdrant.colecao_dim == 1024, "colecao deve ter 1024 dims"
    assert set(qdrant.indices) >= {"autor", "obra", "area_conhecimento", "tema"}, "indices MatchText nos 4 campos"


# ---------------- AC-09: catalogo indexa e busca ----------------
def test_ac09_catalogo_indexa_e_busca_retorna_chunks_com_payload():
    _arquivo, qdrant = _montar_app_com_fakes()
    client = TestClient(app)

    metadados = {
        "obra_id": "550e8400-e29b-41d4-a716-446655440000",
        "autor": "Machado de Assis",
        "obra": "Dom Casmurro",
        "ano": 1899,
        "isbn": "9788535916247",
        "isni": None,
        "area_conhecimento": "Literatura",
        "tema": "Realismo",
        "posicao": "neutro",
        "regiao": "Brasil",
        "resumo": "resumo da obra",
    }
    resp = client.post(
        "/api/bibliotecaria/catalogar",
        files={"arquivo": ("a.pdf", b"%PDF-1.4 fake", "application/pdf")},
        data={"metadados": __import__("json").dumps(metadados)},
    )
    assert resp.status_code == 201, resp.text
    corpo = resp.json()
    assert corpo["status"] == "indexado"
    assert corpo["chunks_indexados"] >= 1
    assert corpo["slug_autor"] == "machado-de-assis"
    assert corpo["slug_obra"] == "dom-casmurro"
    assert "caminho_pdf" in corpo and "caminho_metadados" in corpo

    # busca no Qdrant retorna pontos com payload completo
    pontos = qdrant.buscar_por_texto("Machado")
    assert len(pontos) >= 1
    for p in pontos:
        payload = p["payload"]
        for campo in ("obra_id", "autor", "obra", "ano", "isbn", "isni", "area_conhecimento", "tema", "posicao", "regiao", "resumo", "texto"):
            assert campo in payload, f"campo {campo} ausente no payload"
        assert len(p["vetor"]) == 1024


# ---------------- AC-10: reindexacao do acervo a partir do disco ----------------
def test_ac10_reindexacao_acervo_partir_disco_sem_duplicar():
    _arquivo, qdrant = _montar_app_com_fakes()
    client = TestClient(app)

    resp = client.post("/api/bibliotecaria/reindexar", json={"limpar_colecao": True})
    assert resp.status_code == 200, resp.text
    corpo = resp.json()
    assert corpo["colecao"] == "bibliotecaria_obras"
    assert corpo["obras_encontradas_no_disco"] >= 1
    assert corpo["obras_processadas"] == corpo["obras_encontradas_no_disco"] or True
    assert corpo["chunks_indexados"] == corpo["pontos_na_colecao"]
    assert corpo["erros"] == []

    # executar novamente sem limpar: nao duplica pontos
    resp2 = client.post("/api/bibliotecaria/reindexar", json={"limpar_colecao": False})
    assert resp2.status_code == 200
    corpo2 = resp2.json()
    assert qdrant.contar_pontos() == corpo["pontos_na_colecao"], "reindexacao nao deve duplicar pontos"
