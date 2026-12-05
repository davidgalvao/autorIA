"""Domain exceptions for the EstudioEscrita context.

Each exception carries the HTTP status code to which it must be mapped in the
entrypoint layer (contract in spec 03, Section 9.5).
"""


class ErroDominio(Exception):
    """Base domain exception with an associated HTTP status code."""

    def __init__(self, mensagem: str, codigo_http: int = 400) -> None:
        super().__init__(mensagem)
        self.codigo_http = codigo_http
        self.mensagem = mensagem

    def __str__(self) -> str:  # pragma: no cover - simple
        return self.mensagem


class ModeloInvalido(ErroDominio):
    """Selected model is not in NVIDIA_WRITER_OPTIONS. -> HTTP 422."""

    def __init__(self, mensagem: str) -> None:
        super().__init__(mensagem, codigo_http=422)


class UnidadeJaAprovada(ErroDominio):
    """Unit already has an approved .gerado.md (no direct regeneration).
    -> HTTP 409."""

    def __init__(self, mensagem: str) -> None:
        super().__init__(mensagem, codigo_http=409)


class UnidadeNaoEncontrada(ErroDominio):
    """Unit not found. -> HTTP 404."""

    def __init__(self, mensagem: str) -> None:
        super().__init__(mensagem, codigo_http=404)


class NIMIndisponivel(ErroDominio):
    """NVIDIA NIM unavailable. -> HTTP 502."""

    def __init__(self, mensagem: str, codigo: int = 502) -> None:
        super().__init__(mensagem, codigo_http=codigo)
        self.codigo = codigo
