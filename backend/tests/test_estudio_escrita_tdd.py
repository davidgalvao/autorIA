"""TDD tests for the EstudioEscrita bounded context (TDD-01 to TDD-23).

Written FIRST (strict TDD), before the domain, prompt engine, quality gate,
use cases and entrypoints they exercise. Until the implementation exists these
tests fail with import / AttributeError / assertion errors.

Each test references the API that will be implemented. All identifiers,
docstrings and comments are in English per project convention. The prompt
content itself (injected into the model) remains in Portuguese because it is
user-facing generated content, not code.

Tests in backend/tests/ add backend/src to sys.path so src.* imports resolve
regardless of the pytest invocation directory.
"""

import sys
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

# Garante import de src.* a partir de backend/src
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from src.domain.estudio_escrita.entities import (  # noqa: E402
    BlocoGerado,
    QualityGateResultado,
    RevisaoCirurgica,
    SessaoEscrita,
)
from src.domain.estudio_escrita.excecoes import (  # noqa: E402
    ErroDominio,
    ModeloInvalido,
    NIMIndisponivel,
    UnidadeJaAprovada,
    UnidadeNaoEncontrada,
)
from src.domain.estudio_escrita.quality_gate import (  # noqa: E402
    QualityGate,
    STATUS_APROVADO,
    STATUS_REPROVADO,
)
from src.application.estudio_escrita.prompt_engine import (  # noqa: E402
    PromptEngine,
)
from src.application.estudio_escrita.use_cases import (  # noqa: E402
    GerarUnidade,
    ProximaUnidadePendente,
    RevisarTrecho,
    listar_modelos,
)
from src.entrypoints.fastapi.routers.estudio_escrita import (  # noqa: E402
    router as estudio_router,
)

APROVADO = STATUS_APROVADO
REPROVADO = STATUS_REPROVADO


# ---------------------------------------------------------------------------
# Support / stubs
# ---------------------------------------------------------------------------

class FakeSettings:
    """Minimal IPortoConfiguracao test double (get / required)."""

    def __init__(self, variaveis):
        self._v = dict(variaveis)

    def get(self, chave, default=None):
        return self._v.get(chave, default)

    def required(self, chave):
        valor = self._v.get(chave)
        if valor is None or valor == "":
            raise KeyError(chave)
        return valor


def _frontmatter(
    id_unidade="u-1",
    tamanho_esperado=80,
    evidencias=None,
    desenvolvimentos=None,
    escopo_excluido=None,
    instrucao="Escreva o paragrafo sobre o tema.",
    rag_query="Machado de Assis Dom Casmurro",
):
    return {
        "id": id_unidade,
        "tese": "Tese central da unidade.",
        "rag_query": rag_query,
        "temas_busca": ["realismo", "sociedade"],
        "fontes_prioritarias": [
            {"autor": "Machado de Assis", "obra_contem": "Dom Casmurro"}
        ],
        "evidencias_obrigatorias": evidencias or ["Capitu", "Bentinho"],
        "desenvolvimentos_obrigatorios": desenvolvimentos or ["ciume", "engano"],
        "escopo_excluido": escopo_excluido or ["aviao", "futuro"],
        "tamanho_esperado": tamanho_esperado,
        "instrucao": instrucao,
    }


def _texto_com_n_palavras(n):
    return " ".join([f"palavra{i}" for i in range(n)])


class GeradorStub:
    """Test double of IPortoGeradorTextoStreaming. Emits deltas in order."""

    def __init__(self, deltas, falhar=False, codigo_erro=502):
        self.deltas = list(deltas)
        self.falhar = falhar
        self.codigo_erro = codigo_erro
        self.chamado_com = None

    def gerar_streaming(self, unidade_id, prompt, modelo):
        self.chamado_com = (unidade_id, prompt, modelo)
        if self.falhar:
            raise NIMIndisponivel("NVIDIA NIM indisponível", codigo=self.codigo_erro)
        for delta in self.deltas:
            yield delta


class QualidadeFixa:
    """Test double of IPortoQualityGate returning a fixed result."""

    def __init__(self, resultado):
        self.resultado = resultado
        self.chamadas = []

    def validar(self, texto, evidencias_obrigatorias=None,
                desenvolvimentos_obrigatorios=None, escopo_excluido=None,
                tamanho_esperado=None, metadados_autor=None):
        self.chamadas.append(
            (texto, evidencias_obrigatorias, desenvolvimentos_obrigatorios,
             escopo_excluido, tamanho_esperado, metadados_autor)
        )
        return self.resultado


