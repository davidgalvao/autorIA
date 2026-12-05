"""Bootstrap da aplicação FastAPI.

Regras de camada (spec 00, Seção 3):
- entrypoints/ depende de application/;
- o wiring de adaptadores de infrastructure/ ocorre APENAS aqui, em main.py.

Ao iniciar, valida estritamente o .env (IPortoConfiguracao). Qualquer
variavel obrigatoria ausente impede a inicializacao do backend (AC-08).
"""

from pathlib import Path

from fastapi import FastAPI

from src.infrastructure.config.validator import carregar_configuracao, ConfiguracaoInvalida
from src.infrastructure.config.validator import Settings, VARIAVEIS_OBRIGATORIAS

# Raiz da aplicacao no container (WORKDIR=/app) / backend no host.
# backend/src/main.py -> parents[1] = backend/ (host) ou /app (container),
# onde o .env esta disponível (COPY da imagem ou env_file do compose).
CAMINHO_ENV = Path(__file__).resolve().parents[1] / ".env"

# Adaptadores (wiring de infraestrutura — acontece somente aqui).
from src.infrastructure.qdrant.adapter import QdrantVectorStore
from src.infrastructure.filesystem.adapter import FilesystemRepositorioObras
from src.infrastructure.nim.adapter import NIMAdapter
from src.infrastructure.http_client.client import HttpClientExterno
from src.infrastructure.pdf.adapter import PdfAdapter

# Casos de uso (application).
from src.application.bibliotecaria.use_cases import AnalisarPDF, CatalogarObra, ReindexarAcervo

# Routers de entrada (entrypoints).
from src.entrypoints.fastapi.routers.health import router as health_router


def _criar_app() -> FastAPI:
    # 1. Validacao estrita de .env (impede inicializacao com env invalido).
    variaveis = carregar_configuracao(str(CAMINHO_ENV))
    settings = Settings(variaveis)

    app = FastAPI(title="autorIA backend", version="1.0.0")

    # 2. Instancia adaptadores de infraestrutura a partir das variaveis validadas.
    qdrant = QdrantVectorStore(
        host=settings.required("QDRANT_HOST"),
        port=int(settings.required("QDRANT_PORT")),
        collection=settings.required("QDRANT_COLLECTION"),
    )
    repositorio_obras = FilesystemRepositorioObras()
    adaptador_nim = NIMAdapter(
        api_key=settings.required("NVIDIA_API_KEY"),
        base_url=settings.required("NVIDIA_BASE_URL"),
        embed_model=settings.required("NVIDIA_EMBED_MODEL"),
        catalog_model=settings.required("NVIDIA_CATALOG_MODEL"),
    )
    http_client = HttpClientExterno()
    adaptador_pdf = PdfAdapter()

    # 3. Garante colecao e índices no Qdrant.
    qdrant.criar_colecao(
        settings.required("QDRANT_COLLECTION"),
        int(settings.get("EMBED_DIM", "1024")),
    )
    qdrant.garantir_indices_matchtext(
        settings.required("QDRANT_COLLECTION"),
        ["autor", "obra", "area_conhecimento", "tema"],
    )

    # 4. Casos de uso (application) injetados com as portas (adaptadores de infra).
    analisar_pdf = AnalisarPDF(
        porto_extracao=adaptador_pdf,
        porto_detecta_isbn=adaptador_pdf,  # mesmo adaptador simplificado (stub)
        porto_catalogo=http_client,
        porto_isni=http_client,
        porto_sugerir=adaptador_nim,
    )
    catalogar_obra = CatalogarObra(
        porto_repositorio=repositorio_obras,
        porto_vetor=qdrant,
        porto_embedding=adaptador_nim,
    )
    reindexar_acervo = ReindexarAcervo(
        porto_repositorio=repositorio_obras,
        porto_vetor=qdrant,
        porto_embedding=adaptador_nim,
    )

    # 5. Routers de entrada.
    app.include_router(health_router)

    # Expõe casos de uso e settings no estado da app para uso dos routers.
    app.state.settings = settings
    app.state.analisar_pdf = analisar_pdf
    app.state.catalogar_obra = catalogar_obra
    app.state.reindexar_acervo = reindexar_acervo

    return app


app = _criar_app()
