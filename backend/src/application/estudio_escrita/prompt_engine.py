"""Prompt engine for the EstudioEscrita generation context.

Builds the complete prompt sent to the NVIDIA NIM writer model, injecting
sections (a) through (i) in the explicit order required by spec 03, Section 4,
and exposes a pure missing-section scan operation.
"""

from __future__ import annotations

from typing import List, Optional


class PromptEngine:
    """Assembles the generation prompt from unit data, route data, author
    metadata (ISNI), previous-units summary and RAG snippets."""

    # Mandatory sections in explicit order (a -> i).
    SECOES = ["a", "b", "c", "d", "e", "f", "g", "h", "i"]

    def montar_prompt(
        self,
        frontmatter: dict,
        instrucao: str,
        autor_metadados: Optional[dict] = None,
        resumo_anteriores: str = "",
        trechos_rag: Optional[List[str]] = None,
    ) -> str:
        autor_metadados = autor_metadados or {}
        trechos_rag = trechos_rag or []

        nome_autor = autor_metadados.get("nome", "autor desconhecido")
        ano_morte = autor_metadados.get("ano_morte")

        secoes = []

        # (a) Voz autoral — regra fixa do contexto
        secoes.append(
            "## (a) Voz autoral\n"
            "Escreva em portugues do Brasil, com tratamento direto ao leitor "
            "('voce') e tom de nao-ficcao. Seja claro, objetivo e direto."
        )

        # (b) Regra dura anti-anacronismo — data de morte via ISNI / metadados
        if ano_morte is not None:
            secoes.append(
                f"## (b) Regra dura anti-anacronismo\n"
                f"O autor '{nome_autor}' faleceu em {ano_morte}. E proibido "
                f"atribuir a autores historicos fatos, inovacoes, tecnologias, "
                f"conceitos ou eventos posteriores a essa data. Se houver risco "
                f"de anacronismo, o modelo deve sinalizar ou evitar."
            )
        else:
            secoes.append(
                "## (b) Regra dura anti-anacronismo\n"
                "Nao ha data de morte do autor disponivel (ISNI/metadados "
                "incompletos). O modelo deve evitar atribuir fatos posteriores "
                "a autores historicos sem base confirmada."
            )

        # (c) Resumo das unidades anteriores ja escritas (anti-repeticao)
        secoes.append(
            "## (c) Resumo das unidades anteriores ja escritas\n"
            f"{resumo_anteriores if resumo_anteriores else 'Nenhuma unidade anterior escrita ainda.'}\n"
            "Nao repita argumentos ja desenvolvidos nas unidades anteriores."
        )

        # (d) Trechos recuperados da BibliotecarIA (RAG)
        if trechos_rag:
            trechos_texto = "\n".join(f"- {t}" for t in trechos_rag)
        else:
            trechos_texto = "Nenhum trecho recuperado (rag_query vazio ou sem resultados)."
        secoes.append(
            "## (d) Trechos recuperados da BibliotecarIA (RAG)\n"
            f"{trechos_texto}"
        )

        # (e) Evidencias obrigatorias
        evidencias = frontmatter.get("evidencias_obrigatorias") or []
        secoes.append(
            "## (e) Evidencias obrigatorias\n"
            + ("\n".join(f"- {e}" for e in evidencias) if evidencias else "Nenhuma.")
        )

        # (f) Desenvolvimentos obrigatorios
        desenvolvimentos = frontmatter.get("desenvolvimentos_obrigatorios") or []
        secoes.append(
            "## (f) Desenvolvimentos obrigatorios\n"
            + ("\n".join(f"- {d}" for d in desenvolvimentos) if desenvolvimentos else "Nenhum.")
        )

        # (g) Escopo excluido
        escopo = frontmatter.get("escopo_excluido") or []
        secoes.append(
            "## (g) Escopo excluido\n"
            + ("\n".join(f"- Nao abordar: {g}" for g in escopo) if escopo else "Nenhum.")
        )

        # (h) Tamanho esperado
        tamanho = frontmatter.get("tamanho_esperado")
        secoes.append(
            "## (h) Tamanho esperado\n"
            f"{tamanho if tamanho is not None else 'nao informado'} palavras/caracteres."
        )

        # (i) Instrucao da unidade
        secoes.append(f"## (i) # Instrucao\n{instrucao}")

        return "\n\n".join(secoes)

    def varredura_secoes_ausentes(
        self,
        frontmatter: dict,
        autor_metadados: Optional[dict] = None,
    ) -> List[str]:
        """Pure missing-section scan: given a unit, reports which of sections
        (a)-(i) could not be filled. Does NOT send anything to the LLM."""
        autor_metadados = autor_metadados or {}
        ausentes: List[str] = []

        if autor_metadados.get("ano_morte") is None:
            ausentes.append("b")
        if not frontmatter.get("rag_query"):
            ausentes.append("d")
        if not frontmatter.get("evidencias_obrigatorias"):
            ausentes.append("e")
        if not frontmatter.get("desenvolvimentos_obrigatorios"):
            ausentes.append("f")
        if frontmatter.get("tamanho_esperado") is None:
            ausentes.append("h")
        if not frontmatter.get("instrucao"):
            ausentes.append("i")

        # (a) is a fixed rule, always present; (g) may be legitimately empty.
        return ausentes
