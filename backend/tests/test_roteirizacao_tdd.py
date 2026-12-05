"""Testes TDD do contexto Roteirizacao (TDD-ROTE-01 a TDD-ROTE-11).

Escritos PRIMEIRO (TDD estrito), antes da implementacao de dominio,
parser/serializador, adaptador filesystem e rotas CRUD.

Cada funcao referencia a API que sera implementada; ate a implementacao
existir os testes falham (import/AttributeError/assert).
"""

import sys
from pathlib import Path

import pytest

# Garante import de src.* a partir de backend/src
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from src.domain.roteirizacao.excecoes import (  # noqa: E402
    ErroDominio,
    CampoObrigatorioAusente,
    TamanhoEsperadoInvalido,
    EstruturaInvalida,
    UnidadeDuplicada,
    RoteiroNaoEncontrado,
    CapituloNaoEncontrado,
    UnidadeNaoEncontrada,
    SlugInvalido,
)
from src.domain.roteirizacao.entities import (  # noqa: E402
    LivroRoteiro,
    Capitulo,
    Unidade,
    TextoGerado,
)
from src.domain.roteirizacao.ports import (  # noqa: E402
    IPortoLeitorRoteiro,
    IPortoEscritorRoteiro,
    IPortoSerializadorFrontmatter,
    IPortoValidadorEstruturaUnidade,
)
from src.infrastructure.filesystem.serializador import (  # noqa: E402
    SerializadorUnidadeYamlMd,
)
from src.infrastructure.filesystem.validador import (  # noqa: E402
    ValidadorEstruturaUnidade,
)
from src.infrastructure.filesystem.roteiro_adapter import (  # noqa: E402
    RoteiroArquivoAdapter,
)
from src.application.roteirizacao.use_cases import (  # noqa: E402
    CriarRoteiro,
    ListarRoteiros,
    LerRoteiro,
    CriarCapitulo,
    LerCapitulo,
    CriarUnidade,
    LerUnidade,
    AtualizarUnidade,
    ExcluirUnidade,
    ProximaUnidadePendente,
)


# ---------------------------------------------------------------------------
# Fixtures / dados de apoio
# ---------------------------------------------------------------------------

def _frontmatter_completo(id_unidade="unidade-1-3", tamanho=300):
    return {
        "id": id_unidade,
        "tese": "Tese central da unidade.",
        "rag_query": "consulta de busca da unidade",
        "temas_busca": ["tema A", "tema B"],
        "fontes_prioritarias": [
            {"autor": "Machado de Assis", "obra_contem": "Dom Casmurro"}
        ],
        "evidencias_obrigatorias": ["evidencia 1"],
        "desenvolvimentos_obrigatorios": ["desenvolvimento 1"],
        "escopo_excluido": ["conteudo excluido"],
        "tamanho_esperado": tamanho,
    }


def _conteudo_arquivo_md(frontmatter, instrucao="Escreva o paragrafo.", corpo=""):
    """Monta o texto completo de um .md de unidade (frontmatter + # Instrucao + corpo)."""
    serializador = SerializadorUnidadeYamlMd()
    return serializador.serializar(
        {"frontmatter": frontmatter, "instrucao": instrucao, "corpo": corpo}
    )


# ===========================================================================
# TDD-ROTE-01 — Parse de frontmatter YAML valido com todos os campos
# ===========================================================================
def test_tdd_rote_01_parse_frontmatter_valido_todos_campos():
    """R-UNI-02: todos os 9 campos do frontmatter presentes e tipados;
    instrucao e corpo separados corretamente."""
    serializador = SerializadorUnidadeYamlMd()
    conteudo = _conteudo_arquivo_md(_frontmatter_completo())

    resultado = serializador.parse(conteudo)

    fm = resultado["frontmatter"]
    assert fm["id"] == "unidade-1-3"
    assert fm["tese"] == "Tese central da unidade."
    assert fm["rag_query"] == "consulta de busca da unidade"
    assert fm["temas_busca"] == ["tema A", "tema B"]
    assert fm["fontes_prioritarias"] == [
        {"autor": "Machado de Assis", "obra_contem": "Dom Casmurro"}
    ]
    assert fm["evidencias_obrigatorias"] == ["evidencia 1"]
    assert fm["desenvolvimentos_obrigatorios"] == ["desenvolvimento 1"]
    assert fm["escopo_excluido"] == ["conteudo excluido"]
    assert fm["tamanho_esperado"] == 300
    assert isinstance(fm["tamanho_esperado"], int)
    assert isinstance(fm["fontes_prioritarias"], list)
    assert isinstance(fm["fontes_prioritarias"][0], dict)
    assert resultado["instrucao"] == "Escreva o paragrafo."
    assert resultado["corpo"] == ""


