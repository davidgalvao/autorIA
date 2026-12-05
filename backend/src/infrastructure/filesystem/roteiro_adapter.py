"""Adaptador Filesystem -> Roteirizacao (RoteiroArquivoAdapter).

Implementa IPortoLeitorRoteiro + IPortoEscritorRoteiro sobre
./dados/roteiros/<roteiro_id>/<capitulo_id>/ (meta.yaml, .md, .gerado.md).
Tecnologia: I/O nativo de Python. Nao acessa Qdrant nem NVIDIA NIM.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, List, Optional

import yaml

from src.domain.roteirizacao.excecoes import (
    CapituloDuplicado,
    CapituloNaoEncontrado,
    FalhaPersistencia,
    RoteiroNaoEncontrado,
    UnidadeDuplicada,
    UnidadeNaoEncontrada,
)
from src.domain.roteirizacao.ports import (
    IPortoEscritorRoteiro,
    IPortoLeitorRoteiro,
)
from src.infrastructure.filesystem.serializador import SerializadorUnidadeYamlMd


class RoteiroArquivoAdapter(IPortoLeitorRoteiro, IPortoEscritorRoteiro):
    """Repositorio de roteiros em filesystem."""

    def __init__(self, diretorio_raiz: str = "./dados/roteiros") -> None:
        self.diretorio_raiz = Path(diretorio_raiz)
        self._serializador = SerializadorUnidadeYamlMd()

    # ------------------------------------------------------------------ caminhos
    def _caminho_roteiro(self, roteiro_id: str) -> Path:
        return self.diretorio_raiz / roteiro_id

    def _caminho_capitulo(self, roteiro_id: str, capitulo_id: str) -> Path:
        return self._caminho_roteiro(roteiro_id) / capitulo_id

    def _caminho_meta(self, roteiro_id: str, capitulo_id: str) -> Path:
        return self._caminho_capitulo(roteiro_id, capitulo_id) / "meta.yaml"

    def _caminho_unidade(self, roteiro_id: str, capitulo_id: str, unidade_id: str) -> Path:
        return self._caminho_capitulo(roteiro_id, capitulo_id) / f"{unidade_id}.md"

    def _caminho_gerado(self, roteiro_id: str, capitulo_id: str, unidade_id: str) -> Path:
        return self._caminho_capitulo(roteiro_id, capitulo_id) / f"{unidade_id}.gerado.md"

    # ------------------------------------------------------------------ roteiro
    def _roteiro_existe(self, roteiro_id: str) -> bool:
        return self._caminho_roteiro(roteiro_id).is_dir()

    def listar_roteiros(self) -> List[Dict]:
        try:
            if not self.diretorio_raiz.exists():
                return []
            roteiros: List[Dict] = []
            for entrada in sorted(self.diretorio_raiz.iterdir()):
                if not entrada.is_dir():
                    continue
                roteiro_id = entrada.name
                resumo = self.ler_roteiro(roteiro_id)
                if resumo is not None:
                    roteiros.append(resumo)
            return roteiros
        except Exception as exc:
            raise FalhaPersistencia(f"falha ao listar roteiros: {exc}") from exc

    def ler_roteiro(self, roteiro_id: str) -> Optional[Dict]:
        if not self._roteiro_existe(roteiro_id):
            return None
        try:
            capitulos = self.ler_capitulos(roteiro_id)
            unidades_total = 0
            unidades_pendentes = 0
            atualizado_em = None
            for cap in capitulos:
                unidades_total += cap.get("unidades", 0)
                unidades_pendentes += cap.get("unidades_pendentes", 0)
                em = cap.get("atualizado_em")
                if em and (atualizado_em is None or em > atualizado_em):
                    atualizado_em = em
            return {
                "id": roteiro_id,
                "capitulos": len(capitulos),
                "unidades": unidades_total,
                "unidades_pendentes": unidades_pendentes,
                "atualizado_em": atualizado_em,
            }
        except Exception as exc:
            raise FalhaPersistencia(f"falha ao ler roteiro {roteiro_id}: {exc}") from exc

    def salvar_roteiro(self, roteiro_id: str, roteiro: Dict) -> None:
        try:
            self._caminho_roteiro(roteiro_id).mkdir(parents=True, exist_ok=True)
        except Exception as exc:
            raise FalhaPersistencia(f"falha ao criar diretorio do roteiro: {exc}") from exc

    # ---------------------------------------------------------------- capitulo
    def _capitulos_dir(self, roteiro_id: str) -> List[Path]:
        if not self._roteiro_existe(roteiro_id):
            return []
        return sorted(
            [p for p in self._caminho_roteiro(roteiro_id).iterdir() if p.is_dir()]
        )

    def ler_capitulos(self, roteiro_id: str) -> List[Dict]:
        if not self._roteiro_existe(roteiro_id):
            raise RoteiroNaoEncontrado(f"roteiro nao encontrado: {roteiro_id}")
        resultado: List[Dict] = []
        for caminho_cap in self._capitulos_dir(roteiro_id):
            cap = self.ler_capitulo(roteiro_id, caminho_cap.name)
            if cap is not None:
                resultado.append(cap)
        resultado.sort(key=lambda c: c["numero"])
        return resultado

    def ler_capitulo(self, roteiro_id: str, capitulo_id: str) -> Optional[Dict]:
        caminho_meta = self._caminho_meta(roteiro_id, capitulo_id)
        if not caminho_meta.exists():
            return None
        try:
            meta = yaml.safe_load(caminho_meta.read_text(encoding="utf-8")) or {}
        except Exception as exc:
            raise FalhaPersistencia(f"falha ao ler meta.yaml do capitulo: {exc}") from exc

        unidades = self._listar_unidades_do_capitulo(roteiro_id, capitulo_id)
        meta["unidades"] = unidades
        meta["unidades_count"] = len(unidades)
        meta["unidades_pendentes"] = sum(1 for u in unidades if not u.get("gerado_disponivel"))
        meta["capitulo_id"] = meta.get("id", capitulo_id)
        meta["meta_yaml_path"] = str(caminho_meta)
        return meta

    def listar_unidades_ordenadas(self, roteiro_id: str) -> List[Dict]:
        """Unidades ordenadas (capitulo por numero, unidade por ordem de criacao)
        com flag gerado_disponivel. Usado pelo fluxo de continuidade."""
        if not self._roteiro_existe(roteiro_id):
            return []
        resultado: List[Dict] = []
        for caminho_cap in self._capitulos_dir(roteiro_id):
            capitulo_id = caminho_cap.name
            try:
                cap = self.ler_capitulo(roteiro_id, capitulo_id)
            except RoteiroNaoEncontrado:
                continue
            if cap is None:
                continue
            numero_cap = cap.get("numero", 0)
            for indice, unidade in enumerate(cap.get("unidades", []), start=1):
                resultado.append(
                    {
                        "capitulo_id": capitulo_id,
                        "numero": numero_cap,
                        "numero_ordem_no_capitulo": indice,
                        "id": unidade.get("unidade_id") or unidade.get("frontmatter", {}).get("id"),
                        "tese": (unidade.get("frontmatter") or {}).get("tese", ""),
                        "gerado_disponivel": unidade.get("gerado_disponivel", False),
                    }
                )
        resultado.sort(key=lambda u: (u["numero"], u["numero_ordem_no_capitulo"]))
        return resultado

    def _capitulos_existentes(self, roteiro_id: str) -> List[Dict]:
        if not self._roteiro_existe(roteiro_id):
            raise RoteiroNaoEncontrado(f"roteiro nao encontrado: {roteiro_id}")
        return self.ler_capitulos(roteiro_id)

    def salvar_capitulo(self, roteiro_id: str, capitulo: Dict) -> None:
        try:
            # Verifica duplicidade de id e numero (R-CAP-01) apenas se o roteiro
            # ja tiver capítulos no disco; caso contrario nao existem colisoes.
            existentes: List[Dict] = []
            if self._roteiro_existe(roteiro_id):
                existentes = self.ler_capitulos(roteiro_id)
            for cap in existentes:
                if cap.get("id") == capitulo["id"]:
                    raise CapituloDuplicado(f"capitulo ja existe: {capitulo['id']}")
                if cap.get("numero") == capitulo["numero"]:
                    raise CapituloDuplicado(
                        f"numero de capitulo ja usado: {capitulo['numero']}"
                    )
            caminho_cap = self._caminho_capitulo(roteiro_id, capitulo["id"])
            caminho_cap.mkdir(parents=True, exist_ok=True)
            meta = {
                "id": capitulo["id"],
                "numero": capitulo["numero"],
                "titulo": capitulo["titulo"],
                "unidades": [],
            }
            self._caminho_meta(roteiro_id, capitulo["id"]).write_text(
                yaml.safe_dump(meta, default_flow_style=False, sort_keys=False),
                encoding="utf-8",
            )
        except CapituloDuplicado:
            raise
        except KeyError as exc:
            raise FalhaPersistencia(f"capitulo sem campo obrigatorio: {exc}") from exc
        except Exception as exc:
            raise FalhaPersistencia(f"falha ao salvar capitulo: {exc}") from exc

    # ---------------------------------------------------------------- unidade
    def _listar_unidades_do_capitulo(self, roteiro_id: str, capitulo_id: str) -> List[Dict]:
        caminho_cap = self._caminho_capitulo(roteiro_id, capitulo_id)
        if not caminho_cap.exists():
            return []
        unidades: List[Dict] = []
        for entrada in sorted(caminho_cap.iterdir()):
            if entrada.is_file() and entrada.suffix == ".md" and not entrada.name.endswith(".gerado.md"):
                unidade_id = entrada.stem
                unidade = self.ler_unidade(roteiro_id, capitulo_id, unidade_id)
                if unidade is not None:
                    unidades.append(unidade)
        return unidades

    def ler_unidade(
        self, roteiro_id: str, capitulo_id: str, unidade_id: str
    ) -> Optional[Dict]:
        caminho_arquivo = self._caminho_unidade(roteiro_id, capitulo_id, unidade_id)
        if not caminho_arquivo.exists():
            return None
        try:
            texto = caminho_arquivo.read_text(encoding="utf-8")
            dado = self._serializador.parse(texto)
        except Exception as exc:
            raise FalhaPersistencia(f"falha ao ler unidade {unidade_id}: {exc}") from exc

        gerado = self.ler_gerado(roteiro_id, capitulo_id, unidade_id)
        gerado_disponivel = gerado is not None

        return {
            "roteiro_id": roteiro_id,
            "capitulo_id": capitulo_id,
            "unidade_id": unidade_id,
            "frontmatter": dado["frontmatter"],
            "instrucao": dado["instrucao"],
            "corpo": dado["corpo"],
            "gerado_disponivel": gerado_disponivel,
            "conteudo_gerado": gerado,
            "versao_gerado": None,
            "caminho_arquivo": str(caminho_arquivo),
            "caminho_gerado": str(self._caminho_gerado(roteiro_id, capitulo_id, unidade_id)),
        }

    def salvar_unidade(self, roteiro_id: str, capitulo_id: str, unidade: Dict) -> None:
        unidade_id = unidade["frontmatter"]["id"]
        try:
            # Verifica duplicidade de id da unidade no livro (R-UNI-01).
            caminho_arquivo = self._caminho_unidade(roteiro_id, capitulo_id, unidade_id)
            if caminho_arquivo.exists():
                raise UnidadeDuplicada(
                    f"id de unidade ja existente no livro: {unidade_id}"
                )
            # Tambem verifica em outros capitulos do mesmo roteiro.
            if self._roteiro_existe(roteiro_id):
                for caminho_cap in self._capitulos_dir(roteiro_id):
                    if caminho_cap.name == capitulo_id:
                        continue
                    outro = self._caminho_unidade(roteiro_id, caminho_cap.name, unidade_id)
                    if outro.exists():
                        raise UnidadeDuplicada(
                            f"id de unidade ja existente no livro: {unidade_id}"
                        )
            caminho_cap = self._caminho_capitulo(roteiro_id, capitulo_id)
            caminho_cap.mkdir(parents=True, exist_ok=True)
            texto = self._serializador.serializar(unidade)
            caminho_arquivo.write_text(texto, encoding="utf-8")
        except UnidadeDuplicada:
            raise
        except Exception as exc:
            raise FalhaPersistencia(f"falha ao salvar unidade: {exc}") from exc

    def atualizar_unidade(
        self, roteiro_id: str, capitulo_id: str, unidade_id: str, campos: Dict
    ) -> None:
        caminho_arquivo = self._caminho_unidade(roteiro_id, capitulo_id, unidade_id)
        if not caminho_arquivo.exists():
            raise UnidadeNaoEncontrada(
                f"unidade nao encontrada: {unidade_id} no capitulo {capitulo_id}"
            )
        try:
            texto_atual = caminho_arquivo.read_text(encoding="utf-8")
            dado = self._serializador.parse(texto_atual)
        except Exception as exc:
            raise FalhaPersistencia(f"falha ao ler unidade para atualizacao: {exc}") from exc

        frontmatter = dict(dado["frontmatter"])
        frontmatter.update(campos.get("frontmatter", {}))
        instrucao = campos.get("instrucao", dado["instrucao"])
        corpo = campos.get("corpo", dado["corpo"])

        novo_texto = self._serializador.serializar(
            {"frontmatter": frontmatter, "instrucao": instrucao, "corpo": corpo}
        )
        try:
            caminho_arquivo.write_text(novo_texto, encoding="utf-8")
        except Exception as exc:
            raise FalhaPersistencia(f"falha ao gravar unidade atualizada: {exc}") from exc

    def excluir_unidade(
        self, roteiro_id: str, capitulo_id: str, unidade_id: str
    ) -> List[str]:
        caminho_arquivo = self._caminho_unidade(roteiro_id, capitulo_id, unidade_id)
        caminho_gerado = self._caminho_gerado(roteiro_id, capitulo_id, unidade_id)
        removidos: List[str] = []
        if not caminho_arquivo.exists():
            raise UnidadeNaoEncontrada(
                f"unidade nao encontrada: {unidade_id} no capitulo {capitulo_id}"
            )
        try:
            caminho_arquivo.unlink()
            removidos.append(f"{unidade_id}.md")
            if caminho_gerado.exists():
                caminho_gerado.unlink()
                removidos.append(f"{unidade_id}.gerado.md")
        except Exception as exc:
            raise FalhaPersistencia(f"falha ao excluir unidade: {exc}") from exc
        return removidos

    # ---------------------------------------------------------------- gerado
    def ler_gerado(
        self, roteiro_id: str, capitulo_id: str, unidade_id: str
    ) -> Optional[str]:
        caminho = self._caminho_gerado(roteiro_id, capitulo_id, unidade_id)
        if not caminho.exists():
            return None
        try:
            return caminho.read_text(encoding="utf-8")
        except Exception as exc:
            raise FalhaPersistencia(f"falha ao ler .gerado.md: {exc}") from exc

    def salvar_gerado(
        self,
        roteiro_id: str,
        capitulo_id: str,
        unidade_id: str,
        conteudo: str,
        versao: int,
    ) -> None:
        try:
            self._caminho_capitulo(roteiro_id, capitulo_id).mkdir(parents=True, exist_ok=True)
            self._caminho_gerado(roteiro_id, capitulo_id, unidade_id).write_text(
                conteudo, encoding="utf-8"
            )
        except Exception as exc:
            raise FalhaPersistencia(f"falha ao salvar .gerado.md: {exc}") from exc
