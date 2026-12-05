// Zustand store: Bibliotecaria state
// Local catalog draft state, persisted only in memory (session).

import { create } from 'zustand';
import type { MetadadosCatalogo, CampoCatalogo, Obra } from '@/domain';

interface BibliotecariaState {
  // Draft catalog state
  draft: MetadadosCatalogo | null;
  loading: boolean;
  error: string | null;
  // Works list
  obras: Obra[];
  total: number;
  obrasLoading: boolean;
  // Reindex stats
  reindexStats: any | null;
  reindexLoading: boolean;

  // Actions
  setDraft: (draft: MetadadosCatalogo | null) => void;
  updateCampo: (campo: string, valor: string | number | null, status: CampoCatalogo['status']) => void;
  setObras: (obras: Obra[], total: number) => void;
  setObrasLoading: (loading: boolean) => void;
  setReindexStats: (stats: any | null) => void;
  setReindexLoading: (loading: boolean) => void;
  setLoading: (loading: boolean) => void;
  setError: (error: string | null) => void;
  reset: () => void;
}

export const useBibliotecariaStore = create<BibliotecariaState>((set) => ({
  draft: null,
  loading: false,
  error: null,
  obras: [],
  total: 0,
  obrasLoading: false,
  reindexStats: null,
  reindexLoading: false,

  setDraft: (draft) => set({ draft }),
  updateCampo: (campo, valor, status) =>
    set((state) => ({
      draft: state.draft
        ? {
            ...state.draft,
            campos: {
              ...state.draft.campos,
              [campo]: {
                ...(state.draft.campos[campo] ?? { valor: null, status: 'vazio', confianca: null, sugestao_modelo: null, fonte: null, motivo_incerteza: null }),
                valor,
                status,
              },
            },
            campos_preenchidos: status === 'preenchido' && !state.draft.campos_preenchidos.includes(campo)
              ? [...state.draft.campos_preenchidos, campo]
              : state.draft.campos_preenchidos.filter((c) => c !== campo),
            campos_vazios: status === 'vazio' && !state.draft.campos_vazios.includes(campo)
              ? [...state.draft.campos_vazios, campo]
              : state.draft.campos_vazios.filter((c) => c !== campo),
            campos_incertos: status === 'incerto' && !state.draft.campos_incertos.includes(campo)
              ? [...state.draft.campos_incertos, campo]
              : state.draft.campos_incertos.filter((c) => c !== campo),
          }
        : null,
    })),
  setObras: (obras, total) => set({ obras, total }),
  setObrasLoading: (obrasLoading) => set({ obrasLoading }),
  setReindexStats: (reindexStats) => set({ reindexStats }),
  setReindexLoading: (reindexLoading) => set({ reindexLoading }),
  setLoading: (loading) => set({ loading }),
  setError: (error) => set({ error }),
  reset: () => set({ draft: null, error: null, reindexStats: null }),
}));
