// Shared validators: mirrors frontmatter validation rules R-UNI-01 a R-UNI-05.
// Frontend-side validation for unidade frontmatter before sending to backend.

export interface ValidacaoFrontmatter {
  valido: boolean;
  erros: string[];
  pendencias: string[];
}

const CAMPOS_OBRIGATORIOS = [
  'id', 'tese', 'rag_query', 'temas_busca', 'fontes_prioritarias',
  'evidencias_obrigatorias', 'desenvolvimentos_obrigatorios', 'escopo_excluido', 'tamanho_esperado',
];

export function validarFrontmatter(frontmatter: Record<string, any>): ValidacaoFrontmatter {
  const erros: string[] = [];
  const pendencias: string[] = [];

  for (const campo of CAMPOS_OBRIGATORIOS) {
    const valor = frontmatter[campo];
    const vazio = valor == null || (Array.isArray(valor) && valor.length === 0) || (typeof valor === 'string' && valor.trim() === '');
    if (vazio) {
      erros.push(`Campo obrigatório ausente ou vazio: ${campo}`);
      pendencias.push(campo);
    }
  }

  // tamanho_esperado deve ser número positivo
  if (frontmatter.tamanho_esperado != null) {
    const n = Number(frontmatter.tamanho_esperado);
    if (!Number.isFinite(n) || n <= 0) {
      erros.push('tamanho_esperado deve ser um número positivo.');
      pendencias.push('tamanho_esperado');
    }
  }

  return {
    valido: erros.length === 0,
    erros,
    pendencias,
  };
}

export function validarObra(obra: { autor?: string; obra?: string }): { valido: boolean; erros: string[] } {
  const erros: string[] = [];
  if (!obra?.autor?.trim()) erros.push('O campo autor é obrigatório.');
  if (!obra?.obra?.trim()) erros.push('O campo obra (título) é obrigatório.');
  return { valido: erros.length === 0, erros };
}
