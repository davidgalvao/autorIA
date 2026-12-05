"""Entidades e value objects de dominio do contexto Bibliotecaria.

Sem dependencias de frameworks ou camadas externas.
Implementa a spec 01 (Bibliotecaria, secoes 3.1 a 3.5):
Obra, Chunk, MetadadosCatalogo, FonteExterna e invariantes transversais.
"""

from __future__ import annotations

import hashlib
import uuid
from enum import Enum
from dataclasses import dataclass, field
from typing import Optional

from src.domain.bibliotecaria.value_objects import (
    StatusCatalogo,
    Posicao,
    slugificar,
    validar_isbn,
    validar_isni,
)


class StatusCampo(str, Enum):
    """Status de um campo do MetadadosCatalogo (R-MC-01 a R-MC-03)."""

    PREENCHIDO = "preenchido"
    VAZIO = "vazio"
    INCERTO = "incerto"


class StatusFonte(str, Enum):
    SUCESSO = "sucesso"
    NAO_ENCONTRADO = "nao_encontrado"
    FALHA = "falha"


@dataclass
class CampoCatalogo:
    """Valor + status + confianca de um campo do catalogo."""

    valor: Optional[str] = None
    status: StatusCampo = StatusCampo.VAZIO
    confianca: Optional[float] = None
    fonte: Optional[str] = None
    sugestao_modelo: Optional[str] = None
    motivo_incerteza: Optional[str] = None

    def __post_init__(self) -> None:
        if self.confianca is not None and not (0.0 <= self.confianca <= 1.0):
            raise ValueError("confianca deve estar no intervalo [0, 1]")
        if self.status == StatusCampo.INCERTO and not self.sugestao_modelo and not self.motivo_incerteza:
            raise ValueError("campo incerto deve indicar motivo ou trazer sugestao_modelo")


@dataclass
class MetadadosCatalogo:
    """DTO transient de dominio da Etapa 1 (nao e agregado persistido)."""

    obra_id: Optional[str] = None
    fonte_vencedora: Optional[str] = None
    campos: dict = field(default_factory=dict)
    sugestoes_catalogador: dict = field(default_factory=dict)
    fontes_consultadas: list = field(default_factory=list)
    isni_datas: Optional[dict] = None

    @property
    def campos_preenchidos(self) -> list[str]:
        return [nome for nome, c in self.campos.items() if c.status == StatusCampo.PREENCHIDO]

    @property
    def campos_vazios(self) -> list[str]:
        return [nome for nome, c in self.campos.items() if c.status == StatusCampo.VAZIO]

    @property
    def campos_incertos(self) -> list[str]:
        return [nome for nome, c in self.campos.items() if c.status == StatusCampo.INCERTO]


@dataclass
class FonteExterna:
    """Registro de consulta a provedor externo (resposta bruta preservada)."""

    provedor: str
    consulta: str
    resposta_bruta: dict
    campo_mapeado: Optional[str] = None
    status: StatusFonte = StatusFonte.FALHA
    tempo_resposta_ms: int = 0
    timestamp: Optional[str] = None