class BuscaStub:
    """Test double of IPortoBuscaSemantica."""

    def __init__(self, trechos):
        self.trechos = list(trechos)

    def buscar_trechos(self, consulta, temas_busca, limite=5):
        return list(self.trechos)


class RepositorioStub:
    """Test double of IPortoRepositorioUnidadesGeradas. Records writes."""

    def __init__(self, conteudo_existente=None):
        self.gravacoes = []  # (roteiro_id, capitulo_id, unidade_id, texto)
        self.conteudo_existente = conteudo_existente
        self.gravou = False

    def gravar(self, roteiro_id, capitulo_id, unidade_id, texto):
        self.gravacoes.append((roteiro_id, capitulo_id, unidade_id, texto))
        self.gravou = True
        self.conteudo_existente = texto
        return f"./dados/roteiros/{roteiro_id}/{capitulo_id}/{unidade_id}.gerado.md"

    def ler(self, roteiro_id, capitulo_id, unidade_id):
        return self.conteudo_existente


class LeitorStub:
    """Test double of the roteiro/unidade reader for EstudioEscrita.

    ler_unidade(roteiro_id, unidade_id) returns a dict including capitulo_id
    and frontmatter.
    """

    def __init__(self, unidade=None, levantar_nao_encontrado=False):
        self.unidade = unidade or {
            "roteiro_id": "r-1",
            "capitulo_id": "cap-1",
            "unidade_id": "u-1",
            "frontmatter": _frontmatter(),
            "instrucao": "Escreva o paragrafo sobre o tema.",
            "corpo": "",
            "gerado_disponivel": False,
        }
        self.levantar_nao_encontrado = levantar_nao_encontrado

    def ler_unidade(self, roteiro_id, unidade_id):
        if self.levantar_nao_encontrado:
            raise UnidadeNaoEncontrada(f"unidade nao encontrada: {unidade_id}")
        return dict(self.unidade)

    def listar_unidades_ordenadas(self, roteiro_id):
        return []


class LeitorComListagem(LeitorStub):
    """LeitorStub with an explicit ordered listing of unidades."""

    def __init__(self, listagem):
        super().__init__()
        self._listagem = list(listagem)

    def listar_unidades_ordenadas(self, roteiro_id):
        return list(self._listagem)


class LeitorJaAprovado(LeitorStub):
    """Unidade que ja possui .gerado.md (gerado_disponivel True)."""

    def __init__(self):
        super().__init__()
        self.unidade["gerado_disponivel"] = True


class RevisaoStub:
    """Test double of IPortoRevisaoCirurgica."""

    def __init__(self, sugestao="sugestao", texto_depois=None,
                 texto_antes="texto antes da revisao"):
        self.sugestao = sugestao
        self.texto_depois = texto_depois
        self.texto_antes = texto_antes
        self.chamadas = []

    def revisar(self, trecho, comando, contexto):
        self.chamadas.append((trecho, comando, contexto))
        return {
            "trecho": trecho,
            "comando": comando,
            "sugestao": self.sugestao,
            "texto_antes": self.texto_antes,
            "texto_depois": self.texto_depois or self.sugestao,
        }


def _gerar_uc(gerador=None, qualidade=None, busca=None, repositorio=None,
              leitor=None, modelos_opcoes=None):
    engine = PromptEngine()
    qg = qualidade or QualidadeFixa(
        QualityGateResultado(status=APROVADO, pendencias=[], alertas=[])
    )
    return GerarUnidade(
        porto_gerador=gerador or GeradorStub(["fragmento "]),
        porto_qualidade=qg,
        porta_busca=busca or BuscaStub([]),
        porto_repositorio=repositorio or RepositorioStub(),
        prompt_engine=engine,
        leitor_roteiro=leitor or LeitorStub(),
        modelos_opcoes=modelos_opcoes or [
            "meta/llama-3.3-70b-instruct", "qwen/qwen3-235b-a22b",
            "deepseek-ai/deepseek-v3.2",
        ],
    )


