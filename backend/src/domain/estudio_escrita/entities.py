"""Domain entities and value objects of the EstudioEscrita context.

Pure business rules, no framework or persistence dependencies.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import List, Optional

from src.domain.estudio_escrita.excecoes import ModeloInvalido


@dataclass
class QualityGateResultado:
    """Value object: deterministic validation result of mandatory
    evidences/developments coverage (QG-1 to QG-5)."""

    status: str  # APROVADO | REPROVADO
    pendencias: List[str] = field(default_factory=list)
    alertas: List[str] = field(default_factory=list)

    @property
    def aprovado(self) -> bool:
        return self.status == "APROVADO"


@dataclass
class BlocoGerado:
    """Result of a unit generation submitted to the quality gate."""

    unidade_id: str
    texto: str
    modelo_usado: str
    aprovado_em: Optional[str] = None
    qualitygate_resultado: Optional[QualityGateResultado] = None

    @property
    def pode_persistir(self) -> bool:
        """A BlocoGerado can only be persisted as .gerado.md when approved."""
        return (
            self.qualitygate_resultado is not None
            and self.qualitygate_resultado.status == "APROVADO"
        )


@dataclass
class RevisaoCirurgica:
    """Command-driven surgical edit over a selected excerpt of a generated text."""

    id: str
    roteiro_id: str
    unidade_id: str
    trecho_selecionado: str
    comando: str  # Aprofundar | Reescrever | Enxugar | Checar Anacronismos | prompt livre
    sugestao: Optional[str] = None
    status: str = "pendente"  # pendente | aceito | descartado
    texto_antes: str = ""
    texto_depois: Optional[str] = None

    @property
    def pode_produzir_texto_depois(self) -> bool:
        """Only accepted revisions produce a persisted texto_depois."""
        return self.status == "aceito" and self.texto_depois is not None


@dataclass
class SessaoEscrita:
    """Aggregate root of a writing/revision session for a unit."""

    id: str
    roteiro_id: str
    unidade_id: str
    modelo_selecionado: str
    status: str = "aguardando"  # aguardando | gerando | revisando | aprovado | descartado
    texto_antes: Optional[str] = None
    texto_depois: Optional[str] = None
    created_em: Optional[str] = None

    def __post_init__(self) -> None:
        if self.created_em is None:
            self.created_em = datetime.now(timezone.utc).isoformat()

    @classmethod
    def validar_modelo(cls, modelo_selecionado: str, opcoes_permitidas: List[str]) -> None:
        """modelo_selecionado must be one of NVIDIA_WRITER_OPTIONS, otherwise
        the session is invalid (R-DOM-03)."""
        opcoes = [o.strip() for o in opcoes_permitidas if o and o.strip()]
        if modelo_selecionado not in opcoes:
            raise ModeloInvalido(
                f"modelo '{modelo_selecionado}' nao esta em NVIDIA_WRITER_OPTIONS: {opcoes}"
            )

    def transitar_para_aprovado(self, qualidade_aprovada: bool) -> None:
        """A session can only move to 'aprovado' if the quality gate is APROVADO."""
        if not qualidade_aprovada:
            raise ErroDominio(
                "sessao so pode transitar para 'aprovado' com quality gate APROVADO",
                codigo_http=422,
            )
        self.status = "aprovado"

    def transitar_para_descartado(self) -> None:
        """A session can move to 'descartado' by explicit author action or
        quality gate REPROVADO without correction."""
        self.status = "descartado"
