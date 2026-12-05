"""Teste de aceitação (isolamento de camadas / AC-06).

Verifica os invariantes de Clean Architecture da Seção 3 da spec 00:
1. domain/ nao importa nada de application/, infrastructure/ ou entrypoints/.
2. application/ importa apenas domain/.
3. infrastructure/ importa domain/ e application/ (nao entrypoints).
4. entrypoints/ importa application/ (wiring de infrastructure so em main.py).

A varredura eh estatica (AST) sobre os fontes de backend/src/.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

# backend/src/tests/acceptance/test_layers.py -> parents[3] = backend/, parents[4] = raiz.
SRC = Path(__file__).resolve().parents[3] / "src"

CAMADAS = ("domain", "application", "infrastructure", "entrypoints")

# Camadas de destino permitidas por camada de origem.
ALVO_PERMITIDO = {
    "domain": frozenset(),                         # nao importa nenhuma camada externa
    "application": frozenset({"domain"}),          # so domain
    "infrastructure": frozenset({"domain", "application"}),
    "entrypoints": frozenset({"application"}),     # wiring de infra so em main.py (fora desta pasta)
}

# main.py eh o bootstrap e faz o wiring de infrastructure (excecao prevista na regra 4).
ARQUIVOS_IGNORADOS = {"main.py"}


def _camada_de(caminho: Path) -> str | None:
    try:
        partes = caminho.relative_to(SRC).parts
    except ValueError:
        return None
    if not partes or partes[0] not in CAMADAS:
        return None
    ultimo = partes[-1]
    if ultimo == "__init__.py" or ultimo in ARQUIVOS_IGNORADOS:
        # __init__.py vazio e main.py nao sao alvo da regra de direcao.
        return partes[0] if partes[0] in CAMADAS else None
    return partes[0]


def _alvos_da_importacao(node: ast.AST, caminho: Path) -> list[str]:
    """Resolve a camada de destino de um node de importacao."""
    alvos: list[str] = []

    if isinstance(node, ast.Import):
        for apelido in node.names:
            raiz = apelido.name.split(".")[0]
            alvos.extend(_resolver_camada(raiz, apelido.name, caminho))
    elif isinstance(node, ast.ImportFrom):
        modulo = node.module or ""
        nivel = node.level or 0  # numero de pontos em 'from . x import'
        alvos.extend(_resolver_camada_relativa(nivel, modulo, caminho))

    return alvos


def _resolver_camada(raiz: str, nome_completo: str, caminho: Path) -> list[str]:
    """Para importacoes absolutas tipo 'src.domain.x' ou 'domain.x'."""
    partes = nome_completo.split(".")
    if partes[0] == "src" and len(partes) > 1 and partes[1] in CAMADAS:
        return [partes[1]]
    if partes[0] in CAMADAS:
        return [partes[0]]
    return []  # stdlib / terceiros / pacote raiz 'src' nao eh uma camada


def _resolver_camada_relativa(nivel: int, modulo: str, caminho: Path) -> list[str]:
    """Resolve importacoes relativas ('from .x import', 'from ..app.y import')."""
    try:
        pacote = caminho.parent.relative_to(SRC).parts
    except ValueError:
        return []
    # Sobe 'nivel' pacotes a partir do pacote atual.
    base = list(pacote[: max(0, len(pacote) - nivel)])
    if modulo:
        base.extend(modulo.split("."))
    if base and base[0] in CAMADAS:
        return [base[0]]
    return []


def _coletar_fontes():
    fontes = []
    for camada in CAMADAS:
        dir_camada = SRC / camada
        if not dir_camada.exists():
            continue
        for arquivo in dir_camada.rglob("*.py"):
            if arquivo.name == "__init__.py":
                continue
            fontes.append((camada, arquivo))
    return fontes


def test_nao_existe_violacao_de_isolamento_de_camadas():
    """Nenhum modulo importa uma camada nao permitida (setas apontam para dentro)."""
    violacoes = []
    for origem_camada, arquivo in _coletar_fontes():
        try:
            arvore = ast.parse(arquivo.read_text(encoding="utf-8"))
        except SyntaxError:
            continue  # nao falha por sintaxe; foca na direcao de importacao
        for no in ast.walk(arvore):
            if not isinstance(no, (ast.Import, ast.ImportFrom)):
                continue
            for alvo in _alvos_da_importacao(no, arquivo):
                if alvo == origem_camada:
                    continue  # mesma camada: permitido
                if alvo in ALVO_PERMITIDO.get(origem_camada, frozenset()):
                    continue  # direcao permitida
                violacoes.append(
                    f"{arquivo.relative_to(SRC)}: linha {no.lineno} "
                    f"importa camada '{alvo}' (origem '{origem_camada}' nao pode)"
                )
    assert not violacoes, "Violacoes de isolamento de camadas:\n" + "\n".join(violacoes)


def test_domain_nao_importa_camadas_externas():
    """Invariante 1: domain/ nao importa application/infrastructure/entrypoints."""
    for origem_camada, arquivo in _coletar_fontes():
        if origem_camada != "domain":
            continue
        try:
            arvore = ast.parse(arquivo.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        for no in ast.walk(arvore):
            if not isinstance(no, (ast.Import, ast.ImportFrom)):
                continue
            for alvo in _alvos_da_importacao(no, arquivo):
                assert alvo in {"domain", None}, (
                    f"{arquivo.relative_to(SRC)}:{no.lineno} domain importa camada externa '{alvo}'"
                )