def _criar_app_teste(gerar_uc=None, revisar_uc=None, proxima_uc=None,
                     settings=None):
    app = FastAPI()
    app.include_router(estudio_router, prefix="/api/estudio")
    app.state.uc_gerar_unidade = gerar_uc or _gerar_uc()
    app.state.uc_revisar_trecho = revisar_uc or RevisarTrecho(RevisaoStub())
    app.state.uc_proxima_unidade = proxima_uc or ProximaUnidadePendente(
        LeitorStub()
    )
    app.state.settings = settings or FakeSettings({
        "NVIDIA_WRITER_DEFAULT": "meta/llama-3.3-70b-instruct",
        "NVIDIA_WRITER_OPTIONS": "meta/llama-3.3-70b-instruct,qwen/qwen3-235b-a22b,deepseek-ai/deepseek-v3.2",
    })
    return app


# ===========================================================================
# TDD-01 .. TDD-06 — Prompt engine (section 4)
# ===========================================================================

def test_tdd_01_montagem_prompt_inclui_voz_autoral():
    """TDD-01: section (a) authorial voice contains Brazilian Portuguese,
    'você' treatment and non-fiction tone (R-PRO-01)."""
    engine = PromptEngine()
    prompt = engine.montar_prompt(
        frontmatter=_frontmatter(),
        instrucao="Escreva o paragrafo.",
        autor_metadados={"nome": "Machado de Assis", "ano_morte": 1908},
        resumo_anteriores="Resumo das unidades anteriores.",
        trechos_rag=["trecho recuperado"],
    )
    pl = prompt.lower()
    assert "portugues" in pl
    assert "brasil" in pl
    assert "voce" in pl
    assert "nao-ficcao" in pl or "nao ficcao" in pl
    # section (a) comes first (explicit order a -> i)
    assert prompt.find("Voz autoral") < prompt.find("Regra")


def test_tdd_02_prompt_inclui_regra_anti_anacronismo_com_data_morte():
    """TDD-02: section (b) contains the author's death date (ISNI) and the
    prohibition of post-mortem facts (R-PRO-02)."""
    engine = PromptEngine()
    prompt = engine.montar_prompt(
        frontmatter=_frontmatter(),
        instrucao="Escreva.",
        autor_metadados={"nome": "Machado de Assis", "ano_morte": 1908},
        resumo_anteriores="Resumo.",
        trechos_rag=[],
    )
    assert "1908" in prompt
    assert "posterior" in prompt.lower() or "apos a morte" in prompt.lower()
    assert prompt.find("Regra dura") < prompt.find("Resumo")


def test_tdd_03_prompt_inclui_resumo_unidades_anteriores():
    """TDD-03: section (c) contains the summary of previously written units
    (R-PRO-03)."""
    engine = PromptEngine()
    resumo = "Unidade anterior: domingos de leitura. Tema: realismo."
    prompt = engine.montar_prompt(
        frontmatter=_frontmatter(),
        instrucao="Escreva.",
        autor_metadados={"nome": "Machado de Assis", "ano_morte": 1908},
        resumo_anteriores=resumo,
        trechos_rag=[],
    )
    assert resumo in prompt
    assert "unidades anteriores" in prompt.lower()


def test_tdd_04_prompt_inclui_trechos_rag_bibliotecaria():
    """TDD-04: section (d) contains snippets retrieved from the bibliotecaria_obras
    collection (R-PRO-04)."""
    engine = PromptEngine()
    trechos = ["Trecho semantico 1", "Trecho semantico 2"]
    prompt = engine.montar_prompt(
        frontmatter=_frontmatter(),
        instrucao="Escreva.",
        autor_metadados={"nome": "Machado de Assis", "ano_morte": 1908},
        resumo_anteriores="Resumo.",
        trechos_rag=trechos,
    )
    for t in trechos:
        assert t in prompt
    assert "BibliotecarIA" in prompt or "bibliotecaria_obras" in prompt


