"""Adaptador Filesystem -> implementa IPortoRepositorioObras (domain/bibliotecaria/ports)."""

from typing import Optional

from src.domain.bibliotecaria.entities import Obra
from src.domain.bibliotecaria.ports import IPortoRepositorioObras


class FilesystemRepositorioObras(IPortoRepositorioObras):
    def __init__(self, fontes_dir: str = "./dados/fontes") -> None:
        self.fontes_dir = fontes_dir

    def salvar(self, obra: Obra, pdf_bytes: bytes, metadados: dict) -> str:
        # Stub: salva PDF e metadados.json em ./dados/fontes/<slug-autor>/<slug-obra>/
        return f"{self.fontes_dir}/{obra.autor}/{obra.obra}"

    def ler(self, slug_autor: str, slug_obra: str) -> Optional[Obra]:
        # Stub: le metadados.json e PDF do disco.
        return None
