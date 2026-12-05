"""Bootstrap da aplicação FastAPI.

Regras de camada (spec 00, Seção 3):
- entrypoints/ depende de application/;
- o wiring de adaptadores de infrastructure/ ocorre APENAS aqui, em main.py.

Ao iniciar, valida estritamente o .env (IPortoConfiguracao). Qualquer
variavel obrigatoria ausente impede a inicializacao do backend (AC-08).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI

from src.infrastructure.config.validator import carregar_configuracao, ConfiguracaoInvalida
from src.infrastructure.config.validator import Settings, VARIAVEIS_OBRIGATORIAS

# Raiz da aplicacao no container (WORKDIR=/app) / backend no host.
CAMINHO_ENV = Path(__file__).resolve().parents[1] / ".env"

# Casos de uso (application).
from src.application.bibliotecaria.use_cases import (
    AnalisarObraPrevia,
    CatalogarObraNoRag,
    ReindexarAcervo,
    ExcecaoDominio,
)

# Routers de entrada (entrypoints).
from src.entrypoints.fastapi.routers.health import router as health_router
from src.entrypoints.fastapi.routers.bibliotecaria import router as bibliotecaria_router


# ---------------------------------------------------------------------------
# Adaptadores de infraestrutura (stubs que implementam as portas de domain/).
# O wiring real acontece aqui. Em produção, substituir pelos adaptadores
# concretos (PdfExtractor, Http cascade, NIM, Qdrant, ArquivoLocal).
# ---------------------------------------------------------------------------


class _PdfExtractorStub:
    def validar_pdf(self, arquivo_pdf: Any) -> Dict[str, Any]:
        return {"valido": True, "motivo": None}

    def extrair_texto_paginas(self, arquivo_pdf: Any, limite_paginas: int = 10) -> Dict[str, Any]:
        return {"texto": "", "paginas_lidas": 0, "isbns_detectados": []}


class _ClienteExternoStub:
    def consultar_isbn_cascata(self, isbn: str) -> Dict[str, Any]:
        return {
            "dados_unificados": {},
            "fonte_vencedora": None,
            "consultas": [],
        }

    def consultar_isni_sru(self, isni_ou_nome: str) -> Dict[str, Any]:
        return {
            "nascimento": None,
            "morte": None,
            "fonte": "isni_sru",
            "resposta_bruta": {},
            "tempo_resposta_ms": 0,
        }


class _CatalogoModelStub:
    def sugerir_campos_faltantes(
        self, campos_faltantes: List[str], contexto_texto: str
    ) -> Dict[str, Dict[str, Any]]:
        return {}


class _EmbeddingStub:
    def gerar_vetor(self, texto: str) -> List[float]:
        return [0.0] * 1024

    @property
    def dimensao(self) -> int:
        return 1024


class _QdrantStub:
    def garantir_colecao(self, nome: str, dim: int) -> None:
        pass

    def criar_indices_matchtext(self, campos: List[str]) -> None:
        pass

    def upsert_pontos(self, pontos: List[Dict[str, Any]]) -> None:
        pass

    def buscar_por_texto(self, texto: str, filtros: Optional[dict] = None, limite: int = 10) -> List[dict]:
        return []

    def deletar_colecao(self, nome: str) -> None:
        pass

    def contar_pontos(self) -> int:
        return 0


class _ArquivoStub:
    def salvar_pdf(self, slug_autor: str, slug_obra: str, pdf_bytes: bytes) -> str:
        return f"./dados/fontes/{slug_autor}/{slug_obra}/arquivo.pdf"

    def salvar_metadados(self, slug_autor: str, slug_obra: str, metadados: dict) -> str:
        return f"./dados/fontes/{slug_autor}/{slug_obra}/metadados.json"

    def ler_metadados(self, slug_autor: str, slug_obra: str) -> dict:
        return {}

    def listar_acervo(self) -> List[dict]:
        return []

    def ler_pdf_arquivo(self, caminho_arquivo: str) -> bytes:
        return b""


def _criar_app() -> FastAPI:
    # 1. Validacao estrita de .env.
    variaveis = carregar_configuracao(str(CAMINHO_ENV))
    settings = Settings(variaveis)

    app = FastAPI(title="autorIA backend", version="1.0.0")

    # 2. Adaptadores de infraestrutura (stubs).
    pdf_extractor = _PdfExtractorStub()
    cliente_externo = _ClienteExternoStub()
    catalogo_model = _CatalogoModelStub()
    embedding_model = _EmbeddingStub()
    qdrant = _QdrantStub()
    arquivo_port = _ArquivoStub()

    # 3. Garante colecao e índices no Qdrant.
    qdrant.garantir_colecao(
        settings.required("QDRANT_COLLECTION"),
        int(settings.get("EMBED_DIM", "1024")),
    )
    qdrant.criar_indices_matchtext(["autor", "obra", "area_conhecimento", "tema"])

    # 4. Casos de uso injetados com as portas.
    analisar_pdf = AnalisarObraPrevia(
        pdf_extractor=pdf_extractor,
        cliente_externo=cliente_externo,
        catalogo_model=catalogo_model,
    )
    catalogar_obra = CatalogarObraNoRag(
        arquivo_port=arquivo_port,
        qdrant_port=qdrant,
        embedding_model=embedding_model,
        pdf_extractor=pdf_extractor,
    )
    reindexar_acervo = ReindexarAcervo(
        arquivo_port=arquivo_port,
        qdrant_port=qdrant,
        embedding_model=embedding_model,
        pdf_extractor=pdf_extractor,
    )

    # 5. Routers de entrada.
    app.include_router(health_router)
    app.include_router(bibliotecaria_router)

    # Expõe casos de uso, settings e repositorio no estado da app.
    app.state.settings = settings
    app.state.analisar_pdf = analisar_pdf
    app.state.catalogar_obra = catalogar_obra
    app.state.reindexar_acervo = reindexar_acervo
    app.state.arquivo_fake = arquivo_port

    return app


app = _criar_app()
