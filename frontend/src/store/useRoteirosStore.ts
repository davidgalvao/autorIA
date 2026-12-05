// Zustand store: Roteiros state
// Roteiro list, current roteiro detail, units.

import { create } from 'zustand';
import type { Roteiro, UnidadeDetalhe, Capitulo } from '@/domain';

interface RoteirosState {
  roteiros: Roteiro[];
  total: number;
  loading: boolean;
  error: string | null;
  currentRoteiro: Roteiro | null;
  currentUnidade: UnidadeDetalhe | null;

  setRoteiros: (roteiros: Roteiro[], total: number) => void;
  setLoading: (loading: boolean) => void;
  setError: (error: string | null) => void;
  setCurrentRoteiro: (roteiro: Roteiro | null) => void;
  setCurrentUnidade: (unidade: UnidadeDetalhe | null) => void;
  addRoteiro: (roteiro: Roteiro) => void;
  addCapitulo: (roteiroId: string, capitulo: Capitulo) => void;
  reset: () => void;
}

export const useRoteirosStore = create<RoteirosState>((set) => ({
  roteiros: [],
  total: 0,
  loading: false,
  error: null,
  currentRoteiro: null,
  currentUnidade: null,

  setRoteiros: (roteiros, total) => set({ roteiros, total }),
  setLoading: (loading) => set({ loading }),
  setError: (error) => set({ error }),
  setCurrentRoteiro: (currentRoteiro) => set({ currentRoteiro }),
  setCurrentUnidade: (currentUnidade) => set({ currentUnidade }),
  addRoteiro: (roteiro) => set((state) => ({ roteiros: [...state.roteiros, roteiro], total: state.total + 1 })),
  addCapitulo: (roteiroId, capitulo) => set((state) => ({
    roteiros: state.roteiros.map((r) =>
      r.id === roteiroId ? { ...r, capitulos: [...r.capitulos, capitulo] } : r
    ),
  })),
  reset: () => set({ roteiros: [], total: 0, currentRoteiro: null, currentUnidade: null }),
}));
