"""Teste de aceitação AC-03: backend responde em 127.0.0.1 via GET /healthz.

Verifica que o endpoint de saúde retorna HTTP 200 com corpo {"status": "ok"}.
"""

from fastapi.testclient import TestClient

from src.main import app


def test_healthz_retorna_http_200_e_status_ok():
    client = TestClient(app)
    resposta = client.get("/healthz")
    assert resposta.status_code == 200
    assert resposta.json() == {"status": "ok"}
