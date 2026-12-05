"""Portas (interfaces de dominio) do contexto Bibliotecaria.

Nenhuma dependencia de frameworks, clientes HTTP, Qdrant ou OpenAI SDK.
"""

from typing import Protocol, runtime_checkable, Optional, List

from src.domain.bibliotecaria.entities import Obra, Chunk


@runtime_checkable
class IPortoExtraicaoPDF(Protocol):
    def extrair_texto_primeiras_paginas(self, caminho_pdf: str) -> str:
        ...


@runtime_checkable
class IPortoDetectaISBN(Protocol):
    def detectar(self, texto: str) -> Optional[str]:
        ...


@runtime_checkable
class IPortoConsultaCatalogoExterno(Protocol):
    """Consulta em cascata BrasilAPI ISBN -> Google Books -> Open Library."""

    def consultar_por_isbn(self, isbn: str) -> dict:
        ...


@runtime_checkable
class IPortoConsultaISNI(Protocol):
    def consultar_datas_autor(self, nome_autor: str) -> dict:
        """Retorna datas de nascimento/morte do autor."""
        ...


@runtime_checkable
class IPortoSugerirCamposFaltantes(Protocol):
    def sugerir(self, rascunho: dict) -> dict:
        """Sugere area_conhecimento, tema, posicao, resumo."""
        ...


@runtime_checkable
class IPortoRepositorioObras(Protocol):
    """Persiste e le metadados.json e PDF no disco (./dados/fontes/...)."""

    def salvar(self, obra: Obra, pdf_bytes: bytes, metadados: dict) -> str:
        ...

    def ler(self, slug_autor: str, slug_obra: str) -> Optional[Obra]:
        ...


@runtime_checkable
class IPortoVectorStore(Protocol):
    """Grava/consulta/exclui vetores + payload no Qdrant."""

    def criar_colecao(self, nome: str, dim: int) -> None:
        ...

    def garantir_indices_matchtext(self, nome: str, campos: List[str]) -> None:
        ...

    def gravar_chunks(self, nome: str, chunks: List[Chunk]) -> None:
        ...

    def buscar(self, nome: str, vetor: list[float], limite: int = 10) -> List[dict]:
        ...

    def reindexar_acervo(self, fontes_dir: str) -> int:
        ...


@runtime_checkable
class IPortoGeradorEmbedding(Protocol):
    def gerar(self, texto: str) -> list[float]:
        """Gera vetor de 1024 dims (baai/bge-m3 via NVIDIA NIM)."""
        ...
