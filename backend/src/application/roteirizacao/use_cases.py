"""Casos de uso do contexto Roteirizacao.

Depende apenas de domain/.
"""

from dataclasses import dataclass
from typing import Optional, List, Protocol

from src.domain.roteirizacao.entities import Roteiro, Capitulo, Unidade
from src.domain.roteirizacao.ports import (
    IPortoLeitorRoteiro,
    IPortoEscritorRoteiro,
    IPortoSerializadorFrontmatter,
    IPortoValidadorEstruturaUnidade,
)


class LerRoteiro:
    def __init__(self, porto_leitor: IPortoLeitorRoteiro) -> None:
        self._leitor = porto_leitor

    def executar(self, roteiro_id: str) -> Optional[dict]:
        return self._leitor.ler_capitulos(roteiro_id)


class LerUnidade:
    def __init__(self, porto_leitor: IPortoLeitorRoteiro) -> None:
        self._leitor = porto_leitor

    def executar(self, roteiro_id: str, capitulo_id: str, unidade_id: str) -> Optional[dict]:
        return self._leitor.ler_unidade(roteiro_id, capitulo_id, unidade_id)


class SalvarUnidade:
    def __init__(
        self,
        porto_escritor: IPortoEscritorRoteiro,
        porto_serializador: IPortoSerializadorFrontmatter,
        porto_validador: IPortoValidadorEstruturaUnidade,
    ) -> None:
        self._escritor = porto_escritor
        self._serializador = porto_serializador
        self._validador = porto_validador

    def executar(self, roteiro_id: str, capitulo_id: str, unidade: dict) -> List[str]:
        erros = self._validador.validar(unidade)
        if erros:
            return erros
        self._escritor.salvar_unidade(roteiro_id, capitulo_id, unidade)
        return []
