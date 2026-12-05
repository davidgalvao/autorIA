"""Value objects de dominio do contexto Bibliotecaria.

Sem dependencias de frameworks ou camadas externas.
Regras: slugificacao, validacao ISBN-10/ISBN-13, ISNI (ISO 27729),
enums de status e posicao (spec 01, secoes 3.1 e 3.5).
"""

from __future__ import annotations

import re
from enum import Enum


class StatusCatalogo(str, Enum):
    RASCUNHO = "rascunho"
    VALIDADO = "validado"
    INDEXADO = "indexado"
    ERRO = "erro"


class Posicao(str, Enum):
    A_FAVOR = "a_favor"
    CONTRA = "contra"
    NEUTRO = "neutro"


def slugificar(texto: str) -> str:
    """Deriva um slug deterministico: [a-z0-9]+(-[a-z0-9]+)*, sem espacos nem acentos."""
    if not texto or not texto.strip():
        raise ValueError("texto nao pode ser vazio para slugificacao")
    t = texto.strip().lower()
    # substitui acentos comuns por base ASCII
    map_acentos = {
        "á": "a", "à": "a", "â": "a", "ã": "a", "ä": "a",
        "é": "e", "ê": "e",
        "í": "i",
        "ó": "o", "ô": "o", "õ": "o", "ö": "o",
        "ú": "u", "ü": "u",
        "ç": "c",
        "ñ": "n",
    }
    t = "".join(map_acentos.get(c, c) for c in t)
    # mantem apenas alfanumericos e espacos/hifens como separadores
    t = re.sub(r"[^a-z0-9\s-]", " ", t)
    partes = [p for p in re.split(r"[\s-]+", t) if p]
    slug = "-".join(partes)
    if not slug:
        raise ValueError("texto nao gera slug valido")
    return slug


def _limpar_isbn(isbn: str) -> str:
    return isbn.replace("-", "").replace(" ", "").upper()


def validar_isbn(isbn: str) -> bool:
    """Valida ISBN-10 ou ISBN-13 (forma canonica: so digitos, hifens removidos).

    Aceita ISBN-13 (13 digitos numericos) e ISBN-10 (10 digitos, ultimo pode ser X).
    """
    if not isbn:
        return False
    limpo = _limpar_isbn(isbn)
    if len(limpo) == 13:
        return limpo.isdigit()
    if len(limpo) == 10:
        return limpo[:9].isdigit() and (limpo[9].isdigit() or limpo[9] == "X")
    return False


def validar_isni(isni: str) -> bool:
    """Valida ISNI ISO 27729: 15 digitos + dígito verificador (0-9 ou X)."""
    if not isni:
        return False
    limpo = isni.replace("-", "").replace(" ", "").upper()
    if len(limpo) != 16:
        return False
    if not (limpo[:15].isdigit() and (limpo[15].isdigit() or limpo[15] == "X")):
        return False
    # algoritmo de dígito verificador ISNI (mod 11 com pesos de 2 a 10 da direita para esquerda)
    soma = 0
    peso = 2
    for c in reversed(limpo[:15]):
        soma += int(c) * peso
        peso += 1
        if peso > 10:
            peso = 2
    resto = soma % 11
    digito_esperado = (12 - resto) % 11
    digito_real = 10 if limpo[15] == "X" else int(limpo[15])
    return digito_esperado == digito_real
