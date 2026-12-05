"""Portas (interfaces de dominio) do contexto Bibliotecaria (spec 01, secao 4).

Nenhuma dependencia de frameworks, clientes HTTP, Qdrant ou OpenAI SDK.
Mapeamento spec 00:
- IPdfExtractor   -> IPortoExtraicaoPDF + IPortoDetectaISBN
- IClienteBibliotecaExterna -> IPortoConsultaCatalogoExterno + IPortoConsultaISNI
- ICatalogoModel  -> IPortoSugerirCamposFaltantes
- IEmbeddingModel -> IPortoGeradorEmbedding
- IQdrantPort     -> IPortoVectorStore
- IArquivoPort    -> IPortoRepositorioObras
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable, Optional, List, Dict, Any

from src.domain.bibliotecaria.entities import Obra, Chunk


@runtime_checkable
class IPdfExtractor(Protocol):
    """Extrai texto de PDF e detecta ISBN por regex."""

    def validar_pdf(self, arquivo_pdf: Any) -> Dict[str, Any]:
        """Retorna {valido: bool, motivo: str|None}."""
        ...

    def extrair_texto_paginas(self, arquivo_pdf: Any, limite_paginas: int = 10) -> Dict[str, Any]:
        """Retorna {texto, paginas_lidas, isbns_detectados: [texto]}."""
        ...


@runtime_checkable
class IClienteBibliotecaExterna(Protocol):
    """Consulta catálogos externos em cascata e ISNI SRU."""

    def consultar_isbn_cascata(self, isbn: str) -> Dict[str, Any]:
        """Retorna {dados_unificados, fonte_vencedora, consultas: [FonteExterna]}.
        Primeira resposta valida vence (BrasilAPI -> Google Books -> Open Library).
        """
        ...

    def consultar_isni_sru(self, isni_ou_nome: str) -> Dict[str, Any]:
        """Retorna {nascimento: int|null, morte: int|null, fonte: isni_sru, resposta_bruta: objeto}."""
        ...


@runtime_checkable
class ICatalogoModel(Protocol):
    """Sugestao de campos faltantes via NVIDIA_CATALOG_MODEL."""

    def sugerir_campos_faltantes(
        self, campos_faltantes: List[str], contexto_texto: str
    ) -> Dict[str, Dict[str, Any]]:
        """Retorna {campo: {valor_sugerido, confianca}} apenas para os campos pedidos."""
        ...


@runtime_checkable
class IEmbeddingModel(Protocol):
    """Geracao de vetores de embedding com baai/bge-m3 (1024 dims)."""

    def gerar_vetor(self, texto: str) -> List[float]:
        """Retorna vetor de exatamente 1024 numeros de ponto flutuante."""
        ...

    @property
    def dimensao(self) -> int:
        """Inteiro 1024."""
        ...


@runtime_checkable
class IQdrantPort(Protocol):
    """Acesso ao Qdrant: colecao bibliotecaria_obras, vetores + payload, indices MatchText."""

    def garantir_colecao(self, nome: str, dim: int) -> None:
        ...

    def criar_indices_matchtext(self, campos: List[str]) -> None:
        ...

    def upsert_pontos(self, pontos: List[Dict[str, Any]]) -> None:
        """Pontos {id, vetor, payload}; idempotente por id (sem duplicacao)."""
        ...

    def buscar_por_texto(self, texto: str, filtros: Optional[dict] = None, limite: int = 10) -> List[dict]:
        ...

    def deletar_colecao(self, nome: str) -> None:
        ...

    def contar_pontos(self) -> int:
        ...


@runtime_checkable
class IArquivoPort(Protocol):
    """Acesso ao filesystem em ./dados/fontes/<slug-autor>/<slug-obra>/."""

    def salvar_pdf(self, slug_autor: str, slug_obra: str, pdf_bytes: bytes) -> str:
        ...

    def salvar_metadados(self, slug_autor: str, slug_obra: str, metadados: dict) -> str:
        ...

    def ler_metadados(self, slug_autor: str, slug_obra: str) -> dict:
        ...

    def listar_acervo(self) -> List[dict]:
        """Lista de {slug_autor, slug_obra, caminho_pdf, caminho_metadados}."""
        ...

    def ler_pdf_arquivo(self, caminho_arquivo: str) -> bytes:
        ...
