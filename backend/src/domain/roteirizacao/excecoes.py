"""Excecoes de dominio do contexto Roteirizacao.

Cada excecao carrega o codigo HTTP a que deve ser mapeada na camada de
entrada (contrato da Seção 6.11 da spec 02).
"""


class ErroDominio(Exception):
    """Excecao base de dominio com codigo HTTP associado."""

    def __init__(self, mensagem: str, codigo_http: int = 400) -> None:
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.codigo_http = codigo_http

    def __str__(self) -> str:  # pragma: no cover - simples
        return self.mensagem


class CampoObrigatorioAusente(ErroDominio):
    """Campo obrigatorio do frontmatter ausente (ou invalido). -> 422"""

    def __init__(self, mensagem: str) -> None:
        super().__init__(mensagem, codigo_http=422)


class TamanhoEsperadoInvalido(ErroDominio):
    """tamanho_esperado nao e inteiro estritamente positivo. -> 422"""

    def __init__(self, mensagem: str) -> None:
        super().__init__(mensagem, codigo_http=422)


class EstruturaInvalida(ErroDominio):
    """Estrutura do .md invalida (falta segundo --- ou secao # Instrucao). -> 422"""

    def __init__(self, mensagem: str) -> None:
        super().__init__(mensagem, codigo_http=422)


class SlugInvalido(ErroDominio):
    """Id/slug nao segue o padrao [a-z0-9]+(-[a-z0-9]+)*. -> 422"""

    def __init__(self, mensagem: str) -> None:
        super().__init__(mensagem, codigo_http=422)


class UnidadeDuplicada(ErroDominio):
    """id de unidade ja existente no livro. -> 409"""

    def __init__(self, mensagem: str) -> None:
        super().__init__(mensagem, codigo_http=409)


class CapituloDuplicado(ErroDominio):
    """id/numero de capitulo ja usado no roteiro. -> 409"""

    def __init__(self, mensagem: str) -> None:
        super().__init__(mensagem, codigo_http=409)


class RoteiroNaoEncontrado(ErroDominio):
    """Roteiro nao encontrado. -> 404"""

    def __init__(self, mensagem: str) -> None:
        super().__init__(mensagem, codigo_http=404)


class CapituloNaoEncontrado(ErroDominio):
    """Capitulo nao encontrado. -> 404"""

    def __init__(self, mensagem: str) -> None:
        super().__init__(mensagem, codigo_http=404)


class UnidadeNaoEncontrada(ErroDominio):
    """Unidade nao encontrada. -> 404"""

    def __init__(self, mensagem: str) -> None:
        super().__init__(mensagem, codigo_http=404)


class FalhaPersistencia(ErroDominio):
    """Falha de leitura/gravacao no filesystem. -> 503"""

    def __init__(self, mensagem: str) -> None:
        super().__init__(mensagem, codigo_http=503)
