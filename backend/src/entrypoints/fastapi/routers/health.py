"""Router de saúde: GET /healthz.

Retorna HTTP 200 com corpo {"status": "ok"} quando o backend está operante.
Nenhuma dependência de infraestrutura é exigida para responder.
"""

from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/healthz")
def healthz() -> dict:
    """Endpoint de saúde vinculado a 127.0.0.1:8000 via docker-compose."""
    return {"status": "ok"}
