"""Adaptador NVIDIA NIM (OpenAI SDK) -> implementa IPortoGeradorEmbedding e IPortoSugerirCamposFaltantes."""

from typing import List

from src.domain.bibliotecaria.ports import IPortoGeradorEmbedding, IPortoSugerirCamposFaltantes


class NIMAdapter(IPortoGeradorEmbedding, IPortoSugerirCamposFaltantes):
    def __init__(self, api_key: str, base_url: str, embed_model: str, catalog_model: str) -> None:
        self.api_key = api_key
        self.base_url = base_url
        self.embed_model = embed_model
        self.catalog_model = catalog_model

    def gerar(self, texto: str) -> List[float]:
        # Stub: gera vetor de 1024 dims via NVIDIA NIM (baai/bge-m3).
        return [0.0] * 1024

    def sugerir(self, rascunho: dict) -> dict:
        # Stub: sugere area_conhecimento, tema, posicao, resumo via NVIDIA_CATALOG_MODEL.
        return rascunho
