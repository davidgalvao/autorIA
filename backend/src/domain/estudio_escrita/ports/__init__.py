"""Portas (interfaces de dominio) do contexto EstudioEscrita."""

from typing import Protocol, runtime_checkable, Optional, List


@runtime_checkable
class IPortoGeradorTextoStreaming(Protocol):
    def gerar_streaming(
        self,
        unidade_id: str,
        prompt: str,
        modelo: str,
    ):
        """Gera texto via SSE com modelo selecionado. Retorna iterador de tokens."""
        ...


@runtime_checkable
class IPortoQualityGate(Protocol):
    def validar(
        self,
        texto: str,
        evidencias_obrigatorias: List[str],
        desenvolvimentos_obrigatorios: List[str],
        escopo_excluido: Optional[str] = None,
    ):
        ...


@runtime_checkable
class IPortoBuscaSemantica(Protocol):
    def buscar_trechos(
        self,
        consulta: str,
        temas_busca: List[str],
        limite: int = 5,
    ) -> List[dict]:
        ...


@runtime_checkable
class IPortoRepositorioUnidadesGeradas(Protocol):
    def gravar(self, roteiro_id: str, capitulo_id: str, unidade_id: str, texto: str) -> str:
        ...

    def ler(self, roteiro_id: str, capitulo_id: str, unidade_id: str) -> Optional[str]:
        ...


@runtime_checkable
class IPortoRevisaoCirurgica(Protocol):
    def revisar(
        self,
        treco: str,
        comando: str,
        contexto: dict,
    ) -> dict:
        """Produz sugestao via SSE com Diff Antes/Depois."""
        ...
