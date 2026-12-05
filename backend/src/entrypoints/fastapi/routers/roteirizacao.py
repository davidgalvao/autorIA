"""Routers de entrada do contexto Roteirizacao (spec 02, secao 6).

Endpoints sob /api/roteiros:
- POST   /api/roteiros
- GET    /api/roteiros
- GET    /api/roteiros/{roteiro_id}
- POST   /api/roteiros/{roteiro_id}/capitulos
- GET    /api/roteiros/{roteiro_id}/capitulos/{capitulo_id}
- POST   /api/roteiros/{roteiro_id}/capitulos/{capitulo_id}/unidades
- GET    /api/roteiros/{roteiro_id}/unidades/{unidade_id}
- PUT    /api/roteiros/{roteiro_id}/unidades/{unidade_id}
- DELETE /api/roteiros/{roteiro_id}/unidades/{unidade_id}
- GET    /api/roteiros/{roteiro_id}/proxima-unidade-pendente

Dependem apenas de application/ (casos de uso). O wiring de adaptadores
ocorre em main.py, que injeta os casos de uso em app.state.
Nao acessa Qdrant nem NVIDIA NIM (somente filesystem de roteiros).
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, HTTPException, Request, status

from src.domain.roteirizacao.excecoes import ErroDominio, RoteiroNaoEncontrado

router = APIRouter(prefix="/api/roteiros", tags=["roteirizacao"])


def _caso_uso(request: Request, nome: str):
    caso = getattr(request.app.state, nome, None)
    if caso is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"caso de uso '{nome}' nao inicializado",
        )
    return caso


def _mapear_erro(exc: Exception) -> HTTPException:
    if isinstance(exc, ErroDominio):
        return HTTPException(status_code=exc.codigo_http, detail=str(exc))
    return HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))


async def _ler_body(request: Request) -> Optional[Dict[str, Any]]:
    """Lê o corpo JSON da requisição (endereça request.json() ser corrotina)."""
    try:
        body = await request.json()
    except Exception:
        return None
    return body if isinstance(body, dict) else None


# ---------------- POST /api/roteiros ----------------


@router.post("", status_code=status.HTTP_201_CREATED)
async def criar_roteiro(request: Request) -> Dict[str, Any]:
    """Cria um livro/roteiro a partir de uma obra ja catalogada."""
    uc = _caso_uso(request, "criar_roteiro")
    body = await _ler_body(request)
    if body is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="corpo da requisicao malformado"
        )
    try:
        return uc.executar(
            roteiro_id=body.get("id"),
            slug_autor=body.get("slug_autor"),
            slug_obra=body.get("slug_obra"),
            titulo=body.get("titulo"),
        )
    except ErroDominio as exc:
        raise _mapear_erro(exc)


# ---------------- GET /api/roteiros ----------------


@router.get("", status_code=status.HTTP_200_OK)
def listar_roteiros(request: Request) -> Dict[str, Any]:
    """Lista todos os roteiros existentes (leitura primaria do filesystem)."""
    uc = _caso_uso(request, "listar_roteiros")
    try:
        return uc.executar()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"falha de leitura do filesystem: {exc}",
        )


# ---------------- GET /api/roteiros/{roteiro_id} ----------------


@router.get("/{roteiro_id}", status_code=status.HTTP_200_OK)
def ler_roteiro(request: Request, roteiro_id: str) -> Dict[str, Any]:
    """Detalhe de um roteiro com capítulos e unidades (metadados)."""
    uc = _caso_uso(request, "ler_roteiro")
    try:
        resultado = uc.executar(roteiro_id)
    except RoteiroNaoEncontrado as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    if resultado is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"roteiro nao encontrado: {roteiro_id}",
        )
    return resultado


# ---------------- POST /api/roteiros/{roteiro_id}/capitulos ----------------


@router.post("/{roteiro_id}/capitulos", status_code=status.HTTP_201_CREATED)
async def criar_capitulo(request: Request, roteiro_id: str) -> Dict[str, Any]:
    """Cria um capítulo dentro de um roteiro (gera meta.yaml no disco)."""
    uc = _caso_uso(request, "criar_capitulo")
    body = await _ler_body(request)
    if body is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="corpo da requisicao malformado"
        )
    try:
        return uc.executar(roteiro_id=roteiro_id, capitulo=body)
    except ErroDominio as exc:
        raise _mapear_erro(exc)


# ---------------- GET /api/roteiros/{roteiro_id}/capitulos/{capitulo_id} ----------------


@router.get("/{roteiro_id}/capitulos/{capitulo_id}", status_code=status.HTTP_200_OK)
def ler_capitulo(request: Request, roteiro_id: str, capitulo_id: str) -> Dict[str, Any]:
    """Capítulo com suas unidades (metadados das unidades)."""
    uc = _caso_uso(request, "ler_capitulo")
    try:
        resultado = uc.executar(roteiro_id, capitulo_id)
    except RoteiroNaoEncontrado as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    if resultado is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"roteiro ou capitulo nao encontrado: {capitulo_id}",
        )
    return resultado


# ---------------- POST /api/roteiros/{roteiro_id}/capitulos/{capitulo_id}/unidades ----------------


@router.post(
    "/{roteiro_id}/capitulos/{capitulo_id}/unidades",
    status_code=status.HTTP_201_CREATED,
)
async def criar_unidade(
    request: Request, roteiro_id: str, capitulo_id: str
) -> Dict[str, Any]:
    """Cria uma unidade (grava .md com frontmatter valido + # Instrucao + corpo)."""
    uc = _caso_uso(request, "criar_unidade")
    body = await _ler_body(request)
    if body is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="corpo da requisicao malformado"
        )
    try:
        return uc.executar(
            roteiro_id=roteiro_id, capitulo_id=capitulo_id, unidade=body
        )
    except ErroDominio as exc:
        raise _mapear_erro(exc)


