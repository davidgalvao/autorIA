"""Deterministic Quality Gate (no LLM).

Pure function: (texto_gerado, unidade_meta, metadados_autor) => resultado.
Implements QG-1 to QG-5 per spec 03, Section 5.
"""

from __future__ import annotations

import re
from typing import List, Optional

from src.domain.estudio_escrita.entities import QualityGateResultado

STATUS_APROVADO = "APROVADO"
STATUS_REPROVADO = "REPROVADO"

_ANO_RE = re.compile(r"\b(1\d{3}|2\d{3})\b")


def _contem(texto: str, item: str) -> bool:
    """Case-insensitive substring containment (keyword/chunk match)."""
    return item.strip().lower() in texto.lower()


class QualityGate:
    """Deterministic quality gate: validates a generated text against the
    frontmatter constraints without calling any LLM."""

    def validar(
        self,
        texto: str,
        evidencias_obrigatorias: Optional[List[str]] = None,
        desenvolvimentos_obrigatorios: Optional[List[str]] = None,
        escopo_excluido: Optional[List[str]] = None,
        tamanho_esperado: Optional[int] = None,
        metadados_autor: Optional[dict] = None,
    ) -> QualityGateResultado:
        evidencias = list(evidencias_obrigatorias or [])
        desenvolvimentos = list(desenvolvimentos_obrigatorios or [])
        escopo = list(escopo_excluido or [])
        metadados = metadados_autor or {}

        pendencias: List[str] = []
        alertas: List[str] = []

        # QG-1: cobertura de evidencias obrigatorias
        for item in evidencias:
            if not _contem(texto, item):
                pendencias.append(f"evidencia ausente {item}")

        # QG-2: cobertura de desenvolvimentos obrigatorios
        for item in desenvolvimentos:
            if not _contem(texto, item):
                pendencias.append(f"desenvolvimento ausente {item}")

        # QG-3: escopo excluido nao deve aparecer no texto
        for item in escopo:
            if _contem(texto, item):
                pendencias.append(f"escopo excluido presente {item}")

        # QG-4: tamanho esperado dentro de +-20%
        if tamanho_esperado is not None and tamanho_esperado > 0:
            total_palavras = len(texto.split())
            limite_inferior = 0.8 * tamanho_esperado
            limite_superior = 1.2 * tamanho_esperado
            if not (limite_inferior <= total_palavras <= limite_superior):
                pendencias.append(
                    f"tamanho fora da margem ({total_palavras} palavras, "
                    f"esperado {tamanho_esperado} +-20%)"
                )

        # QG-5: deteccao simples de anacronismo (alerta, nao bloqueia)
        ano_morte = metadados.get("ano_morte")
        if ano_morte is not None:
            for match in _ANO_RE.finditer(texto):
                ano = int(match.group(0))
                if ano > int(ano_morte):
                    alertas.append(f"anacronismo: ano {ano}")

        status = STATUS_APROVADO if not pendencias else STATUS_REPROVADO
        return QualityGateResultado(status=status, pendencias=pendencias, alertas=alertas)
