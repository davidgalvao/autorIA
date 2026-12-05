"""Porta de relogio (Infra/Shared) - fonte de tempo testavel."""

from typing import Protocol, runtime_checkable


@runtime_checkable
class IPortoClock(Protocol):
    def agora(self) -> str:
        """Retorna timestamp atual em ISO 8601."""
        ...
