"""Portas de infraestrutura compartilhadas (Infra/Shared).

Define as interfaces de configuracao, logger e clock. Nenhuma dependencia
de frameworks ou de camadas externas.
"""

from typing import Protocol, runtime_checkable


@runtime_checkable
class IPortoConfiguracao(Protocol):
    """Leitura de variaveis de ambiente (obrigatorias vs opcionais, defaults)."""

    def get(self, chave: str, default: str | None = None) -> str | None:
        """Retorna o valor da variavel ou o default."""
        ...

    def required(self, chave: str) -> str:
        """Retorna o valor obrigatorio ou levanta excecao se ausente."""
        ...


@runtime_checkable
class IPortoLogger(Protocol):
    """Saida de log estruturado."""

    def info(self, mensagem: str, **contexto) -> None:
        ...

    def error(self, mensagem: str, **contexto) -> None:
        ...

    def warning(self, mensagem: str, **contexto) -> None:
        ...


@runtime_checkable
class IPortoClock(Protocol):
    """Fonte de tempo (para testes deterministicos)."""

    def agora(self) -> str:
        ...