# ===========================================================================
# TDD-ROTE-02 — Campo obrigatorio ausente -> 422
# ===========================================================================
def test_tdd_rote_02_campo_obrigatorio_ausente_422():
    """Qualquer campo obrigatorio ausente (ou tamanho_esperado nao positivo)
    -> excecao de dominio mapeada a HTTP 422; nada gravado/alterado."""
    class ValidadorFalso(IPortoValidadorEstruturaUnidade):
        def validar(self, frontmatter):
            return ["campo obrigatorio ausente: tamanho_esperado"]

    class EscritorFalso(IPortoEscritorRoteiro):
        def salvar_unidade(self, roteiro_id, capitulo_id, unidade):
            raise AssertionError("nada deveria ser gravado quando ha erro de validacao")

    uc = CriarUnidade(
        porto_escritor=EscritorFalso(),
        porto_serializador=SerializadorUnidadeYamlMd(),
        porto_validador=ValidadorFalso(),
    )
    dados = dict(_frontmatter_completo())
    del dados["tamanho_esperado"]

    with pytest.raises(CampoObrigatorioAusente) as exc:
        uc.executar(
            roteiro_id="roteiro-1",
            capitulo_id="cap-1",
            unidade={"frontmatter": dados, "instrucao": "instr", "corpo": ""},
        )

    assert exc.value.codigo_http == 422
    assert "tamanho_esperado" in str(exc.value)


def test_tdd_rote_02_tamanho_esperado_nao_positivo_422():
    """tamanho_esperado deve ser inteiro estritamente positivo (R-UNI-03)."""
    class ValidadorFalso(IPortoValidadorEstruturaUnidade):
        def validar(self, frontmatter):
            return ["tamanho_esperado deve ser inteiro estritamente positivo"]

    class EscritorFalso(IPortoEscritorRoteiro):
        def salvar_unidade(self, roteiro_id, capitulo_id, unidade):
            raise AssertionError("nada deveria ser gravado")

    uc = CriarUnidade(
        porto_escritor=EscritorFalso(),
        porto_serializador=SerializadorUnidadeYamlMd(),
        porto_validador=ValidadorFalso(),
    )
    dados = dict(_frontmatter_completo())
    dados["tamanho_esperado"] = 0

    with pytest.raises(CampoObrigatorioAusente) as exc:
        uc.executar(
            roteiro_id="roteiro-1",
            capitulo_id="cap-1",
            unidade={"frontmatter": dados, "instrucao": "instr", "corpo": ""},
        )

    assert exc.value.codigo_http == 422


