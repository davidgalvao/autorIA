"""Entidades e value objects do contexto EstudioEscrita.

Sem dependencias de frameworks ou camadas externas.
"""

from dataclasses import dataclass, field
from typing import Optional, List


@dataclass
class QualityGateResultado:
    """Value object: validacao deterministica de cobertura de evidencias/desenvolvimentos."""

    aprovado: bool
    pendencias: List[str] = field(default_factory=list)
    detalhes: dict = field(default_factory=dict)


@dataclass
class BlocoGerado:
    unidade_id: str
    texto: str
    modelo_usado: str
    aprovado_em: Optional[str] = None
    qualitygate_resultado: Optional[QualityGateResultado] = None


@dataclass
class RevisaoCirurgica:
    treco_selecionado: str
    comando: str  # Aprofundar | Reescrever | Enxugar | Checar Anacronismos | prompt livre
    sugestao_antes: str
    sugestao_depois: str
    aceito: Optional[bool] = None
    estado_atualizado: Optional[str] = None


@dataclass
class SessaoEscrita:
    """Agregado raiz da sessao de escrita."""

    id: str
    roteiro_id: str
    unidade_id: str
    modelo_selecionado: str
    status: str = "aguardando"  # aguardando | gerando | revisando | aprovado | descartado
    texto_antes: Optional[str] = None
    texto_depois: Optional[str] = None
    created_em: Optional[str] = None