@dataclass
class Obra:
    """Agregado raiz de uma obra catalogada (spec 01, secao 3.1)."""

    autor: str
    obra: str
    ano: Optional[int] = None
    isbn: Optional[str] = None
    isni: Optional[str] = None
    area_conhecimento: Optional[str] = None
    tema: Optional[str] = None
    posicao: Optional[str] = None
    regiao: Optional[str] = None
    resumo: Optional[str] = None
    caminho_pdf: Optional[str] = None
    caminho_metadados: Optional[str] = None
    metadados_arquivo: dict = field(default_factory=dict)
    status_catalogacao: StatusCatalogo = StatusCatalogo.RASCUNHO
    obra_id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def __post_init__(self) -> None:
        # R-OB-01: autor e obra obrigatorios e nao vazios
        if not self.autor or not self.autor.strip():
            raise ValueError("autor e obrigatorio e nao pode ser vazio")
        if not self.obra or not self.obra.strip():
            raise ValueError("obra e obrigatoria e nao pode ser vazia")
        # R-OB-03: isbn valido quando presente
        if self.isbn is not None and not validar_isbn(self.isbn):
            raise ValueError("isbn invalido (deve ser ISBN-10 ou ISBN-13)")
        # R-OB-04: isni valido quando presente
        if self.isni is not None and not validar_isni(self.isni):
            raise ValueError("isni invalido (ISO 27729: 15 digitos + verificador)")
        # R-OB-05: posicao valida quando presente
        if self.posicao is not None and self.posicao not in (p.value for p in Posicao):
            raise ValueError("posicao deve ser um de a_favor, contra, neutro")
        # ano: se presente, >= 0 e <= ano corrente
        if self.ano is not None:
            from datetime import date

            if self.ano < 0 or self.ano > date.today().year:
                raise ValueError("ano invalido")

    # R-OB-02: slugs derivados determinísticos
    @property
    def slug_autor(self) -> str:
        return slugificar(self.autor)

    @property
    def slug_obra(self) -> str:
        return slugificar(self.obra)

    def diretorio_fontes(self) -> str:
        """R-BIB-01: diretorio unico por obra ./dados/fontes/<slug-autor>/<slug-obra>/."""
        return f"./dados/fontes/{self.slug_autor}/{self.slug_obra}/"

    # R-OB-07: transicoes de status
    def marcar_validado(self) -> None:
        if self.status_catalogacao == StatusCatalogo.ERRO:
            self.status_catalogacao = StatusCatalogo.VALIDADO
        elif self.status_catalogacao == StatusCatalogo.RASCUNHO:
            self.status_catalogacao = StatusCatalogo.VALIDADO

    def marcar_indexado(self) -> None:
        if self.status_catalogacao in (StatusCatalogo.RASCUNHO, StatusCatalogo.VALIDADO):
            self.status_catalogacao = StatusCatalogo.INDEXADO

    def marcar_erro(self) -> None:
        self.status_catalogacao = StatusCatalogo.ERRO


@dataclass
class Chunk:
    """Fatia de texto de uma obra com vetor (1024 dims) e payload completo."""

    obra_id: str
    texto: str
    vetor: list[float]
    posicao: int
    autor: Optional[str] = None
    obra: Optional[str] = None
    ano: Optional[int] = None
    isbn: Optional[str] = None
    isni: Optional[str] = None
    area_conhecimento: Optional[str] = None
    tema: Optional[str] = None
    regiao: Optional[str] = None
    resumo: Optional[str] = None
    payload: dict = field(default_factory=dict)
    chunk_id: str = field(init=False)

    def __post_init__(self) -> None:
        # R-CH-04: texto nao vazio
        if not self.texto or not self.texto.strip():
            raise ValueError("texto do chunk nao pode ser vazio")
        # R-CH-02: vetor exatamente 1024 dims
        if len(self.vetor) != 1024:
            raise ValueError("vetor deve ter exatamente 1024 dimensoes")
        # R-CH-03: posicao >= 1
        if self.posicao < 1:
            raise ValueError("posicao deve ser >= 1")
        # R-CH-01: chunk_id deterministico de (obra_id, posicao)
        self.chunk_id = hashlib.sha256(f"{self.obra_id}:{self.posicao}".encode()).hexdigest()

    def montar_payload(self) -> dict:
        """R-CH: payload completo do chunk."""
        self.payload = {
            "obra_id": self.obra_id,
            "autor": self.autor,
            "obra": self.obra,
            "ano": self.ano,
            "isbn": self.isbn,
            "isni": self.isni,
            "area_conhecimento": self.area_conhecimento,
            "tema": self.tema,
            "posicao": self.posicao,
            "regiao": self.regiao,
            "resumo": self.resumo,
            "texto": self.texto,
        }
        return self.payload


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