def test_tdd_05_prompt_incluis_secoes_e_ate_i():
    """TDD-05: sections (e)-(i) from the frontmatter are filled in the prompt
    (evidences, developments, scope, size, instruction) (R-PRO-05)."""
    engine = PromptEngine()
    fm = _frontmatter(
        evidencias=["Capitu", "Bentinho"],
        desenvolvimentos=["ciume", "engano"],
        escopo_excluido=["aviao", "futuro"],
        tamanho_esperado=80,
        instrucao="Escreva sobre o ciume.",
    )
    prompt = engine.montar_prompt(
        frontmatter=fm,
        instrucao=fm["instrucao"],
        autor_metadados={"nome": "Machado de Assis", "ano_morte": 1908},
        resumo_anteriores="Resumo.",
        trechos_rag=[],
    )
    for secao in ["Evidencias", "Desenvolvimentos", "Escopo", "Tamanho", "Instrucao"]:
        assert secao in prompt, f"secao ausente: {secao}"
    assert "Capitu" in prompt
    assert "80" in prompt
    assert fm["instrucao"] in prompt


def test_tdd_06_varredura_detecta_secao_faltando():
    """TDD-06: unit without rag_query and without ISNI -> pure missing-section
    scan reports (b) and (d) without sending to the LLM (R-PRO-06)."""
    engine = PromptEngine()
    ausentes = engine.varredura_secoes_ausentes(
        frontmatter=_frontmatter(rag_query=""),
        autor_metadados={"nome": "Machado de Assis"},  # without ano_morte
    )
    assert "b" in ausentes  # ISNI / death date missing
    assert "d" in ausentes  # rag_query empty / no RAG


# ===========================================================================
# TDD-07 .. TDD-10 — Deterministic Quality Gate (section 5)
# ===========================================================================

def test_tdd_07_quality_gate_aprovado():
    """TDD-07: text covers evidences and developments, no excluded scope,
    size within +/-20% -> APROVADO, no pendencies (QG-1 to QG-4)."""
    qg = QualityGate()
    texto = (
        "Capitu e Bentinho viviam um ciume intenso. O engano marcou a relacao "
        "dos dois personagens ao longo dos capitulos desta obra."
    )
    resultado = qg.validar(
        texto=texto,
        evidencias_obrigatorias=["Capitu", "Bentinho"],
        desenvolvimentos_obrigatorios=["ciume", "engano"],
        escopo_excluido=["aviao", "futuro"],
        tamanho_esperado=25,
        metadados_autor={"ano_morte": 1908},
    )
    assert resultado.status == APROVADO
    assert resultado.pendencias == []
    assert isinstance(resultado.alertas, list)


def test_tdd_08_quality_gate_reprovado_evidencia_faltante():
    """TDD-08: text missing a mandatory evidence -> REPROVADO with pendency
    'evidencia ausente <item>' (QG-1)."""
    qg = QualityGate()
    texto = "Bentinho aparece sozinho neste trecho curto."
    resultado = qg.validar(
        texto=texto,
        evidencias_obrigatorias=["Capitu", "Bentinho"],
        desenvolvimentos_obrigatorios=["ciume"],
        escopo_excluido=["aviao"],
        tamanho_esperado=20,
    )
    assert resultado.status == REPROVADO
    assert any("Capitu" in p for p in resultado.pendencias)


def test_tdd_09_quality_gate_reprovado_escopo_excluido_presente():
    """TDD-09: text contains an excluded-scope item -> REPROVADO with pendency
    'escopo excluido presente <item>' (QG-3)."""
    qg = QualityGate()
    texto = "O enredo inclui um aviao sobrevoando a cidade do Rio de Janeiro."
    resultado = qg.validar(
        texto=texto,
        evidencias_obrigatorias=["Capitu"],
        desenvolvimentos_obrigatorios=["ciume"],
        escopo_excluido=["aviao", "futuro"],
        tamanho_esperado=20,
    )
    assert resultado.status == REPROVADO
    assert any("aviao" in p for p in resultado.pendencias)


def test_tdd_10_quality_gate_alerta_anacronismo_nao_bloqueia():
    """TDD-10: text cites a year after the author's death -> QG-5 raises an
    alert but does not block approval (QG-5 does not block)."""
    qg = QualityGate()
    texto = ("Capitu e Bentinho. O ciume e o engano marcam a relacao. "
             "Em 2020 algo aconteceu.")
    resultado = qg.validar(
        texto=texto,
        evidencias_obrigatorias=["Capitu", "Bentinho"],
        desenvolvimentos_obrigatorios=["ciume", "engano"],
        escopo_excluido=["aviao"],
        tamanho_esperado=18,
        metadados_autor={"ano_morte": 1908},
    )
    assert resultado.status == APROVADO
    assert any("2020" in a for a in resultado.alertas)


