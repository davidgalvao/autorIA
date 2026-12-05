"""Casos de uso do contexto Bibliotecaria (spec 01, secao 6).

Dependem apenas de domain/ (entidades e portas). Sem codigo de framework.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Dict, Any

from src.domain.bibliotecaria.entities import (
    Obra,
    Chunk,
    MetadadosCatalogo,
    CampoCatalogo,
    StatusCampo,
    FonteExterna,
    StatusFonte,
    StatusCatalogo,
)
from src.domain.bibliotecaria.chunking import chunkar_texto
from src.domain.bibliotecaria.value_objects import slugificar
from src.domain.bibliotecaria.ports import (
    IPdfExtractor,
    IClienteBibliotecaExterna,
    ICatalogoModel,
    IEmbeddingModel,
    IQdrantPort,
    IArquivoPort,
)

# Campos que o NVIDIA_CATALOG_MODEL pode sugerir (apenas os faltantes/incertos).
CAMPOS_SUGESTAO_MODELO = ("area_conhecimento", "tema", "posicao", "resumo")

# Todos os campos do catalogo.
TODOS_CAMPOS = (
    "autor", "obra", "ano", "isbn", "isni",
    "area_conhecimento", "tema", "posicao", "regiao", "resumo",
)


class ExcecaoDominio(Exception):
    """Excecao de dominio com codigo HTTP associado."""

    def __init__(self, codigo_http: int, mensagem: str):
        super().__init__(mensagem)
        self.codigo_http = codigo_http
        self.mensagem = mensagem


class AnalisarObraPrevia:
    """Etapa 1: rascunho catalografico. Nao grava em disco nem no Qdrant (R-BIB-02)."""

    def __init__(
        self,
        pdf_extractor: IPdfExtractor,
        cliente_externo: IClienteBibliotecaExterna,
        catalogo_model: ICatalogoModel,
    ) -> None:
        self._pdf = pdf_extractor
        self._cliente = cliente_externo
        self._catalogo = catalogo_model

    def executar(
        self,
        arquivo_pdf: Any,
        isbn: Optional[str] = None,
        isni: Optional[str] = None,
        limite_paginas: int = 10,
    ) -> MetadadosCatalogo:
        # 1. validar PDF -> 400 se invalido
        validacao = self._pdf.validar_pdf(arquivo_pdf)
        if not validacao.get("valido"):
            raise ExcecaoDominio(400, f"PDF invalido/corrompido: {validacao.get('motivo')}")

        # 2. extrair texto das primeiras paginas
        extracao = self._pdf.extrair_texto_paginas(arquivo_pdf, limite_paginas=limite_paginas)
        texto = extracao.get("texto", "")
        isbns_detectados: List[str] = list(extracao.get("isbns_detectados", []))

        # 3. ISBN: informado ou primeiro detectado por regex
        if not isbn and isbns_detectados:
            isbn = isbns_detectados[0]

        # 4. cascata ISBN (BrasilAPI -> Google Books -> Open Library) -> 502 se todas falharem
        fonte_vencedora = None
        consultas: List[FonteExterna] = []
        dados_unificados: Dict[str, Any] = {}
        if isbn:
            try:
                resultado = self._cliente.consultar_isbn_cascata(isbn)
            except Exception as exc:  # erro de rede/timeout -> prossegue na cascata (adaptador trata)
                raise ExcecaoDominio(502, f"Falha em APIs externas na cascata ISBN: {exc}")
            dados_unificados = resultado.get("dados_unificados", {}) or {}
            fonte_vencedora = resultado.get("fonte_vencedora")
            consultas = resultado.get("consultas", []) or []
            # se a cascata nao encontrou nada (todas nao_encontrado), nao preenche campos externos
            if not consultas or all(c.status != StatusFonte.SUCESSO for c in consultas):
                raise ExcecaoDominio(502, "cascata ISBN: nenhuma fonte externa encontrou o ISBN")

        # 5. ISNI SRU (datas nascimento/morte do autor)
        isni_datas = {"nascimento": None, "morte": None}
        if isni:
            try:
                isni_resultado = self._cliente.consultar_isni_sru(isni)
            except Exception as exc:
                raise ExcecaoDominio(502, f"Falha na consulta ISNI SRU: {exc}")
            isni_datas = {
                "nascimento": isni_resultado.get("nascimento"),
                "morte": isni_resultado.get("morte"),
            }
            consultas.append(
                FonteExterna(
                    provedor="isni_sru",
                    consulta=str(isni),
                    resposta_bruta=isni_resultado.get("resposta_bruta", {}),
                    campo_mapeado="isni",
                    status=StatusFonte.SUCESSO if isni_resultado.get("nascimento") is not None else StatusFonte.NAO_ENCONTRADO,
                    tempo_resposta_ms=isni_resultado.get("tempo_resposta_ms", 0),
                )
            )

        # 6. montar MetadadosCatalogo com status por campo
        campos: Dict[str, CampoCatalogo] = {}
        campos["autor"] = CampoCatalogo(
            valor=dados_unificados.get("autor") or None,
            status=StatusCampo.PREENCHIDO if dados_unificados.get("autor") else StatusCampo.VAZIO,
            confianca=0.95 if dados_unificados.get("autor") else None,
            fonte=fonte_vencedora if dados_unificados.get("autor") else None,
        )
        campos["obra"] = CampoCatalogo(
            valor=dados_unificados.get("obra") or None,
            status=StatusCampo.PREENCHIDO if dados_unificados.get("obra") else StatusCampo.VAZIO,
            confianca=0.95 if dados_unificados.get("obra") else None,
            fonte=fonte_vencedora if dados_unificados.get("obra") else None,
        )
        campos["ano"] = CampoCatalogo(
            valor=dados_unificados.get("ano"),
            status=StatusCampo.PREENCHIDO if dados_unificados.get("ano") is not None else StatusCampo.VAZIO,
            confianca=0.8 if dados_unificados.get("ano") is not None else None,
            fonte=fonte_vencedora if dados_unificados.get("ano") is not None else None,
        )
        campos["isbn"] = CampoCatalogo(
            valor=isbn,
            status=StatusCampo.PREENCHIDO if isbn else StatusCampo.VAZIO,
            confianca=1.0 if isbn else None,
            fonte="detecao_regex" if isbn and not dados_unificados.get("isbn") else fonte_vencedora,
        )
        campos["isni"] = CampoCatalogo(
            valor=isni,
            status=StatusCampo.PREENCHIDO if isni else StatusCampo.VAZIO,
            confianca=0.9 if isni else None,
            fonte="isni_sru" if isni else None,
        )
        # campos sugeridos pelo modelo comecam como incertos/vazios
        for campo in ("area_conhecimento", "tema", "posicao", "resumo", "regiao"):
            campos[campo] = CampoCatalogo(
                valor=dados_unificados.get(campo),
                status=StatusCampo.PREENCHIDO if dados_unificados.get(campo) else StatusCampo.INCERTO,
                confianca=None,
                fonte=fonte_vencedora if dados_unificados.get(campo) else None,
                motivo_incerteza="campo ausente nas fontes externas"
                if not dados_unificados.get(campo)
                else None,
            )

        mc = MetadadosCatalogo(
            obra_id=str(uuid4()),
            fonte_vencedora=fonte_vencedora,
            campos=campos,
            fontes_consultadas=[
                {
                    "provedor": c.provedor,
                    "consulta": c.consulta,
                    "status": c.status,
                }
                for c in consultas
            ],
            isni_datas=isni_datas,
        )

        # 7. sugestao do modelo apenas para campos faltantes/incertos entre {area_conhecimento, tema, posicao, resumo}
        campos_para_sugerir = [
            c for c in CAMPOS_SUGESTAO_MODELO
            if mc.campos[c].status in (StatusCampo.VAZIO, StatusCampo.INCERTO)
        ]
        if campos_para_sugerir:
            try:
                sugestoes = self._catalogo.sugerir_campos_faltantes(campos_para_sugerir, texto)
            except Exception as exc:
                raise ExcecaoDominio(502, f"Falha no NVIDIA_CATALOG_MODEL: {exc}")
            mc.sugestoes_catalogador = {
                c: sugestoes.get(c, {}).get("valor_sugerido") for c in campos_para_sugerir
            }
        # NUNCA sobrescreve campo preenchido (R-MC-03): sugestoes so para faltantes/incertos

        return mc


def uuid4():
    import uuid

    return str(uuid.uuid4())


class CatalogarObraNoRag:
    """Etapa 2: grava PDF + metadados em disco, fatia chunks, gera embeddings, indexa no Qdrant (R-BIB-03)."""

    def __init__(
        self,
        arquivo_port: IArquivoPort,
        qdrant_port: IQdrantPort,
        embedding_model: IEmbeddingModel,
        pdf_extractor: IPdfExtractor,
    ) -> None:
        self._arquivo = arquivo_port
        self._qdrant = qdrant_port
        self._embedding = embedding_model
        self._pdf = pdf_extractor

    def executar(
        self,
        pdf_bytes: bytes,
        metadados_revisados: Obra,
    ) -> Dict[str, Any]:
        # 1. validar campos obrigatorios -> 422
        if not metadados_revisados.autor or not metadados_revisados.autor.strip():
            raise ExcecaoDominio(422, "campo obrigatorio ausente/vazio: autor")
        if not metadados_revisados.obra or not metadados_revisados.obra.strip():
            raise ExcecaoDominio(422, "campo obrigatorio ausente/vazio: obra")

        obra = metadados_revisados
        slug_autor = obra.slug_autor
        slug_obra = obra.slug_obra

        # 2. grava PDF e metadados em disco ANTES da indexacao (R-BIB-03)
        caminho_pdf = self._arquivo.salvar_pdf(slug_autor, slug_obra, pdf_bytes)
        caminho_metadados = self._arquivo.salvar_metadados(
            slug_autor, slug_obra, _obra_para_dict(obra)
        )

        # 3. extrai texto completo do PDF salvo (todas as paginas)
        validacao = self._pdf.validar_pdf(caminho_pdf)
        if not validacao.get("valido"):
            raise ExcecaoDominio(400, f"PDF salvo invalido: {validacao.get('motivo')}")
        extracao = self._pdf.extrair_texto_paginas(caminho_pdf, limite_paginas=10**9)
        texto_completo = extracao.get("texto", "")

        # 4. chunking size=1000 overlap=150
        chunks = chunkar_texto(
            obra_id=obra.obra_id,
            texto=texto_completo,
            autor=obra.autor,
            obra=obra.obra,
            ano=obra.ano,
            isbn=obra.isbn,
            isni=obra.isni,
            area_conhecimento=obra.area_conhecimento,
            tema=obra.tema,
            regiao=obra.regiao,
            resumo=obra.resumo,
        )

        # 5. gerar embeddings e montar payload
        pontos = []
        for chunk in chunks:
            chunk.vetor = self._embedding.gerar_vetor(chunk.texto)
            chunk.montar_payload()
            pontos.append(
                {
                    "id": chunk.chunk_id,
                    "vetor": chunk.vetor,
                    "payload": chunk.payload,
                }
            )

        # 6. garante colecao e indices MatchText, depois upsert idempotente
        try:
            self._qdrant.garantir_colecao("bibliotecaria_obras", self._embedding.dimensao)
            self._qdrant.criar_indices_matchtext(["autor", "obra", "area_conhecimento", "tema"])
            self._qdrant.upsert_pontos(pontos)
        except Exception as exc:
            # R-BIB-03: PDF e metadados ja gravados; Qdrant falhou -> erro (503)
            obra.marcar_erro()
            raise ExcecaoDominio(503, f"Qdrant indisponivel na indexacao: {exc}")

        obra.marcar_indexado()

        return {
            "obra_id": obra.obra_id,
            "slug_autor": slug_autor,
            "slug_obra": slug_obra,
            "chunks_indexados": len(pontos),
            "status": "indexado",
            "caminho_pdf": caminho_pdf,
            "caminho_metadados": caminho_metadados,
        }


class ReindexarAcervo:
    """Reindexacao idempotente do acervo a partir do disco (R-CH-01)."""

    def __init__(
        self,
        arquivo_port: IArquivoPort,
        qdrant_port: IQdrantPort,
        embedding_model: IEmbeddingModel,
        pdf_extractor: IPdfExtractor,
    ) -> None:
        self._arquivo = arquivo_port
        self._qdrant = qdrant_port
        self._embedding = embedding_model
        self._pdf = pdf_extractor

    def executar(self, limpar_colecao: bool = False) -> Dict[str, Any]:
        if limpar_colecao:
            self._qdrant.deletar_colecao("bibliotecaria_obras")
            self._qdrant.garantir_colecao("bibliotecaria_obras", self._embedding.dimensao)
            self._qdrant.criar_indices_matchtext(["autor", "obra", "area_conhecimento", "tema"])

        acervo = self._arquivo.listar_acervo()
        obras_encontradas = len(acervo)
        obras_processadas = 0
        chunks_indexados = 0
        erros: List[Dict[str, str]] = []

        for item in acervo:
            slug_autor = item["slug_autor"]
            slug_obra = item["slug_obra"]
            try:
                metadados = self._arquivo.ler_metadados(slug_autor, slug_obra)
                obra = Obra(
                    obra_id=metadados.get("obra_id", uuid4()),
                    autor=metadados.get("autor", ""),
                    obra=metadados.get("obra", ""),
                    ano=metadados.get("ano"),
                    isbn=metadados.get("isbn"),
                    isni=metadados.get("isni"),
                    area_conhecimento=metadados.get("area_conhecimento"),
                    tema=metadados.get("tema"),
                    posicao=metadados.get("posicao"),
                    regiao=metadados.get("regiao"),
                    resumo=metadados.get("resumo"),
                )
                caminho_pdf = item.get("caminho_pdf", "")
                if not caminho_pdf:
                    caminho_pdf = f"{obra.diretorio_fontes()}arquivo.pdf"
                pdf_bytes = self._arquivo.ler_pdf_arquivo(caminho_pdf)
                # grava em arquivo temporario para re-extrair
                import tempfile, os

                with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
                    tmp.write(pdf_bytes)
                    tmp_path = tmp.name
                try:
                    validacao = self._pdf.validar_pdf(tmp_path)
                    if not validacao.get("valido"):
                        raise ValueError("PDF invalido")
                    extracao = self._pdf.extrair_texto_paginas(tmp_path, limite_paginas=10**9)
                    texto_completo = extracao.get("texto", "")
                finally:
                    os.unlink(tmp_path)

                chunks = chunkar_texto(
                    obra_id=obra.obra_id,
                    texto=texto_completo,
                    autor=obra.autor,
                    obra=obra.obra,
                    ano=obra.ano,
                    isbn=obra.isbn,
                    isni=obra.isni,
                    area_conhecimento=obra.area_conhecimento,
                    tema=obra.tema,
                    regiao=obra.regiao,
                    resumo=obra.resumo,
                )
                pontos = []
                for chunk in chunks:
                    chunk.vetor = self._embedding.gerar_vetor(chunk.texto)
                    chunk.montar_payload()
                    pontos.append({"id": chunk.chunk_id, "vetor": chunk.vetor, "payload": chunk.payload})

                self._qdrant.upsert_pontos(pontos)
                obras_processadas += 1
                chunks_indexados += len(pontos)
            except Exception as exc:  # erros por obra nao interrompem as demais (R-BIB-06)
                erros.append({"obra": f"{slug_autor}/{slug_obra}", "motivo": str(exc)})

        return {
            "colecao": "bibliotecaria_obras",
            "obras_encontradas_no_disco": obras_encontradas,
            "obras_processadas": obras_processadas,
            "chunks_indexados": chunks_indexados,
            "pontos_na_colecao": self._qdrant.contar_pontos(),
            "erros": erros,
        }


def _ler_bytes(caminho: str) -> bytes:
    with open(caminho, "rb") as f:
        return f.read()


def _obra_para_dict(obra: Obra) -> dict:
    return {
        "obra_id": obra.obra_id,
        "autor": obra.autor,
        "obra": obra.obra,
        "ano": obra.ano,
        "isbn": obra.isbn,
        "isni": obra.isni,
        "area_conhecimento": obra.area_conhecimento,
        "tema": obra.tema,
        "posicao": obra.posicao,
        "regiao": obra.regiao,
        "resumo": obra.resumo,
        "caminho_pdf": obra.caminho_pdf,
        "caminho_metadados": obra.caminho_metadados,
    }
