"""Carregamento e validacao estrita de variaveis de ambiente (.env).

Implementa a porta IPortoConfiguracao. A validacao e rigorosa:
- todas as variaveis obrigatorias devem estar presentes e nao vazias;
- NVIDIA_WRITER_DEFAULT deve estar contido em NVIDIA_WRITER_OPTIONS.
Qualquer falha levanta ValueError (o backend nao inicializa com .env invalido).
"""

from __future__ import annotations

import os
from typing import Dict, List, Optional

from src.domain.shared.ports.configuracao import IPortoConfiguracao

# Variaveis obrigatorias do contrato (Seção 6 da spec 00).
VARIAVEIS_OBRIGATORIAS: List[str] = [
    "NVIDIA_API_KEY",
    "NVIDIA_BASE_URL",
    "NVIDIA_EMBED_MODEL",
    "NVIDIA_CATALOG_MODEL",
    "NVIDIA_WRITER_DEFAULT",
    "NVIDIA_WRITER_OPTIONS",
    "QDRANT_HOST",
    "QDRANT_PORT",
    "QDRANT_COLLECTION",
]


class ConfiguracaoInvalida(ValueError):
    """Erro levantado quando o .env nao atende ao contrato."""


def carregar_dotenv(caminho: str) -> Dict[str, str]:
    """Lê um arquivo .env e retorna um dicionario de variaveis.

    Ignora linhas em branco e comentarios (iniciados com #). Suporta
    aspas opcionais ao redor do valor. Nao substitui variaveis ja
    definidas no ambiente (o arquivo eh a fonte de verdade local).
    """
    variaveis: Dict[str, str] = {}
    if not os.path.exists(caminho):
        return variaveis
    with open(caminho, "r", encoding="utf-8") as arquivo:
        for linha_raw in arquivo:
            linha = linha_raw.strip()
            if not linha or linha.startswith("#"):
                continue
            if "=" not in linha:
                continue
            chave, _, valor = linha.partition("=")
            chave = chave.strip()
            valor = valor.strip()
            # Remove aspas circundantes, se houver.
            if len(valor) >= 2 and valor[0] == valor[-1] and valor[0] in ("'", '"'):
                valor = valor[1:-1]
            variaveis[chave] = valor
    return variaveis


def validar(variaveis: Dict[str, str]) -> None:
    """Valida rigorosamente as variaveis carregadas.

    Levanta ConfiguracaoInvalida com mensagem descritiva em caso de
    variavel obrigatoria ausente/vazia ou falha na regra de
    inclusao do escritor default nas opcoes.
    """
    faltando: List[str] = []
    for chave in VARIAVEIS_OBRIGATORIAS:
        valor = variaveis.get(chave, "").strip()
        if not valor:
            faltando.append(chave)
    if faltando:
        raise ConfiguracaoInvalida(
            "Variaveis de ambiente obrigatorias ausentes ou vazias: "
            + ", ".join(faltando)
        )

    options = [o.strip() for o in variaveis["NVIDIA_WRITER_OPTIONS"].split(",") if o.strip()]
    default = variaveis["NVIDIA_WRITER_DEFAULT"].strip()
    if default not in options:
        raise ConfiguracaoInvalida(
            "NVIDIA_WRITER_DEFAULT ('{}') nao esta contido em NVIDIA_WRITER_OPTIONS ({}).".format(
                default, options
            )
        )


def carregar_configuracao(caminho_env: str = ".env") -> Dict[str, str]:
    """Carrega e valida o .env. Retorna o dicionario de variaveis valido.

    As variaveis sao lidas do arquivo .env (quando existente) e
    complementadas com o ambiente do processo (os.environ), que e
    preenchido pelo Docker Compose via env_file. Isso faz a mesma funcao
    funcionar tanto no host (testes, arquivo .env) quanto no container
    (variaveis injetadas pelo compose).
    """
    variaveis = carregar_dotenv(caminho_env)
    # Mescla variaveis ja definidas no ambiente (env_file do compose), sem
    # sobrescrever valores explicitamente lidos do arquivo .env.
    for chave, valor in os.environ.items():
        variaveis.setdefault(chave, valor)
    validar(variaveis)
    return variaveis


class Settings(IPortoConfiguracao):
    """Adaptador pydantic-settings-like sobre o dicionario validado."""

    def __init__(self, variaveis: Dict[str, str]) -> None:
        self._variaveis = variaveis

    def get(self, chave: str, default: Optional[str] = None) -> Optional[str]:
        return self._variaveis.get(chave, default)

    def required(self, chave: str) -> str:
        valor = self._variaveis.get(chave)
        if not valor:
            raise ConfiguracaoInvalida(f"Variavel obrigatoria ausente: {chave}")
        return valor
