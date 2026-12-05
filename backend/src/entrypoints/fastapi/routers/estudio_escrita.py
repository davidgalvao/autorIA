"""Entry-point router of the EstudioEscrita context (spec 03, Sections 6, 7, 9).

Endpoints under /api/estudio:
- POST   /api/estudio/gerar-unidade   (streaming SSE)
- POST   /api/estudio/revisar-cirurgico (streaming SSE)
- GET    /api/estudio/modelos
- GET    /api/estudio/sessoes/{roteiro_id}

Depends only on application/ (use cases). Adapter wiring happens in main.py,
which injects the use cases into app.state.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import StreamingResponse

from src.domain.estudio_escrita.entities import SessaoEscrita
from src.domain.estudio_escrita.excecoes import (
    ErroDominio,
    ModeloInvalido,
    NIMIndisponivel,
    UnidadeJaAprovada,
    UnidadeNaoEncontrada,
)

router = APIRouter(tags=["estudio_escrita"])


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
        return HTTPException(status_code=exc.codigo_http, detail=str(exc.mensagem))
    return HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))


async def _ler_body(request: Request) -> Optional[Dict[str, Any]]:
    try:
        body = await request.json()
    except Exception:
        return None
    return body if isinstance(body, dict) else None


# ---------------- POST /api/estudio/modelos ----------------


@router.get("/modelos", status_code=status.HTTP_200_OK)
def listar_modelos(request: Request) -> Dict[str, Any]:
    """Lista modelos disponiveis do Estudio de Escrita (NVIDIA_WRITER_OPTIONS)."""
    settings = getattr(request.app.state, "settings", None)
    if settings is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="configuracao nao inicializada",
        )
    from src.application.estudio_escrita.use_cases import listar_modelos as _lm

    return _lm(settings)


# ---------------- POST /api/estudio/gerar-unidade (SSE) ----------------


@router.post("/gerar-unidade", status_code=status.HTTP_200_OK)
async def gerar_unidade(request: Request):
    """Gera o texto de uma unidade em streaming SSE.

    Eventos: iniciado -> (fragmento)* -> qualitygate -> (concluido | erro).
    Content-Type: text/event-stream.

    Erros de pre-condicao (modelo invalido, unidade nao encontrada, unidade
    ja aprovada) sao devolvidos com o codigo HTTP adequado ANTES de iniciar o
    stream, para que o StreamingResponse nao comprometa o status 200.
    """
    uc = _caso_uso(request, "uc_gerar_unidade")
    body = await _ler_body(request)
    if body is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="corpo da requisicao malformado"
        )

    roteiro_id = body.get("roteiro_id")
    unidade_id = body.get("unidade_id")
    modelo_selecionado = body.get("modelo_selecionado")
    if not roteiro_id or not unidade_id or not modelo_selecionado:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="roteiro_id, unidade_id e modelo_selecionado sao obrigatorios",
        )

    # Pre-condicoes sincronas (antes de comprometer o status 200 do stream).
    try:
        SessaoEscrita.validar_modelo(modelo_selecionado, uc.modelos_opcoes)
    except ModeloInvalido as exc:
        raise HTTPException(status_code=exc.codigo_http, detail=str(exc.mensagem))

    try:
        unidade = uc.leitor_roteiro.ler_unidade(roteiro_id, unidade_id)
    except UnidadeNaoEncontrada as exc:
        raise HTTPException(status_code=exc.codigo_http, detail=str(exc.mensagem))
    capitulo_id = unidade.get("capitulo_id")
    if uc.repositorio.ler(roteiro_id, capitulo_id, unidade_id) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"unidade {unidade_id} ja possui .gerado aprovado; use revisao cirurgica",
        )

    async def event_generator():
        try:
            resultado = uc.executar(
                roteiro_id=roteiro_id,
                unidade_id=unidade_id,
                modelo_selecionado=modelo_selecionado,
                metadados_autor=body.get("metadados_autor"),
            )
        except NIMIndisponivel as exc:
            yield f"event: erro\ndata: {{\"codigo\": {exc.codigo}, \"mensagem\": \"{exc.mensagem}\"}}\n\n"
            return
        except ErroDominio as exc:
            yield f"event: erro\ndata: {{\"codigo\": {exc.codigo_http}, \"mensagem\": \"{exc.mensagem}\"}}\n\n"
            return

        # Emit events in mandatory order: iniciado -> (fragmento)* -> qualitygate -> (concluido | erro)
        for evento in resultado["eventos"]:
            payload = evento.get("payload", {})
            yield f"event: {evento['evento']}\ndata: {_json(payload)}\n\n"

        if resultado.get("erro"):
            yield f"event: erro\ndata: {{\"codigo\": 502, \"mensagem\": \"NIM indisponível\"}}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


# ---------------- POST /api/estudio/revisar-cirurgico (SSE) ----------------


@router.post("/revisar-cirurgico", status_code=status.HTTP_200_OK)
async def revisar_cirurgico(request: Request):
    """Revisao cirurgica em streaming SSE.

    Eventos: sugestao* -> concluido(texto_antes, texto_depois).
    Content-Type: text/event-stream.
    """
    uc = _caso_uso(request, "uc_revisar_trecho")
    body = await _ler_body(request)
    if body is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="corpo da requisicao malformado"
        )

    roteiro_id = body.get("roteiro_id")
    unidade_id = body.get("unidade_id")
    trecho_selecionado = body.get("trecho_selecionado")
    comando = body.get("comando")
    modelo_selecionado = body.get("modelo_selecionado")
    if not all([roteiro_id, unidade_id, trecho_selecionado, comando, modelo_selecionado]):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="todos os campos sao obrigatorios",
        )

    async def event_generator():
        contexto = {
            "roteiro_id": roteiro_id,
            "unidade_id": unidade_id,
            "revisao_id": f"rev-{roteiro_id}-{unidade_id}",
        }
        try:
            resultado = uc.executar(
                trecho=trecho_selecionado,
                comando=comando,
                contexto=contexto,
            )
        except ErroDominio as exc:
            yield f"event: erro\ndata: {{\"codigo\": {exc.codigo_http}, \"mensagem\": \"{exc.mensagem}\"}}\n\n"
            return

        texto_depois = resultado.get("texto_depois")
        texto_antes = resultado.get("texto_antes")
        sugestao = resultado.get("sugestao")

        if sugestao:
            yield f"event: sugestao\ndata: {{\"delta\": {_json(sugestao)}}}\n\n"
        yield f"event: concluido\ndata: {_json({'texto_antes': texto_antes, 'texto_depois': texto_depois})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


# ---------------- GET /api/estudio/sessoes/{roteiro_id} ----------------


@router.get("/sessoes/{roteiro_id}", status_code=status.HTTP_200_OK)
def listar_sessoes(request: Request, roteiro_id: str) -> Dict[str, Any]:
    """Historico de sessoes de escrita de um roteiro (memoria/camada de aplicacao)."""
    # Sessoes e revisoes sao registradas em memoria/camada de aplicacao
    # (sem banco relacional neste contexto). Devolve vazio por padrao.
    return {"roteiro_id": roteiro_id, "sessoes": []}


def _json(obj: Any) -> str:
    import json

    return json.dumps(obj, ensure_ascii=False)
