"""Entidades e value objects do contexto Bibliotecaria.

Sem dependencias de frameworks ou camadas externas.
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Obra:
    """Agregado raiz de uma obra catalogada."""

    obra_id: str
    autor: str
    obra: str  # titulo
    ano: Optional[int] = None
    isbn: Optional[str] = None
    isni: Optional[str] = None
    area_conhecimento: Optional[str] = None
    tema: Optional[str] = None
    posicao: Optional[str] = None  # a_favor | contra | neutro
    resumo: Optional[str] = None
    caminho_pdf: Optional[str] = None
    caminho_metadados: Optional[str] = None
    metadados_arquivo: dict = field(default_factory=dict)


@dataclass
class Chunk:
    """Fatia de texto de uma obra com vetor e payload completo."""

    obra_id: str
    texto: str
    vetor: list[float]
    autor: Optional[str] = None
    obra: Optional[str] = None
    ano: Optional[int] = None
    isbn: Optional[str] = None
    isni: Optional[str] = None
    area_conhecimento: Optional[str] = None
    tema: Optional[str] = None
    posicao: Optional[str] = None
    regiao: Optional[str] = None
    resumo: Optional[str] = None
    payload: dict = field(default_factory=dict)


@dataclass
class AnalisePDF:
    """DTO transient do rascunho da Etapa 1 (nao e agregado persistido)."""

    obra: Optional[str] = None
    autor: Optional[str] = None
    ano: Optional[int] = None
    isbn: Optional[str] = None
    isni: Optional[str] = None
    area_conhecimento: Optional[str] = None
    tema: Optional[str] = None
    posicao: Optional[str] = None
    resumo: Optional[str] = None
    campos_vazios: list[str] = field(default_factory=list)
    campos_incertos: list[str] = field(default_factory=list)


@dataclass
class SessaoIndexacao:
    """Execucao de indexacao ou reindexacao do acervo."""

    sessao_id: str
    status: str = "em_andamento"  # em_andamento | concluido | falhou
    total_obras: int = 0
    total_chunks: int = 0
    erro: Optional[str] = None