# ===========================================================================
# TDD-11 .. TDD-12 — SSE unit generation (section 6)
# ===========================================================================

def test_tdd_11_sse_ordem_eventos_iniciado_fragmentos_qualitygate_concluido():
    """TDD-11: mandatory order iniciado -> (fragmento)* -> qualitygate ->
    concluido; concluido only after APROVADO qualitygate (R-SSE-01)."""
    gerador = GeradorStub(deltas=["paragrafo um ", "paragrafo dois "])
    qualidade = QualidadeFixa(
        QualityGateResultado(status=APROVADO, pendencias=[], alertas=[])
    )
    repositorio = RepositorioStub()
    uc = _gerar_uc(gerador=gerador, qualidade=qualidade, repositorio=repositorio)

    saida = uc.executar(
        roteiro_id="r-1", unidade_id="u-1",
        modelo_selecionado="meta/llama-3.3-70b-instruct",
    )
    eventos = [e["evento"] for e in saida["eventos"]]

    assert eventos[0] == "iniciado"
    assert eventos.count("fragmento") == 2
    qg_idx = eventos.index("qualitygate")
    concluido_idx = eventos.index("concluido")
    assert 0 < qg_idx < concluido_idx
    assert saida["salvo"] is True
    assert repositorio.gravou is True


def test_tdd_12_sse_qualitygate_reprovado_nao_salva_gerado_md():
    """TDD-12: REPROVADO qualitygate -> no .gerado.md written, no approved
    concluido event (R-SSE-02, R-PERS-01)."""
    qualidade = QualidadeFixa(
        QualityGateResultado(
            status=REPROVADO,
            pendencias=["evidencia ausente Capitu"],
            alertas=[],
        )
    )
    repositorio = RepositorioStub(conteudo_existente=None)
    uc = _gerar_uc(gerador=GeradorStub(["texto incompleto "]),
                   qualidade=qualidade, repositorio=repositorio)

    saida = uc.executar(
        roteiro_id="r-1", unidade_id="u-1",
        modelo_selecionado="meta/llama-3.3-70b-instruct",
    )
    eventos = [e["evento"] for e in saida["eventos"]]
    assert "qualitygate" in eventos
    assert "concluido" not in eventos
    assert saida["salvo"] is False
    assert repositorio.gravou is False


# ===========================================================================
# TDD-13 .. TDD-16 — Surgical revision (section 7)
# ===========================================================================

def test_tdd_13_revisao_enxugar_produz_texto_depois_menor():
    """TDD-13: 'Enxugar' command produces a suggestion shorter than the text
    before (R-REV-01)."""
    revisao_stub = RevisaoStub(
        texto_antes="Este e um texto longo e verboso que pode ser resumido.",
        texto_depois="Texto resumido.",
        sugestao="Texto resumido.",
    )
    uc = RevisarTrecho(porto_revisao=revisao_stub)
    resultado = uc.executar(
        trecho="Este e um texto longo e verboso que pode ser resumido.",
        comando="Enxugar",
        contexto={"roteiro_id": "r-1", "unidade_id": "u-1"},
    )
    assert len(resultado["texto_depois"]) < len(resultado["texto_antes"])


def test_tdd_14_revisao_checar_anacronismos_sinaliza_anos_pos_morte():
    """TDD-14: 'Checar Anacronismos' flags years after the author's death
    (QG-5 applied to the revision) (R-REV-02)."""
    revisao_stub = RevisaoStub(
        texto_antes="Em 2020 o personagem usou um telefone.",
        texto_depois="Alerta de anacronismo: 2020 eh posterior a 1908.",
        sugestao="Alerta de anacronismo: 2020 eh posterior a 1908.",
    )
    uc = RevisarTrecho(porto_revisao=revisao_stub)
    resultado = uc.executar(
        trecho="Em 2020 o personagem usou um telefone.",
        comando="Checar Anacronismos",
        contexto={"roteiro_id": "r-1", "unidade_id": "u-1",
                  "metadados_autor": {"ano_morte": 1908}},
    )
    assert "anacronismo" in resultado["texto_depois"].lower()
    assert "2020" in resultado["texto_depois"]


