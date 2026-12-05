"""Casos de uso do contexto Roteirizacao.

Depende apenas de domain/. Orquestra portas e traduz excecoes de dominio
(ErroDominio com codigo_http) para que a camada de entrada mapeie a HTTP.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Protocol

from src.domain.roteirizacao.entities import (
    Capitulo,
    LivroRoteiro,
    Unidade,
)
from src.domain.roteirizacao.excecoes import (
    CampoObrigatorioAusente,
    CapituloDuplicado,
    CapituloNaoEncontrado,
    ErroDominio,
    RoteiroNaoEncontrado,
    UnidadeDuplicada,
    UnidadeNaoEncontrada,
)
from src.domain.roteirizacao.ports import (
    IPortoEscritorRoteiro,
    IPortoLeitorRoteiro,
    IPortoSerializadorFrontmatter,
    IPortoValidadorEstruturaUnidade,
)


class _LeitorEscritor(Protocol):
    pass


# ==================================================================
# Roteiro
# ==================================================================


class CriarRoteiro:
    def __init__(
        self,
        porto_leitor: IPortoLeitorRoteiro,
        porto_escritor: IPortoEscritorRoteiro,
    ) -> None:
        self._leitor = porto_leitor
        self._escritor = porto_escritor

    def executar(
        self, roteiro_id: str, slug_autor: str, slug_obra: str, titulo: str
    ) -> Dict:
        if self._leitor.ler_roteiro(roteiro_id) is not None:
            raise ErroDominio(f"roteiro com id ja existente: {roteiro_id}", codigo_http=409)
        livro = LivroRoteiro(
            id=roteiro_id,
            slug_autor=slug_autor,
            slug_obra=slug_obra,
            titulo=titulo,
        )
        self._escritor.salvar_roteiro(roteiro_id, livro.to_dict_resumo() if hasattr(livro, "to_dict_resumo") else {})
        return {
            "id": livro.id,
            "slug_autor": livro.slug_autor,
            "slug_obra": livro.slug_obra,
            "titulo": livro.titulo,
            "status": livro.status,
            "capitulos": [],
            "atualizado_em": livro.atualizado_em,
        }


class ListarRoteiros:
    def __init__(self, porto_leitor: IPortoLeitorRoteiro) -> None:
        self._leitor = porto_leitor

    def executar(self) -> Dict:
        roteiros = self._leitor.listar_roteiros()
        return {"roteiros": roteiros, "total": len(roteiros)}


class LerRoteiro:
    def __init__(self, porto_leitor: IPortoLeitorRoteiro) -> None:
        self._leitor = porto_leitor

    def executar(self, roteiro_id: str) -> Optional[Dict]:
        return self._leitor.ler_roteiro(roteiro_id)


# ==================================================================
# Capitulo
# ==================================================================


class CriarCapitulo:
    def __init__(self, porto_escritor: IPortoEscritorRoteiro) -> None:
        self._escritor = porto_escritor

    def executar(self, roteiro_id: str, capitulo: Dict) -> Dict:
        try:
            self._escritor.salvar_capitulo(
                roteiro_id,
                {
                    "id": capitulo["id"],
                    "numero": capitulo["numero"],
                    "titulo": capitulo["titulo"],
                },
            )
        except KeyError as exc:
            raise ErroDominio(f"campo obrigatorio ausente: {exc}", codigo_http=422) from exc
        return {
            "id": capitulo["id"],
            "numero": capitulo["numero"],
            "titulo": capitulo["titulo"],
            "meta_yaml_path": f"./dados/roteiros/{roteiro_id}/{capitulo['id']}/meta.yaml",
            "status": "rascunho",
            "unidades": [],
            "roteiro_id": roteiro_id,
        }


class LerCapitulo:
    def __init__(self, porto_leitor: IPortoLeitorRoteiro) -> None:
        self._leitor = porto_leitor

    def executar(self, roteiro_id: str, capitulo_id: str) -> Optional[Dict]:
        return self._leitor.ler_capitulo(roteiro_id, capitulo_id)


# ==================================================================
# Unidade
# ==================================================================


class CriarUnidade:
    def __init__(
        self,
        porto_escritor: IPortoEscritorRoteiro,
        porto_serializador: IPortoSerializadorFrontmatter,
        porto_validador: IPortoValidadorEstruturaUnidade,
    ) -> None:
        self._escritor = porto_escritor
        self._serializador = porto_serializador
        self._validador = porto_validador

    def executar(self, roteiro_id: str, capitulo_id: str, unidade: Dict) -> Dict:
        frontmatter = unidade.get("frontmatter") or {}
        erros = self._validador.validar(frontmatter)
        if erros:
            raise CampoObrigatorioAusente("; ".join(erros))

        instrucao = unidade.get("instrucao") or ""
        if not instrucao.strip():
            raise CampoObrigatorioAusente("instrucao nao pode ser vazia")

        try:
            self._escritor.salvar_unidade(roteiro_id, capitulo_id, unidade)
        except UnidadeDuplicada:
            raise
        except Exception as exc:  # pragma: no cover - infra
            raise ErroDominio(str(exc), codigo_http=503) from exc

        unidade_id = frontmatter.get("id")
        return {
            "roteiro_id": roteiro_id,
            "capitulo_id": capitulo_id,
            "unidade": {
                "id": unidade_id,
                "tese": frontmatter.get("tese"),
                "arquivo": f"./dados/roteiros/{roteiro_id}/{capitulo_id}/{unidade_id}.md",
                "gerado_disponivel": False,
            },
        }


class LerUnidade:
    def __init__(self, porto_leitor: IPortoLeitorRoteiro) -> None:
        self._leitor = porto_leitor

    def executar(
        self, roteiro_id: str, capitulo_id: Optional[str] = None, unidade_id: Optional[str] = None
    ) -> Optional[Dict]:
        # Quando o chamador nao sabe o capitulo (ex: GET .../unidades/{id}),
        # percorre todos os capitulos do roteiro ate encontrar a unidade.
        if capitulo_id is not None:
            return self._leitor.ler_unidade(roteiro_id, capitulo_id, unidade_id)

        try:
            capitulos = self._leitor.ler_capitulos(roteiro_id)
        except RoteiroNaoEncontrado:
            return None
        for cap in capitulos:
            cid = cap.get("id") or cap.get("capitulo_id")
            if cid is None:
                continue
            unidade = self._leitor.ler_unidade(roteiro_id, cid, unidade_id)
            if unidade is not None:
                return unidade
        return None


class AtualizarUnidade:
    def __init__(
        self,
        porto_escritor: IPortoEscritorRoteiro,
        porto_serializador: IPortoSerializadorFrontmatter,
        porto_validador: IPortoValidadorEstruturaUnidade,
        porto_leitor: Optional[IPortoLeitorRoteiro] = None,
    ) -> None:
        self._escritor = porto_escritor
        self._serializador = porto_serializador
        self._validador = porto_validador
        self._leitor = porto_leitor

    def executar(
        self, roteiro_id: str, capitulo_id: Optional[str] = None, unidade_id: Optional[str] = None, campos: Dict = None
    ) -> Dict:
        if campos is None:
            campos = {}
        if not campos:
            raise ErroDominio("nenhum campo informado para atualizacao", codigo_http=400)

        frontmatter_novos = campos.get("frontmatter") or {}
        if frontmatter_novos:
            erros = self._validador.validar(frontmatter_novos, exigir_todos=False)
            if erros:
                raise CampoObrigatorioAusente("; ".join(erros))

        instrucao_nova = campos.get("instrucao")
        corpo_novo = campos.get("corpo")

        # Se nao souber o capitulo, busca a unidade percorrendo os capitulos.
        if capitulo_id is None:
            try:
                capitulos = self._leitor.ler_capitulos(roteiro_id)
            except RoteiroNaoEncontrado:
                capitulos = []
            encontrado = None
            for cap in capitulos:
                cid = cap.get("id") or cap.get("capitulo_id")
                if cid is None:
                    continue
                unidade = self._leitor.ler_unidade(roteiro_id, cid, unidade_id)
                if unidade is not None:
                    encontrado = (cid, unidade)
                    break
            if encontrado is None:
                raise UnidadeNaoEncontrada(
                    f"unidade nao encontrada: {unidade_id} no roteiro {roteiro_id}"
                )
            capitulo_id, unidade_atual = encontrado
        else:
            unidade_atual = None
            try:
                unidade_atual = self._leitor.ler_unidade(
                    roteiro_id, capitulo_id, unidade_id
                )
            except UnidadeNaoEncontrada:
                raise
            except Exception:  # pragma: no cover - infra
                unidade_atual = None

        # Reporta apenas o que realmente mudou.
        campos_atualizados: List[str] = []
        if unidade_atual is not None:
            atual = unidade_atual.get("frontmatter") or {}
            for chave, valor in frontmatter_novos.items():
                if atual.get(chave) != valor:
                    campos_atualizados.append(chave)
            if instrucao_nova is not None and instrucao_nova != unidade_atual.get("instrucao"):
                campos_atualizados.append("instrucao")
            if corpo_novo is not None and corpo_novo != unidade_atual.get("corpo"):
                campos_atualizados.append("corpo")
        else:
            if frontmatter_novos:
                campos_atualizados.extend(list(frontmatter_novos.keys()))
            if "instrucao" in campos:
                campos_atualizados.append("instrucao")
            if "corpo" in campos:
                campos_atualizados.append("corpo")

        try:
            self._escritor.atualizar_unidade(
                roteiro_id, capitulo_id, unidade_id, campos
            )
        except UnidadeNaoEncontrada:
            raise
        except Exception as exc:  # pragma: no cover - infra
            raise ErroDominio(str(exc), codigo_http=503) from exc

        return {
            "roteiro_id": roteiro_id,
            "capitulo_id": capitulo_id,
            "unidade_id": unidade_id,
            "campos_atualizados": campos_atualizados,
        }


class ExcluirUnidade:
    def __init__(self, porto_escritor: IPortoEscritorRoteiro, porto_leitor: Optional[IPortoLeitorRoteiro] = None) -> None:
        self._escritor = porto_escritor
        self._leitor = porto_leitor

    def executar(
        self, roteiro_id: str, capitulo_id: Optional[str] = None, unidade_id: Optional[str] = None
    ) -> Dict:
        # Se nao souber o capitulo, busca a unidade percorrendo os capitulos.
        if capitulo_id is None and self._leitor is not None:
            try:
                capitulos = self._leitor.ler_capitulos(roteiro_id)
            except RoteiroNaoEncontrado:
                capitulos = []
            encontrado = None
            for cap in capitulos:
                cid = cap.get("id") or cap.get("capitulo_id")
                if cid is None:
                    continue
                unidade = self._leitor.ler_unidade(roteiro_id, cid, unidade_id)
                if unidade is not None:
                    encontrado = cid
                    break
            if encontrado is None:
                raise UnidadeNaoEncontrada(
                    f"unidade nao encontrada: {unidade_id} no roteiro {roteiro_id}"
                )
            capitulo_id = encontrado

        try:
            removidos = self._escritor.excluir_unidade(
                roteiro_id, capitulo_id, unidade_id
            )
        except UnidadeNaoEncontrada:
            raise
        except Exception as exc:  # pragma: no cover - infra
            raise ErroDominio(str(exc), codigo_http=503) from exc
        return {
            "roteiro_id": roteiro_id,
            "unidade_id": unidade_id,
            "excluida": True,
            "arquivos_removidos": removidos,
        }


# ==================================================================
# Continuidade — proxima unidade pendente
# ==================================================================


class ProximaUnidadePendente:
    def __init__(self, porto_leitor: IPortoLeitorRoteiro) -> None:
        self._leitor = porto_leitor

    def executar(self, roteiro_id: str) -> Dict:
        unidades = self._leitor.listar_unidades_ordenadas(roteiro_id)
        if not unidades:
            raise ErroDominio(
                "roteiro nao encontrado ou sem capitulos", codigo_http=404
            )
        for unidade in unidades:
            if not unidade.get("gerado_disponivel", False):
                return {
                    "roteiro_id": roteiro_id,
                    "unidade": unidade,
                }
        return {
            "roteiro_id": roteiro_id,
            "unidade_pendente": None,
            "mensagem": "Todas as unidades dos capitulos existentes possuem texto gerado (.gerado.md).",
        }
