"""Serializador de unidade YAML + Markdown (IPortoSerializadorFrontmatter).

Implementa o formato estrito da spec 02, Seção 4:

---
<frontmatter campos na ordem fixa>
---
# Instrucao
<texto da instrucao>

<corpo markdown>
"""

from __future__ import annotations

from typing import Dict

import yaml

from src.domain.roteirizacao.excecoes import (
    CampoObrigatorioAusente,
    EstruturaInvalida,
)

# Ordem fixa dos campos do frontmatter (spec 02, secao 4.3).
CAMPOS_FRONTMATTER = [
    "id",
    "tese",
    "rag_query",
    "temas_busca",
    "fontes_prioritarias",
    "evidencias_obrigatorias",
    "desenvolvimentos_obrigatorios",
    "escopo_excluido",
    "tamanho_esperado",
]


class SerializadorUnidadeYamlMd:
    """Parse/serialize do arquivo de unidade .md (frontmatter + # Instrucao + corpo)."""

    # ------------------------------------------------------------------ parse
    def parse(self, texto_completo: str) -> Dict:
        """Converte texto de .md em {frontmatter, instrucao, corpo}.

        Regras de parse (spec 02, secao 4.2). Levanta EstruturaInvalida ou
        CampoObrigatorioAusente quando a estrutura e invalida.
        """
        if texto_completo is None:
            raise EstruturaInvalida("conteudo do arquivo nao pode ser nulo")

        linhas = texto_completo.split("\n")

        # 1. O arquivo deve comecar com --- na primeira linha.
        if not linhas or linhas[0].strip() != "---":
            raise EstruturaInvalida(
                "o arquivo deve comecar com '---' na primeira linha (frontmatter)"
            )

        # 2. Ler linhas ate o fechamento ---.
        indice_fechamento = None
        for i in range(1, len(linhas)):
            if linhas[i].strip() == "---":
                indice_fechamento = i
                break
        if indice_fechamento is None:
            raise EstruturaInvalida(
                "frontmatter nao possui fechamento '---' (estrutura invalida)"
            )

        bloco_yaml = "\n".join(linhas[1:indice_fechamento])

        # 3. Parse do YAML.
        try:
            frontmatter = yaml.safe_load(bloco_yaml) or {}
        except yaml.YAMLError as exc:
            raise EstruturaInvalida(f"frontmatter YAML invalido: {exc}") from exc

        if not isinstance(frontmatter, dict):
            raise EstruturaInvalida("frontmatter deve ser um mapeamento YAML")

        # 4. Validar campos obrigatorios (delegado ao validador de dominio aqui).
        self._validar_campos_obrigatorios(frontmatter)

        # 5. Separar o restante apos o segundo ---.
        restante = "\n".join(linhas[indice_fechamento + 1 :])

        # 6. Extrair secao # Instrucao e corpo.
        instrucao, corpo = self._extrair_instrucao_e_corpo(restante)

        return {"frontmatter": frontmatter, "instrucao": instrucao, "corpo": corpo}

    # ----------------------------------------------------------------- serializar
    def serializar(self, dados: Dict) -> str:
        """Converte {frontmatter, instrucao, corpo} para texto de .md.

        Regras de serializacao (spec 02, secao 4.3): ordem fixa dos campos,
        tamanho_esperado como inteiro, listas de modo que a releitura reproduza
        os mesmos valores.
        """
        frontmatter = dados.get("frontmatter") or {}
        instrucao = dados.get("instrucao") or ""
        corpo = dados.get("corpo") or ""

        linhas: list[str] = ["---"]
        for campo in CAMPOS_FRONTMATTER:
            valor = frontmatter.get(campo)
            linhas.extend(self._dump_campo(campo, valor))
        linhas.append("---")
        linhas.append("# Instrucao")
        if instrucao:
            linhas.append(instrucao)
        if corpo:
            linhas.append("")  # separador entre instrucao e corpo
            linhas.append(corpo)

        return "\n".join(linhas)

    # ------------------------------------------------------------------ utilitario
    def _dump_campo(self, campo: str, valor) -> list[str]:
        """Retorna as linhas YAML de um campo do frontmatter (valor pode ser
        escalar, lista ou dict). Escalares ficam na mesma chave; listas/dicts
        quebram linha e indentam o valor."""
        if valor is None:
            return [f"{campo}:"]
        if isinstance(valor, bool):
            return [f"{campo}: {'true' if valor else 'false'}"]
        if isinstance(valor, (int, float)):
            return [f"{campo}: {valor}"]
        if isinstance(valor, str):
            # safe_dump de uma string simples inclui o marcador de fim de
            # documento ('...'), que quebraria o YAML ao concatenar; portanto
            # escrevemos o valor direto, com aspas apenas quando necessario.
            texto = self._yaml_string(valor)
            return [f"{campo}: {texto}"]
        if isinstance(valor, list):
            linhas = [f"{campo}:"]
            texto = yaml.safe_dump(valor, default_flow_style=False).rstrip("\n")
            # remove marcador de fim de documento, se houver
            texto = "\n".join(l for l in texto.split("\n") if l.strip() != "...")
            for linha in texto.split("\n"):
                linhas.append("  " + linha)
            return linhas
        if isinstance(valor, dict):
            linhas = [f"{campo}:"]
            texto = yaml.safe_dump(valor, default_flow_style=False).rstrip("\n")
            texto = "\n".join(l for l in texto.split("\n") if l.strip() != "...")
            for linha in texto.split("\n"):
                linhas.append("  " + linha)
            return linhas
        return [f"{campo}: {valor}"]

    @staticmethod
    def _yaml_string(valor: str) -> str:
        """Representa uma string em YAML sem o marcador de fim de documento."""
        precisa_aspas = (
            not valor
            or valor[0] in "-:[]{}#&*!|>'\"@%`"
            or any(c in valor for c in (": ", "#", "\n", "\t"))
        )
        if precisa_aspas:
            return yaml.safe_dump(valor, default_flow_style=False).strip().rstrip("...").strip()
        return valor

    def _validar_campos_obrigatorios(self, frontmatter: Dict) -> None:
        for campo in CAMPOS_FRONTMATTER:
            if campo not in frontmatter:
                raise CampoObrigatorioAusente(
                    f"campo obrigatorio ausente no frontmatter: {campo}"
                )
        tamanho = frontmatter.get("tamanho_esperado")
        if isinstance(tamanho, bool) or not isinstance(tamanho, int) or tamanho <= 0:
            raise CampoObrigatorioAusente(
                "tamanho_esperado deve ser inteiro estritamente positivo"
            )

    def _extrair_instrucao_e_corpo(self, restante: str):
        """Extrai secao # Instrucao e o corpo apos ela.

        O texto da instrucao pode estar na mesma linha de '# Instrucao'
        (ex: '# Instrucao Escreva...') ou na linha imediatamente seguinte.
        """
        linhas = restante.split("\n")

        # Primeira linha nao vazia apos o segundo --- deve ser # Instrucao.
        indice_cabecalho = None
        for i, linha in enumerate(linhas):
            if linha.strip() != "":
                indice_cabecalho = i
                break

        if indice_cabecalho is None:
            raise EstruturaInvalida(
                "secao '# Instrucao' nao encontrada apos o frontmatter (estrutura invalida)"
            )

        linha_cabecalho = linhas[indice_cabecalho]
        if not linha_cabecalho.strip().startswith("# Instrucao"):
            raise EstruturaInvalida(
                "a primeira linha apos o frontmatter deve ser '# Instrucao'"
            )

        # Texto da instrucao: pode vir na mesma linha apos '# Instrucao '
        # ou na proxima linha nao vazia.
        pos = linha_cabecalho[len("# Instrucao"):]
        texto_instrucao = pos.strip()
        indice_instrucao_fim = indice_cabecalho
        if not texto_instrucao:
            # pega a proxima linha nao vazia como instrucao
            for j in range(indice_cabecalho + 1, len(linhas)):
                if linhas[j].strip() != "":
                    texto_instrucao = linhas[j].strip()
                    indice_instrucao_fim = j
                    break

        # O corpo e tudo depois da linha da instrucao.
        corpo_linhas = linhas[indice_instrucao_fim + 1 :]
        corpo = "\n".join(corpo_linhas)
        # Remove newlines iniciais deixados pelo separador entre instrucao e corpo.
        corpo = corpo.lstrip("\n")

        return texto_instrucao, corpo