# ---------------- GET /api/roteiros/{roteiro_id}/unidades/{unidade_id} ----------------


@router.get("/{roteiro_id}/unidades/{unidade_id}", status_code=status.HTTP_200_OK)
def ler_unidade(request: Request, roteiro_id: str, unidade_id: str) -> Dict[str, Any]:
    """Conteudo completo da unidade: frontmatter, # Instrucao, corpo e .gerado.md."""
    uc = _caso_uso(request, "ler_unidade")
    try:
        resultado = uc.executar(roteiro_id, unidade_id=unidade_id)
    except RoteiroNaoEncontrado as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    if resultado is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"roteiro ou unidade nao encontrado: {unidade_id}",
        )
    return resultado


# ---------------- PUT /api/roteiros/{roteiro_id}/unidades/{unidade_id} ----------------


@router.put("/{roteiro_id}/unidades/{unidade_id}", status_code=status.HTTP_200_OK)
async def atualizar_unidade(
    request: Request, roteiro_id: str, unidade_id: str
) -> Dict[str, Any]:
    """Atualiza frontmatter e/ou corpo de uma unidade existente."""
    uc = _caso_uso(request, "atualizar_unidade")
    body = await _ler_body(request)
    if not isinstance(body, dict) or not body:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="nenhum campo informado para atualizacao",
        )
    try:
        return uc.executar(
            roteiro_id=roteiro_id,
            unidade_id=unidade_id,
            campos=body,
        )
    except ErroDominio as exc:
        raise _mapear_erro(exc)


# ---------------- DELETE /api/roteiros/{roteiro_id}/unidades/{unidade_id} ----------------


@router.delete("/{roteiro_id}/unidades/{unidade_id}", status_code=status.HTTP_200_OK)
def excluir_unidade(request: Request, roteiro_id: str, unidade_id: str) -> Dict[str, Any]:
    """Exclui uma unidade (remove .md e .gerado.md)."""
    uc = _caso_uso(request, "excluir_unidade")
    try:
        return uc.executar(roteiro_id=roteiro_id, unidade_id=unidade_id)
    except ErroDominio as exc:
        raise _mapear_erro(exc)


# ---------------- GET /api/roteiros/{roteiro_id}/proxima-unidade-pendente ----------------


@router.get("/{roteiro_id}/proxima-unidade-pendente", status_code=status.HTTP_200_OK)
def proxima_unidade_pendente(request: Request, roteiro_id: str) -> Dict[str, Any]:
    """Retorna a proxima unidade sem .gerado.md (continuar o livro de onde parou)."""
    uc = _caso_uso(request, "proxima_unidade_pendente")
    try:
        return uc.executar(roteiro_id)
    except ErroDominio as exc:
        raise _mapear_erro(exc)
