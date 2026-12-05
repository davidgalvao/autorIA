"""Entidades do contexto Roteirizacao.

Sem dependencias de frameworks ou camadas externas.
"""

from dataclasses import dataclass, field
from typing import Optional, List


@dataclass
class Capitulo:
    """Pasta dentro de um roteiro; possui meta.yaml."""

    capitulo_id: str  # slug do diretorio
    titulo: str
    roteiro_id: str
    ordem: int = 0
    meta: dict = field(default_factory=dict)


@dataclass
class Unidade:
    """Um paragrafo; arquivo .md com frontmatter YAML + corpo markdown."""

    unidade_id: str
    roteiro_id: str
    capitulo_id: str
    tese: str
    rag_query: str
    temas_busca: List[str] = field(default_factory=list)
    fontes_prioritarias: List[dict] = field(default_factory=list)
    evidencias_obrigatorias: List[str] = field(default_factory=list)
    desenvolvimentos_obrigatorios: List[str] = field(default_factory=list)
    escopo_excluido: Optional[str] = None
    tamanho_esperado: Optional[int] = None
    instrucao: Optional[str] = None
    corpo: str = ""
    caminho_arquivo: Optional[str] = None


@dataclass
class Roteiro:
    """Agregado raiz identificado por roteiro_id (slug do diretorio)."""

    roteiro_id: str
    titulo: str
    capitulos: List[Capitulo] = field(default_factory=list)
