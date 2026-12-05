"""Adaptador de extração de texto de PDF -> implementa IPortoExtraicaoPDF."""

from src.domain.bibliotecaria.ports import IPortoExtraicaoPDF


class PdfAdapter(IPortoExtraicaoPDF):
    def extrair_texto_primeiras_paginas(self, caminho_pdf: str) -> str:
        # Stub: extrai texto das primeiras páginas do PDF.
        return ""