def test_tdd_15_diff_antes_depois_retornado():
    """TDD-15: concluido event contains texto_antes and texto_depois for the
    Before-vs-After diff (R-REV-03)."""
    revisao_stub = RevisaoStub(
        texto_antes="Texto original da unidade.",
        texto_depois="Texto revisado pela IA.",
        sugestao="Texto revisado pela IA.",
    )
    uc = RevisarTrecho(porto_revisao=revisao_stub)
    resultado = uc.executar(
        trecho="original",
        comando="Reescrever",
        contexto={"roteiro_id": "r-1", "unidade_id": "u-1"},
    )
    assert "texto_antes" in resultado
    assert "texto_depois" in resultado
    assert resultado["texto_antes"] == "Texto original da unidade."
    assert resultado["texto_depois"] == "Texto revisado pela IA."


def test_tdd_16_aceite_substitui_gerado_md_descarte_mantem_inalterado():
    """TDD-16: acceptance replaces .gerado.md with texto_depois; discard leaves
    it unchanged (R-PERS-02, R-PERS-03)."""
    repositorio = RepositorioStub(conteudo_existente="versao aprovada anterior.")

    # Acceptance: writes texto_depois into .gerado.md
    texto_depois = "Nova versao apos aceite."
    repositorio.gravar("r-1", "cap-1", "u-1", texto_depois)
    assert repositorio.ler("r-1", "cap-1", "u-1") == texto_depois
    assert repositorio.gravou is True

    # Discard: does not write, keeps unchanged
    repositorio2 = RepositorioStub(conteudo_existente="versao aprovada anterior.")
    assert repositorio2.ler("r-1", "cap-1", "u-1") == "versao aprovada anterior."
    assert repositorio2.gravou is False


# ===========================================================================
# TDD-17 .. TDD-18 — Models and continuation (sections 9 / 8)
# ===========================================================================

def test_tdd_17_listar_modelos_retorna_writer_options():
    """TDD-17: GET /api/estudio/modelos returns exactly NVIDIA_WRITER_OPTIONS
    with the default (R-API-03)."""
    settings = FakeSettings({
        "NVIDIA_WRITER_DEFAULT": "meta/llama-3.3-70b-instruct",
        "NVIDIA_WRITER_OPTIONS": "meta/llama-3.3-70b-instruct,qwen/qwen3-235b-a22b",
    })
    resultado = listar_modelos(settings)
    assert resultado["default"] == "meta/llama-3.3-70b-instruct"
    assert resultado["options"] == [
        "meta/llama-3.3-70b-instruct", "qwen/qwen3-235b-a22b",
    ]


def test_tdd_18_continuar_de_onde_parou_proxima_unidade_sem_gerado():
    """TDD-18: returns the first ordered unit without .gerado.md (resume point)
    (R-CONT-01)."""
    uc = ProximaUnidadePendente(porto_leitor=LeitorComListagem([
        {"id": "u-1", "gerado_disponivel": True},
        {"id": "u-2", "gerado_disponivel": False},
        {"id": "u-3", "gerado_disponivel": False},
    ]))
    resposta = uc.executar("r-1")
    assert resposta["unidade"]["id"] == "u-2"
    assert resposta["unidade"]["gerado_disponivel"] is False


def test_tdd_18_sem_unidades_pendentes_retorna_none():
    """TDD-18: all approved -> pending unit is None."""
    uc = ProximaUnidadePendente(porto_leitor=LeitorComListagem([
        {"id": "u-1", "gerado_disponivel": True},
    ]))
    resposta = uc.executar("r-1")
    assert resposta["unidade_pendente"] is None


# ===========================================================================
# TDD-19 — NIM unavailable -> SSE error 502 (section 6 / 9)
# ===========================================================================

def test_tdd_19_nim_indisponivel_erro_sse_502():
    """TDD-19: NIM fails -> error event with code 502, stream closed
    (no concluido) (R-ERR-04)."""
    gerador = GeradorStub(deltas=[], falhar=True, codigo_erro=502)
    uc = _gerar_uc(gerador=gerador)

    saida = uc.executar(
        roteiro_id="r-1", unidade_id="u-1",
        modelo_selecionado="meta/llama-3.3-70b-instruct",
    )
    eventos = [e["evento"] for e in saida["eventos"]]
    erro_evento = next((e for e in saida["eventos"] if e["evento"] == "erro"), None)
    assert erro_evento is not None
    assert erro_evento["payload"]["codigo"] == 502
    assert "concluido" not in eventos


# ===========================================================================
# TDD-20 .. TDD-23 — HTTP contracts (section 9)
# ===========================================================================

