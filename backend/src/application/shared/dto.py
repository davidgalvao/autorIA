"""DTOs comuns e mapeadores da camada de aplicacao (Infra/Shared).

Depende apenas de domain/.
"""

from dataclasses import dataclass
from typing import Optional, Dict, Any


@dataclass
class ObraDTO:
    obra_id: str
    autor: str
    obra: str
    ano: Optional[int] = None
    isbn: Optional[str] = None
    area_conhecimento: Optional[str] = None
    tema: Optional[str] = None
    posicao: Optional[str] = None
    resumo: Optional[str] = None


def obra_para_dto(obra) -> ObraDTO:  # noqa: ANN001
    return ObraDTO(
        obra_id=obra.obra_id,
        autor=obra.autor,
        obra=obra.obra,
        ano=obra.ano,
        isbn=obra.isbn,
        area_conhecimento=obra.area_conhecimento,
        tema=obra.tema,
        posicao=obra.posicao,
        resumo=obra.resumo,
    )
