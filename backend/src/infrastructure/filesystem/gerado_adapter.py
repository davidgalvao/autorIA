"""Adaptador Filesystem -> EstudioEscrita (repositorio de unidades geradas).

Implementa IPortoRepositorioUnidadesGeradas sobre
./dados/roteiros/<roteiro_id>/<capitulo_id>/<unidade_id>.gerado.md.
Nao acessa Qdrant nem NVIDIA NIM.
"""

from __future__ import annotations

from typing import Optional

from src.domain.estudio_escrita.ports import IPortoRepositorioUnidadesGeradas


class GeradoArquivoAdapter(IPortoRepositorioUnidadesGeradas):
    """Repositorio de textos gerados (.gerado.md) em filesystem."""

    def __init__(self, diretorio_raiz: str = "./dados/roteiros") -> None:
        from pathlib import Path

        self.diretorio_raiz = Path(diretorio_raiz)

    def _caminho_gerado(self, roteiro_id: str, capitulo_id: str, unidade_id: str):
        return self.diretorio_raiz / roteiro_id / capitulo_id / f"{unidade_id}.gerado.md"

    def gravar(
        self, roteiro_id: str, capitulo_id: str, unidade_id: str, texto: str
    ) -> str:
        """Grava o texto aprovado em .gerado.md. So blocos APROVADOS persistem."""
        from pathlib import Path

        caminho = self._caminho_gerado(roteiro_id, capitulo_id, unidade_id)
        try:
            caminho.parent.mkdir(parents=True, exist_ok=True)
            caminho.write_text(texto, encoding="utf-8")
        except Exception as exc:  # pragma: no cover - infra failure
            raise IOError(f"falha ao salvar .gerado.md: {exc}") from exc
        return str(caminho)

    def ler(
        self, roteiro_id: str, capitulo_id: str, unidade_id: str
    ) -> Optional[str]:
        """Lê o conteúdo do .gerado.md, se existir."""
        caminho = self._caminho_gerado(roteiro_id, capitulo_id, unidade_id)
        if not caminho.exists():
            return None
        try:
            return caminho.read_text(encoding="utf-8")
        except Exception as exc:  # pragma: no cover - infra failure
            raise IOError(f"falha ao ler .gerado.md: {exc}") from exc
