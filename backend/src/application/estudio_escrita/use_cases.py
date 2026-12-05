"""Use cases of the EstudioEscrita context.

Depends only on domain/. Orchestrates generation, surgical revision and the
incremental-resume query. No framework dependencies here.
"""

from __future__ import annotations

from typing import List, Optional

from src.domain.estudio_escrita.entities import (
    BlocoGerado,
    QualityGateResultado,
    RevisaoCirurgica,
    SessaoEscrita,
)
from src.domain.estudio_escrita.excecoes import (
    ErroDominio,
    ModeloInvalido,
    NIMIndisponivel,
    UnidadeJaAprovada,
    UnidadeNaoEncontrada,
)
from src.domain.estudio_escrita.ports import (
    IPortoGeradorTextoStreaming,
    IPortoQualityGate,
    IPortoBuscaSemantica,
    IPortoRepositorioUnidadesGeradas,
    IPortoRevisaoCirurgica,
)


class GerarUnidade:
    """Orchestrates unit generation: prompt build -> streaming -> quality gate
    -> persistence (.gerado.md only when APPROVED)."""

    def __init__(
        self,
        porto_gerador: IPortoGeradorTextoStreaming,
        porto_qualidade: IPortoQualityGate,
        porta_busca: IPortoBuscaSemantica,
        porto_repositorio: IPortoRepositorioUnidadesGeradas,
        prompt_engine,
        leitor_roteiro,
        modelos_opcoes: List[str],
    ) -> None:
        self._gerador = porto_gerador
        self._qualidade = porto_qualidade
        self._busca = porta_busca
        self._repositorio = porto_repositorio
        self._prompt_engine = prompt_engine
        self._leitor = leitor_roteiro
        self._modelos_opcoes = list(modelos_opcoes or [])

    # Public so the entrypoint router can consult pre-conditions.
    @property
    def leitor_roteiro(self):
        return self._leitor

    @property
    def repositorio(self):
        return self._repositorio

    @property
    def modelos_opcoes(self):
        return self._modelos_opcoes

    def executar(
        self,
        roteiro_id: str,
        unidade_id: str,
        modelo_selecionado: str,
        metadados_autor: Optional[dict] = None,
    ) -> dict:
        # R-DOM-03: modelo deve estar em NVIDIA_WRITER_OPTIONS.
        SessaoEscrita.validar_modelo(modelo_selecionado, self._modelos_opcoes)

        # Leitura da unidade (lança UnidadeNaoEncontrada se ausente).
        unidade = self._leitor.ler_unidade(roteiro_id, unidade_id)
        frontmatter = unidade.get("frontmatter", {})
        instrucao = unidade.get("instrucao", "")

        # R-PERS-03: nao regenerar unidade ja aprovada sem revisao cirurgica.
        capitulo_id = unidade.get("capitulo_id")
        if self._repositorio.ler(roteiro_id, capitulo_id, unidade_id) is not None:
            raise UnidadeJaAprovada(
                f"unidade {unidade_id} ja possui .gerado aprovado; use revisao cirurgica"
            )

        # Trechos RAG da BibliotecarIA (secao d).
        trechos_rag: List[dict] = []
        try:
            trechos_rag = self._busca.buscar_trechos(
                frontmatter.get("rag_query", ""),
                frontmatter.get("temas_busca", []),
            )
        except Exception:
            trechos_rag = []

        resumo_anteriores = unidade.get("resumo_anteriores", "")

        # Montagem do prompt (secoes a-i) + varredura pura de secoes ausentes.
        prompt = self._prompt_engine.montar_prompt(
            frontmatter=frontmatter,
            instrucao=instrucao,
            autor_metadados=metadados_autor or {},
            resumo_anteriores=resumo_anteriores,
            trechos_rag=[str(t.get("texto", t)) if isinstance(t, dict) else str(t)
                         for t in trechos_rag],
        )
        ausentes = self._prompt_engine.varredura_secoes_ausentes(
            frontmatter, metadados_autor or {}
        )

        sessao_id = f"sessao-{roteiro_id}-{unidade_id}"
        sessao = SessaoEscrita(
            id=sessao_id,
            roteiro_id=roteiro_id,
            unidade_id=unidade_id,
            modelo_selecionado=modelo_selecionado,
            status="gerando",
            texto_antes=unidade.get("corpo"),
        )

        eventos = []
        eventos.append(
            {
                "evento": "iniciado",
                "payload": {
                    "unidade": unidade_id,
                    "modelo": modelo_selecionado,
                    "timestamp": sessao.created_em,
                },
            }
        )

        texto = ""
        try:
            for delta in self._gerador.gerar_streaming(unidade_id, prompt, modelo_selecionado):
                texto += str(delta)
                eventos.append(
                    {"evento": "fragmento", "payload": {"delta": str(delta)}}
                )
        except NIMIndisponivel as exc:
            eventos.append(
                {
                    "evento": "erro",
                    "payload": {"mensagem": str(exc.mensagem), "codigo": exc.codigo},
                }
            )
            return {
                "eventos": eventos,
                "sessao": sessao,
                "qg": None,
                "salvo": False,
                "erro": True,
                "ausentes": ausentes,
                "prompt": prompt,
            }

        # Quality gate deterministico (sem LLM) sobre o texto acumulado.
        qg = self._qualidade.validar(
            texto=texto,
            evidencias_obrigatorias=frontmatter.get("evidencias_obrigatorias"),
            desenvolvimentos_obrigatorios=frontmatter.get("desenvolvimentos_obrigatorios"),
            escopo_excluido=frontmatter.get("escopo_excluido"),
            tamanho_esperado=frontmatter.get("tamanho_esperado"),
            metadados_autor=metadados_autor,
        )
        eventos.append(
            {
                "evento": "qualitygate",
                "payload": {
                    "status": qg.status,
                    "pendencias": qg.pendencias,
                    "alertas": qg.alertas,
                },
            }
        )

        salvo = False
        if qg.status == "APROVADO":
            # R-PERS-01: so um bloco APROVADO vira .gerado.md.
            self._repositorio.gravar(roteiro_id, capitulo_id, unidade_id, texto)
            sessao.transitar_para_aprovado(True)
            sessao.texto_depois = texto
            eventos.append(
                {
                    "evento": "concluido",
                    "payload": {
                        "texto_final_aprovado": texto,
                        "unidade_id": unidade_id,
                    },
                }
            )
            salvo = True
        else:
            # R-SSE-02: REPROVADO -> sem .gerado.md, sem concluido aprovado.
            sessao.transitar_para_descartado()

        return {
            "eventos": eventos,
            "sessao": sessao,
            "qg": qg,
            "salvo": salvo,
            "erro": False,
            "ausentes": ausentes,
            "prompt": prompt,
        }


