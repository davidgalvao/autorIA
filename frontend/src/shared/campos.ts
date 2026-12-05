// Shared constants: labels and placeholders for catalog metadata fields.

export const CAMPO_LABELS: Record<string, string> = {
  autor: 'Autor',
  obra: 'Obra (título)',
  ano: 'Ano',
  isbn: 'ISBN',
  isni: 'ISNI',
  area_conhecimento: 'Área do conhecimento',
  tema: 'Tema',
  posicao: 'Posição',
  regiao: 'Região',
  resumo: 'Resumo',
};

export const CAMPO_PLACEHOLDERS: Record<string, string> = {
  autor: 'Nome do autor',
  obra: 'Título da obra',
  ano: 'AAAA',
  isbn: '978-...',
  isni: '0000 0000 ...',
  area_conhecimento: 'Ex: História',
  tema: 'Ex: Revolução Industrial',
  posicao: 'a_favor | contra | neutro',
  regiao: 'Ex: Brasil',
  resumo: 'Resumo da obra',
};
