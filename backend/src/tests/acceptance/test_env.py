"""Teste de aceitação AC-08: .env valido e completo.

Lê o .env da raiz do repositorio e afirma:
- presença de todas as variaveis obrigatorias da Seção 6 (nao vazias);
- NVIDIA_WRITER_DEFAULT esta contido em NVIDIA_WRITER_OPTIONS.
"""

from pathlib import Path

import pytest

from src.infrastructure.config.validator import (
    carregar_dotenv,
    validar,
    ConfiguracaoInvalida,
    VARIAVEIS_OBRIGATORIAS,
)

# backend/src/tests/acceptance/test_env.py -> parents[4] = raiz do repositorio.
RAIZ = Path(__file__).resolve().parents[4]
CAMINHO_ENV = RAIZ / ".env"


def test_env_arquivo_existe():
    assert CAMINHO_ENV.exists(), f".env nao encontrado em {CAMINHO_ENV}"


def test_env_variaveis_obrigatorias_presentes_nao_vazias():
    variaveis = carregar_dotenv(str(CAMINHO_ENV))
    faltando = [c for c in VARIAVEIS_OBRIGATORIAS if not variaveis.get(c, "").strip()]
    assert not faltando, f"variaveis obrigatorias ausentes/vazias: {faltando}"


def test_env_writer_default_contido_em_writer_options():
    variaveis = carregar_dotenv(str(CAMINHO_ENV))
    options = [o.strip() for o in variaveis["NVIDIA_WRITER_OPTIONS"].split(",") if o.strip()]
    default = variaveis["NVIDIA_WRITER_DEFAULT"].strip()
    assert default in options, (
        f"NVIDIA_WRITER_DEFAULT ('{default}') nao esta em NVIDIA_WRITER_OPTIONS ({options})"
    )


def test_env_validacao_estrita_sucesso():
    variaveis = carregar_dotenv(str(CAMINHO_ENV))
    # Nao deve levantar ConfiguracaoInvalida.
    validar(variaveis)


def test_env_validacao_rejeita_variavel_obrigatoria_ausente():
    variaveis = dict(carregar_dotenv(str(CAMINHO_ENV)))
    variaveis.pop("NVIDIA_API_KEY", None)
    with pytest.raises(ConfiguracaoInvalida):
        validar(variaveis)
