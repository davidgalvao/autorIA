"""Validador de estrutura de unidade (IPortoValidadorEstruturaUnidade).

Valida presença e consistencia dos campos obrigatorios do frontmatter
(spec 02, secao 3.3). Retorna lista de erros (vazia se valido).
"""

from __future__ import annotations

from typing import Dict, List

CAMPOS_OBRIGATORIOS = [
    "id",
    "tese",
    "rag_query",
    "temas_busca",
    "fontes_prioritarias",
    "evidencias_obrigatorias",
    "desenvolvimentos_obrigatorios",
    "escopo_excluido",
    "tamanho_esperado",
]


class ValidadorEstruturaUnidade:
    def validar(self, frontmatter: Dict, exigir_todos: bool = True) -> List[str]:
        erros: List[str] = []

        if not isinstance(frontmatter, dict):
            return ["frontmatter deve ser um objeto"]

        # Campos a verificar: todos os obrigatorios (criacao) ou apenas os
        # presentes no frontmatter informado (atualizacao parcial).
        if exigir_todos:
            campos_a_verificar = list(CAMPOS_OBRIGATORIOS)
        else:
            campos_a_verificar = [c for c in CAMPOS_OBRIGATORIOS if c in frontmatter]

        for campo in campos_a_verificar:
            if campo not in frontmatter or frontmatter[campo] is None:
                erros.append(f"campo obrigatorio ausente: {campo}")

        # tamanho_esperado: so valida se presente.
        if "tamanho_esperado" in frontmatter:
            tamanho = frontmatter.get("tamanho_esperado")
            if isinstance(tamanho, bool) or not isinstance(tamanho, int) or tamanho <= 0:
                erros.append("tamanho_esperado deve ser inteiro estritamente positivo")

        # fontes_prioritarias: so valida se presente.
        if "fontes_prioritarias" in frontmatter:
            fontes = frontmatter.get("fontes_prioritarias")
            if isinstance(fontes, list):
                for indice, item in enumerate(fontes):
                    if not isinstance(item, dict):
                        erros.append(f"fontes_prioritarias[{indice}] deve ser um objeto")
                        continue
                    autor = item.get("autor")
                    obra = item.get("obra_contem")
                    if not autor or not str(autor).strip():
                        erros.append(f"fontes_prioritarias[{indice}].autor nao pode ser vazio")
                    if not obra or not str(obra).strip():
                        erros.append(
                            f"fontes_prioritarias[{indice}].obra_contem nao pode ser vazio"
                        )

        return erros
