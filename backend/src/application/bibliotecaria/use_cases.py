"""Casos de uso do contexto Bibliotecaria.

Depende apenas de domain/ (entidades e portas).
"""

from dataclasses import dataclass
from typing import Optional, List, Protocol

from src.domain.bibliotecaria.entities import Obra, Chunk, AnalisePDF
from src.domain.bibliotecaria.ports import (
    IPortoExtraicaoPDF,
    IPortoDetectaISBN,
    IPortoConsultaCatalogoExterno,
    IPortoConsultaISNI,
    IPortoSugerirCamposFaltantes,
    IPortoRepositorioObras,
    IPortoVectorStore,
    IPortoGeradorEmbedding,
)


class AnalisarPDF:
    """Etapa 1: extrai texto, detecta ISBN, consulta catalogo/ISNI, sugere campos faltantes."""

    def __init__(
        self,
        porto_extracao: IPortoExtraicaoPDF,
        porto_detecta_isbn: IPortoDetectaISBN,
        porto_catalogo: IPortoConsultaCatalogoExterno,
        porto_isni: IPortoConsultaISNI,
        porto_sugerir: IPortoSugerirCamposFaltantes,
    ) -> None:
        self._extracao = porto_extracao
        self._detecta_isbn = porto_detecta_isbn
        self._catalogo = porto_catalogo
        self._isni = porto_isni
        self._sugerir = porto_sugerir

    def executar(self, caminho_pdf: str) -> AnalisePDF:  # noqa: D401
        texto = self._extracao.extrair_texto_primeiras_paginas(caminho_pdf)
        isbn = self._detecta_isbn.detectar(texto)
        catalogo = {}
        if isbn:
            catalogo = self._catalogo.consultar_por_isbn(isbn)
        rascunho = AnalisePDF(
            obra=catalogo.get("titulo"),
            autor=catalogo.get("autor"),
            ano=catalogo.get("ano"),
            isbn=isbn,
            area_conhecimento=catalogo.get("area_conhecimento"),
            tema=catalogo.get("tema"),
            resumo=catalogo.get("resumo"),
        )
        sugerido = self._sugerir.sugerir(
            {
                "area_conhecimento": rascunho.area_conhecimento,
                "tema": rascunho.tema,
                "posicao": rascunho.posicao,
                "resumo": rascunho.resumo,
            }
        )
        rascunho.area_conhecimento = sugerido.get("area_conhecimento") or rascunho.area_conhecimento
        rascunho.tema = sugerido.get("tema") or rascunho.tema
        rascunho.posicao = sugerido.get("posicao") or rascunho.posicao
        rascunho.resumo = sugerido.get("resumo") or rascunho.resumo
        return rascunho


class CatalogarObra:
    """Etapa 2: salva PDF e metadados no disco, fatia chunks, gera embeddings, indexa no Qdrant."""

    def __init__(
        self,
        porto_repositorio: IPortoRepositorioObras,
        porto_vetor: IPortoVectorStore,
        porto_embedding: IPortoGeradorEmbedding,
    ) -> None:
        self._repositorio = porto_repositorio
        self._vetor = porto_vetor
        self._embedding = porto_embedding

    def executar(self, obra: Obra, pdf_bytes: bytes, metadados: dict) -> int:  # noqa: D401
        self._repositorio.salvar(obra, pdf_bytes, metadados)
        chunks = self._fatiar(obra, metadados.get("texto_completo", ""))
        for chunk in chunks:
            chunk.vetor = self._embedding.gerar(chunk.texto)
        self._vetor.gravar_chunks("bibliotecaria_obras", chunks)
        return len(chunks)

    def _fatiar(self, obra: Obra, texto: str) -> List[Chunk]:
        tamanho = 1000
        sobreposicao = 150
        chunks: List[Chunk] = []
        inicio = 0
        indice = 0
        while inicio < len(texto):
            fim = min(inicio + tamanho, len(texto))
            fatia = texto[inicio:fim]
            chunks.append(
                Chunk(
                    obra_id=obra.obra_id,
                    texto=fatia,
                    vetor=[],
                    autor=obra.autor,
                    obra=obra.obra,
                    ano=obra.ano,
                    isbn=obra.isbn,
                    isni=obra.isni,
                    area_conhecimento=obra.area_conhecimento,
                    tema=obra.tema,
                    posicao=obra.posicao,
                    resumo=obra.resumo,
                    regiao=f"chunk_{indice}",
                )
            )
            indice += 1
            if fim >= len(texto):
                break
            inicio = fim - sobreposicao
        return chunks


class ReindexarAcervo:
    """Reindexa o acervo inteiro a partir do disco (./dados/fontes/**)."""

    def __init__(
        self,
        porto_repositorio: IPortoRepositorioObras,
        porto_vetor: IPortoVectorStore,
        porto_embedding: IPortoGeradorEmbedding,
    ) -> None:
        self._repositorio = porto_repositorio
        self._vetor = porto_vetor
        self._embedding = porto_embedding

    def executar(self, fontes_dir: str) -> int:  # noqa: D401
        return self._vetor.reindexar_acervo(fontes_dir)
