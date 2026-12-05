"""Porta de logger estruturado (Infra/Shared)."""

from typing import Protocol, runtime_checkable


@runtime_checkable
class IPortoLogger(Protocol):
    def info(self, mensagem: str, **contexto) -> None:
        ...

    def error(self, mensagem: str, **contexto) -> None:
        ...

    def warning(self, mensagem: str, **contexto) -> None:
        ...
