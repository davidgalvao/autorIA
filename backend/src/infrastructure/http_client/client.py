"""Clientes HTTP genericos para APIs externas (BrasilAPI, Google Books, Open Library, ISNI SRU)."""

from typing import Dict, Optional


class HttpClientExterno:
    def __init__(self, timeout: float = 10.0) -> None:
        self.timeout = timeout

    def get_json(self, url: str, params: Optional[Dict] = None) -> Dict:  # noqa: ANN001
        # Stub: realiza GET e retorna JSON parseado.
        return {}