# ===========================================================================
# TDD-ROTE-03 — Serializacao preservando frontmatter + instrucao + corpo
# (round-trip, ordem fixa dos campos)
# ===========================================================================
def test_tdd_rote_03_serializacao_round_trip_ordem_campos():
    """Round-trip serialize->parse->serialize e identico; ordem fixa dos
    campos preservada na serializacao."""
    serializador = SerializadorUnidadeYamlMd()
    dados = {
        "frontmatter": _frontmatter_completo(),
        "instrucao": "Instrucao de escrita da unidade.",
        "corpo": "Corpo inicial do paragrafo.",
    }

    texto = serializador.serializar(dados)

    # Estrutura: --- ... --- # Instrucao ... corpo
    assert texto.startswith("---\n")
    partes = texto.split("---\n", 2)
    assert len(partes) == 3
    fechamento = partes[1]
    assert fechamento.endswith("\n") or fechamento.rstrip() == ""
    resto = partes[2]
    assert "# Instrucao" in resto

    # Ordem fixa dos campos no frontmatter serializado
    bloco_yaml = partes[1]
    ordem_esperada = [
        "id: unidade-1-3",
        "tese: Tese central da unidade.",
        "rag_query: consulta de busca da unidade",
        "temas_busca:",
        "fontes_prioritarias:",
        "evidencias_obrigatorias:",
        "desenvolvimentos_obrigatorios:",
        "escopo_excluido:",
        "tamanho_esperado: 300",
    ]
    indices = [bloco_yaml.find(campo) for campo in ordem_esperada]
    assert all(i != -1 for i in indices), "algum campo fixo nao encontrado"
    assert indices == sorted(indices), "os campos nao estao na ordem fixa"

    # Round-trip: releitura reproduz o mesmo objeto
    de_novo = serializador.parse(texto)
    assert de_novo["frontmatter"] == dados["frontmatter"]
    assert de_novo["instrucao"] == dados["instrucao"]
    assert de_novo["corpo"] == dados["corpo"]

    # Serializacao novamente eh idempotente
    texto2 = serializador.serializar(de_novo)
    assert texto2 == texto


# ===========================================================================
# TDD-ROTE-04 — Leitura de unidade sem .gerado.md -> pendente
# ===========================================================================
def test_tdd_rote_04_leitura_unidade_sem_gerado_pendente():
    """Unidade sem .gerado.md => gerado_disponivel=False, conteudo_gerado=None."""

    class LeitorFalso(IPortoLeitorRoteiro):
        def ler_unidade(self, roteiro_id, capitulo_id, unidade_id):
            return {
                "roteiro_id": roteiro_id,
                "capitulo_id": capitulo_id,
                "unidade_id": unidade_id,
                "frontmatter": _frontmatter_completo(),
                "instrucao": "Escreva o paragrafo.",
                "corpo": "",
                "gerado_disponivel": False,
                "conteudo_gerado": None,
                "versao_gerado": None,
            }

    uc = LerUnidade(porto_leitor=LeitorFalso())
    resposta = uc.executar("roteiro-1", "cap-1", "unidade-1-3")

    assert resposta["gerado_disponivel"] is False
    assert resposta["conteudo_gerado"] is None
    assert resposta["versao_gerado"] is None
    assert resposta["instrucao"] == "Escreva o paragrafo."
    assert resposta["corpo"] == ""


# ===========================================================================
# TDD-ROTE-05 — Leitura de unidade com .gerado.md -> aprovado
# ===========================================================================
def test_tdd_rote_05_leitura_unidade_com_gerado_disponivel():
    """Unidade com .gerado.md => gerado_disponivel=True, conteudo_gerado e
    versao_gerado preenchidos (R-GER-02)."""

    class LeitorFalso(IPortoLeitorRoteiro):
        def ler_unidade(self, roteiro_id, capitulo_id, unidade_id):
            return {
                "roteiro_id": roteiro_id,
                "capitulo_id": capitulo_id,
                "unidade_id": unidade_id,
                "frontmatter": _frontmatter_completo(),
                "instrucao": "Escreva o paragrafo.",
                "corpo": "rascunho do autor",
                "gerado_disponivel": True,
                "conteudo_gerado": "Versao aprovada/revisada do texto.",
                "versao_gerado": 2,
                "caminho_gerado": "./dados/roteiros/roteiro-1/cap-1/unidade-1-3.gerado.md",
            }

    uc = LerUnidade(porto_leitor=LeitorFalso())
    resposta = uc.executar("roteiro-1", "cap-1", "unidade-1-3")

    assert resposta["gerado_disponivel"] is True
    assert resposta["conteudo_gerado"] == "Versao aprovada/revisada do texto."
    assert resposta["versao_gerado"] == 2


