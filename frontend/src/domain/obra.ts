// Domain types for Bibliotecaria context (catalog)
// Mirrors backend DTOs defined in specs/00_arquitetura_e_ddd.md and specs/04_spec_frontend_react.md

export type Posicao = 'a_favor' | 'contra' | 'neutro';
export type StatusCatalogo = 'rascunho' | 'validado' | 'indexado' | 'erro';

export interface CampoCatalogo {
  valor: string | number | null;
  status: 'preenchido' | 'vazio' | 'incerto';
  confianca: number | null;
  sugestao_modelo: string | null;
  fonte: string | null;
  motivo_incerteza: string | null;
}

export interface MetadadosCatalogo {
  obra_id: string | null;
  campos: Record<string, CampoCatalogo>;
  campos_preenchidos: string[];
  campos_vazios: string[];
  campos_incertos: string[];
  sugestoes_catalogador: Record<string, string>;
  fontes_consultadas: Array<{ provedor: string; consulta: string; status: string }>;
  isni_datas: { nascimento: number | null; morte: number | null } | null;
  status_catalogacao: StatusCatalogo;
}

export interface Obra {
  obra_id: string;
  slug_autor: string;
  slug_obra: string;
  autor: string;
  obra: string;
  ano: number | null;
  isbn: string | null;
  isni: string | null;
  area_conhecimento: string | null;
  tema: string | null;
  posicao: Posicao | null;
  regiao: string | null;
  resumo: string | null;
  caminho_pdf: string | null;
  caminho_metadados: string | null;
  status_catalogacao: StatusCatalogo;
  chunks: number;
}
