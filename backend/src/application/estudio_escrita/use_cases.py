"""Casos de uso do contexto EstudioEscrita.

Depende apenas de domain/.
"""

from dataclasses import dataclass
from typing import Optional, List, Protocol

from src.domain.estudio_escrita.entities import (
    SessaoEscrita,
    BlocoGerado,
    QualityGateResultado,
    RevisaoCirurgica,
)
from src.domain.estudio_escrita.ports import (
    IPortoGeradorTextoStreaming,
    IPortoQualityGate,
    IPortoBuscaSemantica,
    IPortoRepositorioUnidadesGeradas,
    IPortoRevisaoCirurgica,
)


class GerarUnidade:
    def __init__(
        self,
        porto_gerador: IPortoGeradorTextoStreaming,
        porto_qualidade: IPortoQualityGate,
        porta_busca: IPortoBuscaSemantica,
        porto_repositorio: IPortoRepositorioUnidadesGeradas,
    ) -> None:
        self._gerador = porto_gerador
        self._qualidade = porto_qualidade
        self._busca = porta_busca
        self._repositorio = porto_repositorio

    def executar(
        self,
        sessao: SessaoEscrita,
        texto_unidade: str,
        evidencias: List[str],
        desenvolvimentos: List[str],
        escopo_excluido: Optional[str] = None,
    ) -> QualityGateResultado:
        resultado = self._qualidade.validar(
            texto_unidade, evidencias, desenvolvimentos, escopo_excluido
        )
        if resultado.aprovado:
            self._repositorio.gravar(
                sessao.roteiro_id, sessao.unidade_id, sessao.id, texto_unidade
            )
        return resultado


class RevisarTrecho:
    def __init__(self, porto_revisao: IPortoRevisaoCirurgica) -> None:
        self._revisao = porto_revisao

    def executar(self, trecho: str, comando: str, contexto: dict) -> dict:
        return self._revisao.revisar(trecho, comando, contexto)


class AprovarBloco:
    def __init__(self, porto_repositorio: IPortoRepositorioUnidadesGeradas) -> None:
        self._repositorio = porto_repositorio

    def executar(self, bloco: BlocoGerado) -> None:
        if bloco.qualitygate_resultado and bloco.qualitygate_resultado.aprovado:
            bloco.aprovado_em = __import__("datetime").datetime.utcnow().isoformat()
