"""Routers de entrada do contexto Bibliotecaria (spec 01, secao 7).

Endpoints:
- POST /api/bibliotecaria/analisar-pdf   (Etapa 1)
- POST /api/bibliotecaria/catalogar      (Etapa 2)
- GET  /api/bibliotecaria/obras          (listagem)
- POST /api/bibliotecaria/reindexar      (reindexacao do acervo)

Dependem apenas de application/ (casos de uso). O wiring de adaptadores
ocorre em main.py, que injeta os casos de uso em app.state.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status, Request

router = APIRouter(prefix="/api/bibliotecaria", tags=["bibliotecaria"])


def _caso_uso(request: Any, nome: str):
    caso = getattr(request.app.state, nome, None)
    if caso is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"caso de uso '{nome}' nao inicializado",
        )
    return caso


# ---------------- Etapa 1: analisar-pdf ----------------


@router.post("/analisar-pdf", status_code=status.HTTP_200_OK)
def analisar_pdf(
    request: Request,
    file: UploadFile = File(...),
    isbn: Optional[str] = Form(None),
    isni: Optional[str] = Form(None),
) -> Dict[str, Any]:
    """Etapa 1: retorna rascunho catalografico a partir de um PDF.

    Nao grava em disco nem no Qdrant (R-BIB-02).
    """
    uc = _caso_uso(request, "analisar_pdf")
    conteudo = file.file.read()
    try:
        rascunho = uc.executar(arquivo_pdf=conteudo, isbn=isbn, isni=isni)
    except Exception as exc:
        codigo = getattr(exc, "codigo_http", None) or 500
        raise HTTPException(status_code=codigo, detail=str(exc))

    return {
        "obra_id": rascunho.obra_id,
        "fonte_vencedora": rascunho.fonte_vencedora,
        "rascunho": {
            campo: {
                "valor": c.valor,
                "status": c.status,
                "confianca": c.confianca,
                "fonte": c.fonte,
                "sugestao_modelo": c.sugestao_modelo,
                "motivo_incerteza": c.motivo_incerteza,
            }
            for campo, c in rascunho.campos.items()
        },
        "campos_preenchidos": rascunho.campos_preenchidos,
        "campos_vazios": rascunho.campos_vazios,
        "campos_incertos": rascunho.campos_incertos,
        "sugestoes_catalogador": rascunho.sugestoes_catalogador,
        "fontes_consultadas": rascunho.fontes_consultadas,
        "isni_datas": rascunho.isni_datas,
        "status_catalogacao": "rascunho",
    }


# ---------------- Etapa 2: catalogar ----------------


@router.post("/catalogar", status_code=status.HTTP_201_CREATED)
def catalogar(
    request: Request,
    arquivo: UploadFile = File(...),
    metadados: str = Form(...),
) -> Dict[str, Any]:
    """Etapa 2: salva PDF + metadados em disco e indexa no Qdrant (R-BIB-03)."""
    uc = _caso_uso(request, "catalogar_obra")
    try:
        metadados_obj = json.loads(metadados)
    except json.JSONDecodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"metadados JSON invalido: {exc}",
        )

    from src.domain.bibliotecaria.entities import Obra

    try:
        obra = Obra(**metadados_obj)
    except (TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        )

    pdf_bytes = arquivo.file.read()
    try:
        resultado = uc.executar(pdf_bytes=pdf_bytes, metadados_revisados=obra)
    except Exception as exc:
        codigo = getattr(exc, "codigo_http", None) or 500
        raise HTTPException(status_code=codigo, detail=str(exc))

    return resultado


# ---------------- Listagem de obras ----------------


@router.get("/obras", status_code=status.HTTP_200_OK)
def listar_obras(request: Request) -> Dict[str, Any]:
    """Lista obras catalogadas (leitura primaria do filesystem)."""
    arquivo = getattr(request.app.state, "arquivo_fake", None)
    if arquivo is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="repositorio de obras nao inicializado",
        )
    acervo = arquivo.listar_acervo()
    obras: List[Dict[str, Any]] = []
    for item in acervo:
        metadados = arquivo.ler_metadados(item["slug_autor"], item["slug_obra"])
        obras.append(
            {
                "obra_id": metadados.get("obra_id"),
                "slug_autor": item["slug_autor"],
                "slug_obra": item["slug_obra"],
                "autor": metadados.get("autor"),
                "obra": metadados.get("obra"),
                "ano": metadados.get("ano"),
                "isbn": metadados.get("isbn"),
                "isni": metadados.get("isni"),
                "area_conhecimento": metadados.get("area_conhecimento"),
                "tema": metadados.get("tema"),
                "posicao": metadados.get("posicao"),
                "regiao": metadados.get("regiao"),
                "status_catalogacao": metadados.get("status_catalogacao", "rascunho"),
                "chunks": metadados.get("chunks", 0),
                "caminho_pdf": item.get("caminho_pdf"),
                "caminho_metadados": item.get("caminho_metadados"),
            }
        )
    return {"obras": obras, "total": len(obras)}


# ---------------- Reindexacao do acervo ----------------


@router.post("/reindexar", status_code=status.HTTP_200_OK)
def reindexar(
    request: Request,
    body: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Reindexa o acervo inteiro a partir do disco."""
    uc = _caso_uso(request, "reindexar_acervo")
    limpar_colecao = False
    if body and isinstance(body, dict):
        limpar_colecao = bool(body.get("limpar_colecao", False))
    try:
        return uc.executar(limpar_colecao=limpar_colecao)
    except Exception as exc:
        codigo = getattr(exc, "codigo_http", None) or 503
        raise HTTPException(status_code=codigo, detail=str(exc))
