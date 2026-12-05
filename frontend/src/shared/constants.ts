// Shared constants: API base URL, routes, domain enums.

/// <reference types="vite/client" />

export const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000').replace(/\/$/, '');

export const ROUTES = {
  HOME: '/',
  BIBLIOTECARIA: '/bibliotecaria',
  BIBLIOTECARIA_OBRAS: '/bibliotecaria/obras',
  ROTEIROS: '/roteiros',
  ROTEIRO_DETALHE: (id: string) => `/roteiros/${id}`,
  ESTUDIO: (roteiroId: string, unidadeId: string) => `/roteiros/${roteiroId}/estudio/${unidadeId}`,
  ESTUDIO_CORRENTE: (roteiroId: string) => `/roteiros/${roteiroId}/estudio/corrente`,
  NOT_FOUND: '*',
} as const;

export const POSICAO_OPCOES: { valor: string; label: string }[] = [
  { valor: 'a_favor', label: 'A favor' },
  { valor: 'contra', label: 'Contra' },
  { valor: 'neutro', label: 'Neutro' },
];

export const STATUS_CATALOGO_LABELS: Record<string, string> = {
  rascunho: 'Rascunho',
  validado: 'Validado',
  indexado: 'Indexado',
  erro: 'Erro',
};

export const STATUS_ROTEIRO_LABELS: Record<string, string> = {
  rascunho: 'Rascunho',
  em_escrita: 'Em escrita',
  pausado: 'Pausado',
  concluido: 'Concluído',
};

export const COMANDOS_REVISAO: { valor: string; label: string }[] = [
  { valor: 'Aprofundar', label: 'Aprofundar' },
  { valor: 'Reescrever', label: 'Reescrever' },
  { valor: 'Enxugar', label: 'Enxugar' },
  { valor: 'Checar Anacronismos', label: 'Checar Anacronismos' },
];
