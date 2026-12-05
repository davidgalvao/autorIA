// Domain types for Unidade (writing unit)
// Mirrors backend DTOs defined in specs

import type { FontePrioritaria } from './roteiro';

export interface UnidadeFrontmatter {
  id: string;
  tese: string;
  rag_query: string;
  temas_busca: string[];
  fontes_prioritarias: FontePrioritaria[];
  evidencias_obrigatorias: string[];
  desenvolvimentos_obrigatorios: string[];
  escopo_excluido: string[];
  tamanho_esperado: number;
}

export interface UnidadeDetalhe {
  roteiro_id: string;
  capitulo_id: string;
  unidade_id: string;
  frontmatter: UnidadeFrontmatter;
  instrucao: string;
  corpo: string;
  gerado_disponivel: boolean;
  conteudo_gerado: string | null;
  versao_gerado: number | null;
  caminho_arquivo: string;
  caminho_gerado: string | null;
}

export interface ProximaUnidadePendente {
  roteiro_id: string;
  unidade_pendente: UnidadeDetalhe | null;
  mensagem: string | null;
}
