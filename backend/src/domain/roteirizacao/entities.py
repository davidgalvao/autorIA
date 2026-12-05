"""Entidades do contexto Roteirizacao.

Sem dependencias de frameworks ou camadas externas. Regras de negocio
(pureza de dominio) da spec 02, Seção 3.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import List, Optional

from src.domain.roteirizacao.excecoes import (
    CampoObrigatorioAusente,
    EstruturaInvalida,
    SlugInvalido,
    TamanhoEsperadoInvalido,
    UnidadeDuplicada,
)

_SLUG_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def _validar_slug(valor: str, campo: str = "id") -> str:
    if not isinstance(valor, str) or not _SLUG_RE.match(valor):
        raise SlugInvalido(f"{campo} deve ser um slug valido: {valor!r}")
    return valor


def _validar_nao_vazio(valor, campo: str) -> str:
    if valor is None or (isinstance(valor, str) and not valor.strip()):
        raise CampoObrigatorioAusente(f"campo obrigatorio ausente ou vazio: {campo}")
    return valor


def _validar_tamanho_esperado(valor) -> int:
    if isinstance(valor, bool) or not isinstance(valor, int) or valor <= 0:
        raise TamanhoEsperadoInvalido(
            f"tamanho_esperado deve ser inteiro estritamente positivo, recebido: {valor!r}"
        )
    return valor


def _validar_fontes_prioritarias(valor) -> List[dict]:
    if not isinstance(valor, list):
        raise CampoObrigatorioAusente("fontes_prioritarias deve ser uma lista")
    for item in valor:
        if not isinstance(item, dict):
            raise CampoObrigatorioAusente("cada item de fontes_prioritarias deve ser um objeto")
        _validar_nao_vazio(item.get("autor"), "fontes_prioritarias[].autor")
        _validar_nao_vazio(item.get("obra_contem"), "fontes_prioritarias[].obra_contem")
    return valor


_CAMPOS_OBRIGATORIOS_FRONTMATTER = [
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


def _agora_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class TextoGerado:
    """Versao aprovada/revisada de uma unidade (.gerado.md)."""

    unidade_id: str
    caminho: str
    conteudo: str
    versao: int = 1

    def __post_init__(self) -> None:
        if not self.unidade_id:
            raise CampoObrigatorioAusente("texto gerado requer unidade_id")
        if not self.caminho:
            raise CampoObrigatorioAusente("texto gerado requer caminho")
        if self.conteudo is None:
            raise CampoObrigatorioAusente("texto gerado requer conteudo")
        if self.versao < 1:
            self.versao = 1


@dataclass
class Unidade:
    """Um paragrafo de escrita; arquivo .md com frontmatter YAML + corpo.

    Invariantes de dominio (R-UNI-01 a R-UNI-05).
    """

    id: str
    roteiro_id: str
    capitulo_id: str
    tese: str
    rag_query: str
    temas_busca: List[str] = field(default_factory=list)
    fontes_prioritarias: List[dict] = field(default_factory=list)
    evidencias_obrigatorias: List[str] = field(default_factory=list)
    desenvolvimentos_obrigatorios: List[str] = field(default_factory=list)
    escopo_excluido: List[str] = field(default_factory=list)
    tamanho_esperado: int = 1
    instrucao: str = ""
    corpo: str = ""
    gerado_disponivel: bool = False
    conteudo_gerado: Optional[str] = None
    versao_gerado: Optional[int] = None
    caminho_arquivo: Optional[str] = None
    caminho_gerado: Optional[str] = None
    numero_ordem: int = 1

    def __post_init__(self) -> None:
        self.id = _validar_slug(self.id, "unidade.id")
        _validar_nao_vazio(self.roteiro_id, "roteiro_id")
        _validar_nao_vazio(self.capitulo_id, "capitulo_id")
        _validar_nao_vazio(self.tese, "tese")
        _validar_nao_vazio(self.rag_query, "rag_query")
        self.temas_busca = list(self.temas_busca or [])
        self.fontes_prioritarias = _validar_fontes_prioritarias(self.fontes_prioritarias)
        self.evidencias_obrigatorias = list(self.evidencias_obrigatorias or [])
        self.desenvolvimentos_obrigatorios = list(self.desenvolvimentos_obrigatorios or [])
        self.escopo_excluido = list(self.escopo_excluido or [])
        self.tamanho_esperado = _validar_tamanho_esperado(self.tamanho_esperado)
        _validar_nao_vazio(self.instrucao, "instrucao")
        if self.corpo is None:
            self.corpo = ""

    @property
    def frontmatter(self) -> dict:
        return {
            "id": self.id,
            "tese": self.tese,
            "rag_query": self.rag_query,
            "temas_busca": list(self.temas_busca),
            "fontes_prioritarias": [dict(item) for item in self.fontes_prioritarias],
            "evidencias_obrigatorias": list(self.evidencias_obrigatorias),
            "desenvolvimentos_obrigatorios": list(self.desenvolvimentos_obrigatorios),
            "escopo_excluido": list(self.escopo_excluido),
            "tamanho_esperado": self.tamanho_esperado,
        }

    def tem_gerado(self) -> bool:
        return self.gerado_disponivel and self.conteudo_gerado is not None


@dataclass
class Capitulo:
    """Pasta dentro de um roteiro; possui meta.yaml e unidades."""

    id: str
    numero: int
    titulo: str
    roteiro_id: str
    unidades: List[Unidade] = field(default_factory=list)
    status: str = "rascunho"
    resumo_gerado: Optional[str] = None
    meta_yaml_path: Optional[str] = None
    atualizado_em: Optional[str] = None

    def __post_init__(self) -> None:
        self.id = _validar_slug(self.id, "capitulo.id")
        if not isinstance(self.numero, int) or isinstance(self.numero, bool) or self.numero < 1:
            raise CampoObrigatorioAusente("numero do capitulo deve ser inteiro >= 1")
        _validar_nao_vazio(self.titulo, "titulo")
        _validar_nao_vazio(self.roteiro_id, "roteiro_id")
        if self.atualizado_em is None:
            self.atualizado_em = _agora_iso()

    def adicionar_unidade(self, unidade: Unidade) -> None:
        if any(u.id == unidade.id for u in self.unidades):
            raise UnidadeDuplicada(f"id de unidade ja existente no livro: {unidade.id}")
        self.unidades.append(unidade)
        self.atualizado_em = _agora_iso()


@dataclass
class LivroRoteiro:
    """Agregado raiz. Plano de escrita de uma obra (roteiro_id = slug do diretorio).

    Invariantes (R-ROTE-01 a R-ROTE-05).
    """

    id: str
    slug_autor: str
    slug_obra: str
    titulo: str
    status: str = "rascunho"
    capitulos: List[Capitulo] = field(default_factory=list)
    atualizado_em: Optional[str] = None

    def __post_init__(self) -> None:
        self.id = _validar_slug(self.id, "roteiro.id")
        _validar_slug(self.slug_autor, "slug_autor")
        _validar_slug(self.slug_obra, "slug_obra")
        _validar_nao_vazio(self.titulo, "titulo")
        if self.status not in ("rascunho", "em_escrita", "pausado", "concluido"):
            raise CampoObrigatorioAusente(f"status invalido: {self.status}")
        if self.atualizado_em is None:
            self.atualizado_em = _agora_iso()

    def adicionar_capitulo(self, capitulo: Capitulo) -> None:
        if any(c.id == capitulo.id for c in self.capitulos):
            raise CapituloDuplicado(f"capitulo ja existe: {capitulo.id}")
        if any(c.numero == capitulo.numero for c in self.capitulos):
            raise CapituloDuplicado(f"numero de capitulo ja usado: {capitulo.numero}")
        self.capitulos.append(capitulo)
        self.capitulos.sort(key=lambda c: c.numero)
        self.atualizado_em = _agora_iso()

    def unidade_por_id(self, unidade_id: str) -> Optional[Unidade]:
        for capitulo in self.capitulos:
            for unidade in capitulo.unidades:
                if unidade.id == unidade_id:
                    return unidade
        return None

    def proxima_unidade_pendente(self) -> Optional[dict]:
        """Primeira unidade sem .gerado.md percorrendo capitulos por numero
        e unidades por ordem de criacao (fluxo de continuidade, spec 02 Seção 4.5)."""
        for capitulo in sorted(self.capitulos, key=lambda c: c.numero):
            for indice, unidade in enumerate(capitulo.unidades, start=1):
                if not unidade.tem_gerado():
                    return {
                        "capitulo_id": capitulo.id,
                        "numero": capitulo.numero,
                        "numero_ordem_no_capitulo": indice,
                        "id": unidade.id,
                        "tese": unidade.tese,
                        "rag_query": unidade.rag_query,
                        "temas_busca": list(unidade.temas_busca),
                        "fontes_prioritarias": [dict(i) for i in unidade.fontes_prioritarias],
                        "evidencias_obrigatorias": list(unidade.evidencias_obrigatorias),
                        "desenvolvimentos_obrigatorios": list(unidade.desenvolvimentos_obrigatorios),
                        "escopo_excluido": list(unidade.escopo_excluido),
                        "tamanho_esperado": unidade.tamanho_esperado,
                        "instrucao": unidade.instrucao,
                        "corpo": unidade.corpo,
                        "gerado_disponivel": False,
                    }
        return None

    def todas_unidades_tem_gerado(self) -> bool:
        return all(
            unidade.tem_gerado()
            for capitulo in self.capitulos
            for unidade in capitulo.unidades
        )

    def to_dict_resumo(self) -> dict:
        return {
            "id": self.id,
            "slug_autor": self.slug_autor,
            "slug_obra": self.slug_obra,
            "titulo": self.titulo,
            "status": self.status,
            "capitulos": len(self.capitulos),
            "unidades": sum(len(c.unidades) for c in self.capitulos),
            "unidades_pendentes": sum(
                1 for c in self.capitulos for u in c.unidades if not u.tem_gerado()
            ),
            "atualizado_em": self.atualizado_em,
        }
