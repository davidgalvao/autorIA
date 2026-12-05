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
from src.application.roteirizacao.use_cases import (
    AtualizarUnidade,
    CriarCapitulo,
    CriarRoteiro,
    CriarUnidade,
    ExcluirUnidade,
    LerCapitulo,
    LerRoteiro,
    LerUnidade,
    ListarRoteiros,
    ProximaUnidadePendente,
)

# Casos de uso de EstudioEscrita.
from src.application.estudio_escrita.prompt_engine import PromptEngine
from src.application.estudio_escrita.use_cases import (
    GerarUnidade,
    ProximaUnidadePendente as EstudioProximaUnidadePendente,
    RevisarTrecho,
    listar_modelos,
)
from src.domain.estudio_escrita.entities import QualityGateResultado, SessaoEscrita
from src.domain.estudio_escrita.excecoes import UnidadeNaoEncontrada
from src.domain.estudio_escrita.quality_gate import QualityGate
from src.domain.estudio_escrita.ports import (
    IPortoBuscaSemantica,
    IPortoGeradorTextoStreaming,
    IPortoQualityGate,
    IPortoRevisaoCirurgica,
    IPortoRepositorioUnidadesGeradas,
)

# Routers de entrada (entrypoints).
from src.entrypoints.fastapi.routers.health import router as health_router
from src.entrypoints.fastapi.routers.bibliotecaria import router as bibliotecaria_router
from src.entrypoints.fastapi.routers.roteirizacao import router as roteirizacao_router
from src.entrypoints.fastapi.routers.estudio_escrita import router as estudio_escrita_router