class RevisarTrecho:
    """Orchestrates a surgical revision (streams a suggestion, returns
    Before-vs-After diff data)."""

    def __init__(self, porto_revisao: IPortoRevisaoCirurgica) -> None:
        self._revisao = porto_revisao

    def executar(self, trecho: str, comando: str, contexto: dict) -> dict:
        resultado = self._revisao.revisar(trecho, comando, contexto or {})
        revisao = RevisaoCirurgica(
            id=contexto.get("revisao_id", "revisao-1"),
            roteiro_id=contexto.get("roteiro_id", ""),
            unidade_id=contexto.get("unidade_id", ""),
            trecho_selecionado=trecho,
            comando=comando,
            sugestao=resultado.get("sugestao"),
            status="pendente",
            texto_antes=resultado.get("texto_antes", ""),
            texto_depois=resultado.get("texto_depois"),
        )
        return {
            "revisao": revisao,
            "texto_antes": revisao.texto_antes,
            "texto_depois": revisao.texto_depois,
            "sugestao": revisao.sugestao,
            "status": revisao.status,
        }


class ProximaUnidadePendente:
    """Resume point: first ordered unit without .gerado.md (R-CONT-01)."""

    def __init__(self, porto_leitor) -> None:
        self._leitor = porto_leitor

    def executar(self, roteiro_id: str) -> dict:
        unidades = self._leitor.listar_unidades_ordenadas(roteiro_id)
        for unidade in unidades:
            if not unidade.get("gerado_disponivel"):
                return {"roteiro_id": roteiro_id, "unidade": unidade}
        return {
            "roteiro_id": roteiro_id,
            "unidade_pendente": None,
            "mensagem": "Todas as unidades ja possuem .gerado.md",
        }


def listar_modelos(settings) -> dict:
    """GET /api/estudio/modelos: returns exactly NVIDIA_WRITER_OPTIONS with the
    default (R-API-03). Models of the Estudio are isolated from BibliotecarIA."""
    default = settings.required("NVIDIA_WRITER_DEFAULT")
    options_raw = settings.required("NVIDIA_WRITER_OPTIONS")
    options = [o.strip() for o in str(options_raw).split(",") if o.strip()]
    return {"default": default, "options": options}
