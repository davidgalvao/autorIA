// Domain types for Roteirizacao context (script/outline management)
// Mirrors backend DTOs defined in specs

export type StatusRoteiro = 'rascunho' | 'em_escrita' | 'pausado' | 'concluido';
export type StatusCapitulo = 'rascunho' | 'em_escrita' | 'concluido';

export interface FontePrioritaria {
  autor: string;
  obra_contem: string;
}

export interface Capitulo {
  id: string;
  numero: number;
  titulo: string;
  meta_yaml_path: string;
  status: StatusCapitulo;
  unidades: UnidadeResumo[];
  roteiro_id: string;
}

export interface UnidadeResumo {
  id: string;
  numero_ordem: number;
  tese: string;
  gerado_disponivel: boolean;
  tamanho_esperado: number;
}

export interface Roteiro {
  id: string;
  slug_autor: string;
  slug_obra: string;
  titulo: string;
  status: StatusRoteiro;
  capitulos: Capitulo[];
  unidades: number;
  unidades_pendentes: number;
  atualizado_em: string;
}