# ===========================================================================
# TDD-ROTE-06 — Continuar de onde parou: proxima unidade sem .gerado.md
# ===========================================================================
def test_tdd_rote_06_proxima_unidade_pendente_primeira_sem_gerado():
    """Retorna a PRIMEIRA unidade ordenada (capitulo por numero, unidade por
    ordem) com gerado_disponivel=False (R-ROTE-05, fluxo de continuidade)."""

    class LeitorFalso(IPortoLeitorRoteiro):
        def listar_unidades_ordenadas(self, roteiro_id):
            return [
                {
                    "capitulo_id": "cap-1",
                    "numero": 1,
                    "numero_ordem_no_capitulo": 1,
                    "id": "unidade-1-1",
                    "tese": "ja escrita",
                    "gerado_disponivel": True,
                },
                {
                    "capitulo_id": "cap-1",
                    "numero": 1,
                    "numero_ordem_no_capitulo": 2,
                    "id": "unidade-1-2",
                    "tese": "proxima pendente",
                    "gerado_disponivel": False,
                },
                {
                    "capitulo_id": "cap-2",
                    "numero": 2,
                    "numero_ordem_no_capitulo": 1,
                    "id": "unidade-2-1",
                    "tese": "tambem pendente",
                    "gerado_disponivel": False,
                },
            ]

    uc = ProximaUnidadePendente(porto_leitor=LeitorFalso())
    resposta = uc.executar("roteiro-1")

    assert resposta["roteiro_id"] == "roteiro-1"
    unidade = resposta["unidade"]
    assert unidade is not None
    assert unidade["id"] == "unidade-1-2"
    assert unidade["numero_ordem_no_capitulo"] == 2
    assert unidade["tese"] == "proxima pendente"
    assert unidade["gerado_disponivel"] is False


def test_tdd_rote_06_sem_unidades_pendentes_retorna_null():
    """Se todas as unidades possuem .gerado.md => unidade_pendente = null."""

    class LeitorFalso(IPortoLeitorRoteiro):
        def listar_unidades_ordenadas(self, roteiro_id):
            return [
                {
                    "capitulo_id": "cap-1",
                    "numero": 1,
                    "numero_ordem_no_capitulo": 1,
                    "id": "unidade-1-1",
                    "tese": "escrita",
                    "gerado_disponivel": True,
                },
            ]

    uc = ProximaUnidadePendente(porto_leitor=LeitorFalso())
    resposta = uc.executar("roteiro-1")

    assert resposta["roteiro_id"] == "roteiro-1"
    assert resposta["unidade_pendente"] is None
    assert "Todas as unidades" in resposta["mensagem"]


# ===========================================================================
# TDD-ROTE-07 — Criacao de capitulo gera meta.yaml no disco
# ===========================================================================
def test_tdd_rote_07_criacao_capitulo_gera_meta_yaml_no_disco(tmp_path):
    """POST capitulo cria ./dados/roteiros/<roteiro>/<capitulo>/meta.yaml
    com {id, numero, titulo}; resposta 201 com o capitulo (R-CAP-02)."""

    class EscritorFalso(IPortoEscritorRoteiro):
        def __init__(self):
            self.gravado = None
        def salvar_capitulo(self, roteiro_id, capitulo):
            self.gravado = (roteiro_id, capitulo)

    escritor = EscritorFalso()
    uc = CriarCapitulo(porto_escritor=escritor)

    resposta = uc.executar(
        roteiro_id="roteiro-1",
        capitulo={"id": "capitulo-1", "numero": 1, "titulo": "Capitulo 1 — O encontro"},
    )

    assert resposta["id"] == "capitulo-1"
    assert resposta["numero"] == 1
    assert resposta["titulo"] == "Capitulo 1 — O encontro"
    assert resposta["roteiro_id"] == "roteiro-1"
    roteiro_id, capitulo = escritor.gravado
    assert roteiro_id == "roteiro-1"
    assert capitulo["id"] == "capitulo-1"
    assert capitulo["numero"] == 1


def test_tdd_rote_07_adapter_fs_grava_meta_yaml(tmp_path):
    """Adaptador filesystem grava meta.yaml em disco (integracao FS)."""
    adapter = RoteiroArquivoAdapter(diretorio_raiz=str(tmp_path))
    adapter.salvar_capitulo("roteiro-1", {"id": "cap-1", "numero": 1, "titulo": "Cap 1"})

    meta_path = Path(tmp_path) / "roteiro-1" / "cap-1" / "meta.yaml"
    assert meta_path.exists()
    conteudo = meta_path.read_text(encoding="utf-8")
    assert "id: cap-1" in conteudo
    assert "numero: 1" in conteudo
    assert "titulo: Cap 1" in conteudo


