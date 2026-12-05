"""Portas (interfaces de dominio) do contexto Roteirizacao."""

from typing import Protocol, runtime_checkable, Optional, List, Dict


@runtime_checkable
class IPortoLeitorRoteiro(Protocol):
    def ler_capitulos(self, roteiro_id: str) -> List[Dict]:
        ...

    def ler_unidade(self, roteiro_id: str, capitulo_id: str, unidade_id: str) -> Optional[Dict]:
        ...


@runtime_checkable
class IPortoEscritorRoteiro(Protocol):
    def salvar_capitulo(self, roteiro_id: str, capitulo: Dict) -> None:
        ...

    def salvar_unidade(self, roteiro_id: str, capitulo_id: str, unidade: Dict) -> None:
        ...


@runtime_checkable
class IPortoSerializadorFrontmatter(Protocol):
    def parse(self, texto_yaml: str) -> Dict:
        ...

    def serializar(self, dados: Dict) -> str:
        ...


@runtime_checkable
class IPortoValidadorEstruturaUnidade(Protocol):
    def validar(self, frontmatter: Dict) -> List[str]:
        """Retorna lista de erros (vazia se valido)."""
        ...