# Adaptadores de infraestrutura.
from src.infrastructure.filesystem.roteiro_adapter import RoteiroArquivoAdapter
from src.infrastructure.filesystem.serializador import SerializadorUnidadeYamlMd
from src.infrastructure.filesystem.validador import ValidadorEstruturaUnidade
from src.infrastructure.filesystem.gerado_adapter import GeradoArquivoAdapter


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

    # ------------------------------------------------------------------
    # Adaptadores de infraestrutura do contexto Roteirizacao (filesystem).
    # ------------------------------------------------------------------
    diretorio_roteiros = settings.get("ROTEIROS_DIR", "./dados/roteiros")
    roteiro_adapter = RoteiroArquivoAdapter(diretorio_raiz=diretorio_roteiros)
    serializador_unidade = SerializadorUnidadeYamlMd()
    validador_unidade = ValidadorEstruturaUnidade()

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

    # Casos de uso de Roteirizacao.
    criar_roteiro = CriarRoteiro(
        porto_leitor=roteiro_adapter, porto_escritor=roteiro_adapter
    )
    listar_roteiros = ListarRoteiros(porto_leitor=roteiro_adapter)
    ler_roteiro = LerRoteiro(porto_leitor=roteiro_adapter)
    criar_capitulo = CriarCapitulo(porto_escritor=roteiro_adapter)
    ler_capitulo = LerCapitulo(porto_leitor=roteiro_adapter)
    criar_unidade = CriarUnidade(
        porto_escritor=roteiro_adapter,
        porto_serializador=serializador_unidade,
        porto_validador=validador_unidade,
    )
    ler_unidade = LerUnidade(porto_leitor=roteiro_adapter)
    atualizar_unidade = AtualizarUnidade(
        porto_escritor=roteiro_adapter,
        porto_serializador=serializador_unidade,
        porto_validador=validador_unidade,
        porto_leitor=roteiro_adapter,
    )
    excluir_unidade = ExcluirUnidade(
        porto_escritor=roteiro_adapter, porto_leitor=roteiro_adapter
    )
    proxima_unidade_pendente = ProximaUnidadePendente(
        porto_leitor=roteiro_adapter
    )

    # ------------------------------------------------------------------
    # Casos de uso de EstudioEscrita (streaming SSE + quality gate).
    # ------------------------------------------------------------------
    class _EstudioLeitorAdapter:
        """Adapta RoteiroArquivoAdapter (ler_unidade com capitulo_id) para a
        interface de EstudioEscrita (ler_unidade(roteiro_id, unidade_id))."""

        def __init__(self, roteiro_adapter):
            self._ra = roteiro_adapter

        def ler_unidade(self, roteiro_id: str, unidade_id: str):
            from src.domain.roteirizacao.excecoes import RoteiroNaoEncontrado
            try:
                capitulos = self._ra.ler_capitulos(roteiro_id) or []
            except RoteiroNaoEncontrado:
                raise UnidadeNaoEncontrada(
                    f"unidade nao encontrada: {unidade_id} no roteiro {roteiro_id}"
                )
            for cap in capitulos:
                cap_id = cap.get("capitulo_id") or cap.get("id")
                try:
                    unidade = self._ra.ler_unidade(roteiro_id, cap_id, unidade_id)
                except Exception:
                    continue
                if unidade is not None:
                    return unidade
            raise UnidadeNaoEncontrada(
                f"unidade nao encontrada: {unidade_id} no roteiro {roteiro_id}"
            )

    gerador_stub = type(
        "_NIMGeradorStub",
        (),
        {
            "gerar_streaming": staticmethod(
                lambda unidade_id, prompt, modelo: iter([])
            )
        },
    )()

    gerar_unidade = GerarUnidade(
        porto_gerador=gerador_stub,
        porto_qualidade=QualityGate(),
        porta_busca=type(
            "_BuscaStub",
            (),
            {
                "buscar_trechos": staticmethod(
                    lambda consulta, temas_busca, limite=5: []
                )
            },
        )(),
        porto_repositorio=GeradoArquivoAdapter(
            diretorio_raiz=settings.get("ROTEIROS_DIR", "./dados/roteiros")
        ),
        prompt_engine=PromptEngine(),
        leitor_roteiro=_EstudioLeitorAdapter(roteiro_adapter),
        modelos_opcoes=[o.strip() for o in settings.get("NVIDIA_WRITER_OPTIONS", "").split(",") if o.strip()],
    )

    revisar_trecho = RevisarTrecho(
        porto_revisao=type(
            "_RevisaoStub",
            (),
            {"revisar": staticmethod(lambda trecho, comando, contexto: {
                "sugestao": "", "texto_antes": "", "texto_depois": ""
            })},
        )()
    )

    proxima_unidade_pendente_estudio = EstudioProximaUnidadePendente(
        porto_leitor=roteiro_adapter
    )

    # 5. Routers de entrada.
    app.include_router(health_router)
    app.include_router(bibliotecaria_router)
    app.include_router(roteirizacao_router)
    app.include_router(estudio_escrita_router, prefix="/api/estudio")

    # Expõe casos de uso, settings e repositorio no estado da app.
    app.state.settings = settings
    app.state.analisar_pdf = analisar_pdf
    app.state.catalogar_obra = catalogar_obra
    app.state.reindexar_acervo = reindexar_acervo
    app.state.arquivo_fake = arquivo_port

    # Estado de Roteirizacao.
    app.state.criar_roteiro = criar_roteiro
    app.state.listar_roteiros = listar_roteiros
    app.state.ler_roteiro = ler_roteiro
    app.state.criar_capitulo = criar_capitulo
    app.state.ler_capitulo = ler_capitulo
    app.state.criar_unidade = criar_unidade
    app.state.ler_unidade = ler_unidade
    app.state.atualizar_unidade = atualizar_unidade
    app.state.excluir_unidade = excluir_unidade
    app.state.proxima_unidade_pendente = proxima_unidade_pendente

    # Estado de EstudioEscrita.
    app.state.uc_gerar_unidade = gerar_unidade
    app.state.uc_revisar_trecho = revisar_trecho
    app.state.uc_proxima_unidade = proxima_unidade_pendente_estudio

    return app


app = _criar_app()