# ===========================================================================
# TDD-ROTE-08 — Criacao de unidade grava .md com frontmatter valido
# ===========================================================================
def test_tdd_rote_08_criacao_unidade_grava_md_frontmatter_valido(tmp_path):
    """POST unidade grava <unidade_id>.md com frontmatter ---...--- +
    # Instrucao + corpo; resposta 201; frontmatter parseia e valida
    com todos os campos obrigatorios (R-UNI-01/02)."""

    class EscritorFalso(IPortoEscritorRoteiro):
        def __init__(self):
            self.gravado = None
        def salvar_unidade(self, roteiro_id, capitulo_id, unidade):
            self.gravado = (roteiro_id, capitulo_id, unidade)

    escritor = EscritorFalso()
    uc = CriarUnidade(
        porto_escritor=escritor,
        porto_serializador=SerializadorUnidadeYamlMd(),
        porto_validador=ValidadorEstruturaUnidade(),
    )

    unidade = {
        "frontmatter": _frontmatter_completo(id_unidade="unidade-1-3"),
        "instrucao": "Escreva o paragrafo sobre a tese.",
        "corpo": "",
    }
    resposta = uc.executar("roteiro-1", "capitulo-1", unidade)

    assert resposta["roteiro_id"] == "roteiro-1"
    assert resposta["capitulo_id"] == "capitulo-1"
    assert resposta["unidade"]["id"] == "unidade-1-3"
    assert resposta["unidade"]["gerado_disponivel"] is False

    roteiro_id, capitulo_id, gravado = escritor.gravado
    assert roteiro_id == "roteiro-1"
    assert capitulo_id == "capitulo-1"

    # gravado e o dict da unidade recebido pelo adaptador de escrita
    assert isinstance(gravado, dict)
    assert gravado["frontmatter"]["id"] == "unidade-1-3"
    assert gravado["frontmatter"]["tamanho_esperado"] == 300
    assert gravado["instrucao"] == "Escreva o paragrafo sobre a tese."
    assert gravado["corpo"] == ""

    # Round-trip: serializar o que foi gravado e reler reproduz os dados
    serializador = SerializadorUnidadeYamlMd()
    texto = serializador.serializar(gravado)
    lido = serializador.parse(texto)
    assert lido["frontmatter"]["tamanho_esperado"] == 300
    assert lido["instrucao"] == "Escreva o paragrafo sobre a tese."


def test_tdd_rote_08_adapter_fs_grava_unidade_md(tmp_path):
    """Adaptador filesystem grava .md da unidade com frontmatter valido (integracao FS)."""
    adapter = RoteiroArquivoAdapter(diretorio_raiz=str(tmp_path))
    adapter.salvar_capitulo("roteiro-1", {"id": "cap-1", "numero": 1, "titulo": "Cap 1"})

    unidade = {
        "frontmatter": _frontmatter_completo(id_unidade="u-1"),
        "instrucao": "Instrucao da unidade.",
        "corpo": "Corpo inicial.",
    }
    adapter.salvar_unidade("roteiro-1", "cap-1", unidade)

    arquivo = Path(tmp_path) / "roteiro-1" / "cap-1" / "u-1.md"
    assert arquivo.exists()
    texto = arquivo.read_text(encoding="utf-8")
    lido = SerializadorUnidadeYamlMd().parse(texto)
    assert lido["frontmatter"]["id"] == "u-1"
    assert lido["frontmatter"]["tamanho_esperado"] == 300
    assert lido["instrucao"] == "Instrucao da unidade."
    assert lido["corpo"] == "Corpo inicial."