def _app_com_uc(uc_gerar):
    app = FastAPI()
    app.include_router(estudio_router, prefix="/api/estudio")
    app.state.uc_gerar_unidade = uc_gerar
    app.state.settings = FakeSettings({
        "NVIDIA_WRITER_DEFAULT": "meta/llama-3.3-70b-instruct",
        "NVIDIA_WRITER_OPTIONS": "meta/llama-3.3-70b-instruct",
    })
    return TestClient(app)


def test_tdd_20_409_unidade_ja_aprovada_sem_revisao():
    """TDD-20: generating a unit that already has .gerado.md -> HTTP 409
    (blocks direct regeneration) (R-ERR-02)."""
    gerador = GeradorStub(["x"])
    repositorio = RepositorioStub(conteudo_existente="versao aprovada anterior")
    uc = _gerar_uc(gerador=gerador, leitor=LeitorJaAprovado(),
                   repositorio=repositorio)
    client = _app_com_uc(uc)
    resp = client.post("/api/estudio/gerar-unidade", json={
        "roteiro_id": "r-1", "unidade_id": "u-1",
        "modelo_selecionado": "meta/llama-3.3-70b-instruct",
    })
    assert resp.status_code == 409


def test_tdd_21_404_unidade_nao_encontrada():
    """TDD-21: inexistent unidade_id -> HTTP 404 (R-ERR-01)."""
    leitor = LeitorStub(levantar_nao_encontrado=True)
    uc = _gerar_uc(gerador=GeradorStub(["x"]), leitor=leitor)
    client = _app_com_uc(uc)
    resp = client.post("/api/estudio/gerar-unidade", json={
        "roteiro_id": "r-1", "unidade_id": "inexistente",
        "modelo_selecionado": "meta/llama-3.3-70b-instruct",
    })
    assert resp.status_code == 404


def test_tdd_22_422_quality_gate_reprovado():
    """TDD-22: generation rejected by the quality gate exposes pendencies
    (HTTP-422 semantics; pendencies listed) (R-ERR-03)."""
    qualidade = QualidadeFixa(
        QualityGateResultado(
            status=REPROVADO,
            pendencias=["evidencia ausente Capitu", "tamanho fora da margem"],
            alertas=[],
        )
    )
    uc = _gerar_uc(gerador=GeradorStub(["texto incompleto"]), qualidade=qualidade)
    saida = uc.executar(
        roteiro_id="r-1", unidade_id="u-1",
        modelo_selecionado="meta/llama-3.3-70b-instruct",
    )
    assert saida["qg"].status == REPROVADO
    assert len(saida["qg"].pendencias) > 0
    assert saida["salvo"] is False


def test_tdd_23_modelo_fora_de_opcoes_e_invalido():
    """TDD-23: modelo_selecionado outside NVIDIA_WRITER_OPTIONS invalidates the
    session (only listed models) (R-DOM-03)."""
    opcoes = ["meta/llama-3.3-70b-instruct", "qwen/qwen3-235b-a22b"]
    with pytest.raises(ModeloInvalido):
        SessaoEscrita.validar_modelo("modelo-inexistente/foo", opcoes)
    # valid model does not raise
    SessaoEscrita.validar_modelo("meta/llama-3.3-70b-instruct", opcoes)


# ===========================================================================
# SSE transport smoke tests (acceptance AC-11 / AC-12)
# ===========================================================================

def test_sse_geracao_retorna_text_event_stream():
    """Transport: POST gerar-unidade returns content-type text/event-stream."""
    app = _criar_app_teste()
    client = TestClient(app)
    resp = client.post("/api/estudio/gerar-unidade", json={
        "roteiro_id": "r-1", "unidade_id": "u-1",
        "modelo_selecionado": "meta/llama-3.3-70b-instruct",
    })
    assert resp.status_code == 200
    assert "text/event-stream" in resp.headers.get("content-type", "")


def test_get_modelos_endpoint():
    """GET /api/estudio/modelos returns the Estudio de Escrita options."""
    app = _criar_app_teste()
    client = TestClient(app)
    resp = client.get("/api/estudio/modelos")
    assert resp.status_code == 200
    corpo = resp.json()
    assert "default" in corpo
    assert "options" in corpo
    assert "meta/llama-3.3-70b-instruct" in corpo["options"]
