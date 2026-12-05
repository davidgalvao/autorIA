"""Adaptador Qdrant -> implementa IPortoVectorStore (domain/bibliotecaria/ports)."""

from typing import List, Optional

from src.domain.bibliotecaria.entities import Chunk
from src.domain.bibliotecaria.ports import IPortoVectorStore


class QdrantVectorStore(IPortoVectorStore):
    def __init__(self, host: str = "qdrant", port: int = 6333, collection: str = "bibliotecaria_obras") -> None:
        self.host = host
        self.port = port
        self.collection = collection
        self._cliente = None  # inicializado lazy em bootstrap

    def criar_colecao(self, nome: str, dim: int) -> None:
        # Stub: inicializa colecao com indice vetorial de `dim` dimensoes.
        self._garantido = True

    def garantir_indices_matchtext(self, nome: str, campos: List[str]) -> None:
        # Stub: garante índices MatchText nos campos indicados.
        pass

    def gravar_chunks(self, nome: str, chunks: List[Chunk]) -> None:
        # Stub: grava vetores + payload no Qdrant.
        pass

    def buscar(self, nome: str, vetor: List[float], limite: int = 10) -> List[dict]:
        # Stub: busca semantica por similaridade de cosseno.
        return []

    def reindexar_acervo(self, fontes_dir: str) -> int:
        # Stub: reindexa acervo a partir do disco.
        return 0