# ===========================================================================
# TDD-ROTE-09 — Atualizacao de unidade persiste no disco
# ===========================================================================
def test_tdd_rote_09_atualizacao_unidade_persiste_no_disco(tmp_path):
    """PUT unidade alterando tese e corpo persiste em disco; releitura
    retorna novos valores; campos nao informados permanecem intactos."""

    adapter = RoteiroArquivoAdapter(diretorio_raiz=str(tmp_path))
    adapter.salvar_capitulo("roteiro-1", {"id": "cap-1", "numero": 1, "titulo": "Cap 1"})

    unidade_inicial = {
        "frontmatter": _frontmatter_completo(id_unidade="u-1", tamanho=300),
        "instrucao": "Instrucao original.",
        "corpo": "Corpo original.",
    }
    adapter.salvar_unidade("roteiro-1", "cap-1", unidade_inicial)

    # Atualiza apenas tese e corpo (PUT envia somente os campos que mudam)
    unidade_att = {
        "frontmatter": {"tese": "Tese atualizada."},
        "corpo": "Corpo atualizado.",
    }
    resultado = AtualizarUnidade(
        porto_escritor=adapter,
        porto_serializador=SerializadorUnidadeYamlMd(),
        porto_validador=ValidadorEstruturaUnidade(),
    ).executar("roteiro-1", "cap-1", "u-1", unidade_att)

    assert resultado["campos_atualizados"] == ["tese", "corpo"]

    # Releitura do disco reflete os novos valores
    texto = (Path(tmp_path) / "roteiro-1" / "cap-1" / "u-1.md").read_text(encoding="utf-8")
    lido = SerializadorUnidadeYamlMd().parse(texto)
    assert lido["frontmatter"]["tese"] == "Tese atualizada."
    assert lido["corpo"] == "Corpo atualizado."
    # Campo nao informado permanece intacto
    assert lido["frontmatter"]["tamanho_esperado"] == 300
    assert lido["frontmatter"]["rag_query"] == "consulta de busca da unidade"


# ===========================================================================
# TDD-ROTE-10 — ID duplicado de unidade -> 409
# ===========================================================================
def test_tdd_rote_10_id_duplicado_unidade_409():
    """POST unidade com id ja existente no livro -> HTTP 409; nenhum
    novo arquivo .md criado (R-UNI-01)."""

    class EscritorFalso(IPortoEscritorRoteiro):
        def salvar_unidade(self, roteiro_id, capitulo_id, unidade):
            raise UnidadeDuplicada("id da unidade ja existe no livro: unidade-1-3")

    escritor = EscritorFalso()
    uc = CriarUnidade(
        porto_escritor=escritor,
        porto_serializador=SerializadorUnidadeYamlMd(),
        porto_validador=ValidadorEstruturaUnidade(),
    )

    with pytest.raises(UnidadeDuplicada) as exc:
        uc.executar(
            "roteiro-1",
            "capitulo-1",
            {
                "frontmatter": _frontmatter_completo(id_unidade="unidade-1-3"),
                "instrucao": "instr",
                "corpo": "",
            },
        )

    assert exc.value.codigo_http == 409
    assert "ja existe" in str(exc.value)


# ===========================================================================
# TDD-ROTE-11 — Roteiro nao encontrado -> 404
# ===========================================================================
def test_tdd_rote_11_roteiro_nao_encontrado_404():
    """Operacao com roteiro_id inexistente -> HTTP 404 (GET roteiro e
    operacoes da unidade)."""

    class LeitorFalso(IPortoLeitorRoteiro):
        def ler_roteiro(self, roteiro_id):
            raise RoteiroNaoEncontrado("roteiro nao encontrado: inexistente")

    uc = LerRoteiro(porto_leitor=LeitorFalso())

    with pytest.raises(RoteiroNaoEncontrado) as exc:
        uc.executar("inexistente")

    assert exc.value.codigo_http == 404


def test_tdd_rote_11_operacao_unidade_roteiro_inexistente_404():
    """GET/PUT/DELETE de unidade com roteiro inexistente -> 404."""

    class LeitorFalso(IPortoLeitorRoteiro):
        def ler_unidade(self, roteiro_id, capitulo_id, unidade_id):
            raise RoteiroNaoEncontrado("roteiro nao encontrado")

    uc = LerUnidade(porto_leitor=LeitorFalso())

    with pytest.raises(RoteiroNaoEncontrado) as exc:
        uc.executar("inexistente", "cap-1", "u-1")

    assert exc.value.codigo_http == 404
