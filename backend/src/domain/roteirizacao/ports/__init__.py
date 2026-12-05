"""Portas (interfaces de dominio) do contexto Roteirizacao.

Conforme spec 00 (Seção 2.2) e spec 02 (Seção 5):
- IPortoLeitorRoteiro / IPortoEscritorRoteiro (leitura/escrita de rotina)
- IPortoSerializadorFrontmatter (parse/serialize do .md da unidade)
- IPortoValidadorEstruturaUnidade (validacao do frontmatter)
"""

from typing import Protocol, runtime_checkable, Optional, List, Dict


@runtime_checkable
class IPortoLeitorRoteiro(Protocol):
    def ler_roteiro(self, roteiro_id: str) -> Optional[Dict]:
        """Retorna o resumo do roteiro ou None se nao existir."""

    def ler_capitulos(self, roteiro_id: str) -> List[Dict]:
        ...

    def ler_capitulo(self, roteiro_id: str, capitulo_id: str) -> Optional[Dict]:
        ...

    def ler_unidade(
        self, roteiro_id: str, capitulo_id: str, unidade_id: str
    ) -> Optional[Dict]:
        """Retorna frontmatter, instrucao, corpo e (se existir) .gerado.md."""

    def listar_unidades_ordenadas(self, roteiro_id: str) -> List[Dict]:
        """Unidades ordenadas (capitulo por numero, unidade por ordem)
        com flag gerado_disponivel."""

    def ler_gerado(
        self, roteiro_id: str, capitulo_id: str, unidade_id: str
    ) -> Optional[str]:
        """Conteudo do .gerado.md ou None."""

    def listar_roteiros(self) -> List[Dict]:
        """Listagem resumida de todos os roteiros (GET /api/roteiros)."""


@runtime_checkable
class IPortoEscritorRoteiro(Protocol):
    def salvar_roteiro(self, roteiro_id: str, roteiro: Dict) -> None:
        ...

    def salvar_capitulo(self, roteiro_id: str, capitulo: Dict) -> None:
        ...

    def salvar_unidade(self, roteiro_id: str, capitulo_id: str, unidade: Dict) -> None:
        ...

    def atualizar_unidade(
        self, roteiro_id: str, capitulo_id: str, unidade_id: str, campos: Dict
    ) -> None:
        ...

    def excluir_unidade(
        self, roteiro_id: str, capitulo_id: str, unidade_id: str
    ) -> List[str]:
        """Remove .md e .gerado.md; retorna lista de arquivos removidos."""

    def salvar_gerado(
        self, roteiro_id: str, capitulo_id: str, unidade_id: str, conteudo: str, versao: int
    ) -> None:
        ...


@runtime_checkable
class IPortoSerializadorFrontmatter(Protocol):
    def parse(self, texto_completo: str) -> Dict:
        """Parse de um .md de unidade: retorna {frontmatter, instrucao, corpo}."""

    def serializar(self, dados: Dict) -> str:
        """Serializa {frontmatter, instrucao, corpo} para texto de .md."""


@runtime_checkable
class IPortoValidadorEstruturaUnidade(Protocol):
    def validar(self, frontmatter: Dict) -> List[str]:
        """Retorna lista de erros (vazia se valido)."""
