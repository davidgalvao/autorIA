// DTO adapters: map backend raw responses to frontend domain types.
// Keeps domain pure; infrastructure handles the mapping.

import type {
  Obra,
  MetadadosCatalogo,
  CampoCatalogo,
  Roteiro,
  Capitulo,
  UnidadeDetalhe,
  ProximaUnidadePendente,
  ModelosDisponiveis,
  ModeloDisponivel,
  UnidadeResumo,
  UnidadeFrontmatter,
} from '@/domain/';

// Re-export domain types as the "adapted" contracts for convenience
export type {
  Obra,
  MetadadosCatalogo,
  CampoCatalogo,
  Roteiro,
  Capitulo,
  UnidadeDetalhe,
  ProximaUnidadePendente,
  ModelosDisponiveis,
  ModeloDisponivel,
};

// Adapt raw JSON (any) into domain types with safe defaults
export function adaptObra(raw: any): Obra {
  return {
    obra_id: raw?.obra_id ?? '',
    slug_autor: raw?.slug_autor ?? '',
    slug_obra: raw?.slug_obra ?? '',
    autor: raw?.autor ?? '',
    obra: raw?.obra ?? '',
    ano: raw?.ano ?? null,
    isbn: raw?.isbn ?? null,
    isni: raw?.isni ?? null,
    area_conhecimento: raw?.area_conhecimento ?? null,
    tema: raw?.tema ?? null,
    posicao: raw?.posicao ?? null,
    regiao: raw?.regiao ?? null,
    resumo: raw?.resumo ?? null,
    caminho_pdf: raw?.caminho_pdf ?? null,
    caminho_metadados: raw?.caminho_metadados ?? null,
    status_catalogacao: raw?.status_catalogacao ?? 'rascunho',
    chunks: raw?.chunks ?? 0,
  };
}

export function adaptMetadadosCatalogo(raw: any): MetadadosCatalogo {
  const camposRaw = raw?.campos ?? {};
  const campos: Record<string, CampoCatalogo> = {};
  for (const [key, value] of Object.entries(camposRaw)) {
    const v = value as any;
    campos[key] = {
      valor: v?.valor ?? null,
      status: v?.status ?? 'vazio',
      confianca: v?.confianca ?? null,
      sugestao_modelo: v?.sugestao_modelo ?? null,
      fonte: v?.fonte ?? null,
      motivo_incerteza: v?.motivo_incerteza ?? null,
    };
  }
  return {
    obra_id: raw?.obra_id ?? null,
    campos,
    campos_preenchidos: Array.isArray(raw?.campos_preenchidos) ? raw.campos_preenchidos : [],
    campos_vazios: Array.isArray(raw?.campos_vazios) ? raw.campos_vazios : [],
    campos_incertos: Array.isArray(raw?.campos_incertos) ? raw.campos_incertos : [],
    sugestoes_catalogador: raw?.sugestoes_catalogador ?? {},
    fontes_consultadas: Array.isArray(raw?.fontes_consultadas) ? raw.fontes_consultadas : [],
    isni_datas: raw?.isni_datas ?? null,
    status_catalogacao: raw?.status_catalogacao ?? 'rascunho',
  };
}

export function adaptRoteiro(raw: any): Roteiro {
  return {
    id: raw?.id ?? '',
    slug_autor: raw?.slug_autor ?? '',
    slug_obra: raw?.slug_obra ?? '',
    titulo: raw?.titulo ?? '',
    status: raw?.status ?? 'rascunho',
    capitulos: Array.isArray(raw?.capitulos) ? raw.capitulos.map(adaptCapitulo) : [],
    unidades: raw?.unidades ?? 0,
    unidades_pendentes: raw?.unidades_pendentes ?? 0,
    atualizado_em: raw?.atualizado_em ?? '',
  };
}

function adaptCapitulo(raw: any): Capitulo {
  return {
    id: raw?.id ?? '',
    numero: raw?.numero ?? 0,
    titulo: raw?.titulo ?? '',
    meta_yaml_path: raw?.meta_yaml_path ?? '',
    status: raw?.status ?? 'rascunho',
    unidades: Array.isArray(raw?.unidades) ? raw.unidades.map(adaptUnidadeResumo) : [],
    roteiro_id: raw?.roteiro_id ?? '',
  };
}

function adaptUnidadeResumo(raw: any): UnidadeResumo { // eslint-disable-line @typescript-eslint/no-unused-vars
  // minimal; imported type may be unused at runtime but kept for type safety
  return {
    id: raw?.id ?? '',
    numero_ordem: raw?.numero_ordem ?? 0,
    tese: raw?.tese ?? '',
    gerado_disponivel: raw?.gerado_disponivel ?? false,
    tamanho_esperado: raw?.tamanho_esperado ?? 0,
  };
}

export function adaptUnidadeDetalhe(raw: any): UnidadeDetalhe {
  return {
    roteiro_id: raw?.roteiro_id ?? '',
    capitulo_id: raw?.capitulo_id ?? '',
    unidade_id: raw?.unidade_id ?? '',
    frontmatter: adaptFrontmatter(raw?.frontmatter),
    instrucao: raw?.instrucao ?? '',
    corpo: raw?.corpo ?? '',
    gerado_disponivel: raw?.gerado_disponivel ?? false,
    conteudo_gerado: raw?.conteudo_gerado ?? null,
    versao_gerado: raw?.versao_gerado ?? null,
    caminho_arquivo: raw?.caminho_arquivo ?? '',
    caminho_gerado: raw?.caminho_gerado ?? null,
  };
}

function adaptFrontmatter(raw: any): UnidadeFrontmatter { // eslint-disable-line
  return {
    id: raw?.id ?? '',
    tese: raw?.tese ?? '',
    rag_query: raw?.rag_query ?? '',
    temas_busca: Array.isArray(raw?.temas_busca) ? raw.temas_busca : [],
    fontes_prioritarias: Array.isArray(raw?.fontes_prioritarias) ? raw.fontes_prioritarias.map((f: any) => ({ autor: f?.autor ?? '', obra_contem: f?.obra_contem ?? '' })) : [],
    evidencias_obrigatorias: Array.isArray(raw?.evidencias_obrigatorias) ? raw.evidencias_obrigatorias : [],
    desenvolvimentos_obrigatorios: Array.isArray(raw?.desenvolvimentos_obrigatorios) ? raw.desenvolvimentos_obrigatorios : [],
    escopo_excluido: Array.isArray(raw?.escopo_excluido) ? raw.escopo_excluido : [],
    tamanho_esperado: raw?.tamanho_esperado ?? 0,
  };
}

export function adaptProximaUnidadePendente(raw: any): ProximaUnidadePendente {
  return {
    roteiro_id: raw?.roteiro_id ?? '',
    unidade_pendente: raw?.unidade_pendente ? adaptUnidadeDetalhe(raw.unidade_pendente) : null,
    mensagem: raw?.mensagem ?? null,
  };
}

export function adaptModelosDisponiveis(raw: any): ModelosDisponiveis {
  return {
    default: raw?.default ?? '',
    options: Array.isArray(raw?.options) ? raw.options : [],
  };
}

export function adaptModeloDisponivel(valor: string, isDefault: boolean): ModeloDisponivel {
  return { valor, label: valor, ehDefault: isDefault };
}

// Extract friendly error message from an unknown error
export function extractErrorMessage(error: unknown): string {
  if (error instanceof Error) return error.message;
  return String(error ?? 'Erro desconhecido.');
}
