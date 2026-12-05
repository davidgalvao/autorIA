// Zustand store: Estudio state
// Writing session state: current text, modelo, status, SSE streaming, quality gate, diff.
// Optional sessionStorage persistence for "continue where you left off".

import { create } from 'zustand';
import type { QualityGateResultado, SessaoEscrita, ModeloDisponivel } from '@/domain';

interface EstudioState {
  // Session
  sessao: SessaoEscrita | null;
  textoCorrente: string;
  textoGerado: string | null;
  modeloSelecionado: string | null;
  modelos: ModeloDisponivel[];
  status: 'aguardando' | 'gerando' | 'revisando' | 'aprovado' | 'descartado';
  qualityGate: QualityGateResultado | null;
  diff: { antes: string | null; depois: string | null };
  sugestao: string | null;
  loading: boolean;
  error: string | null;

  // Actions
  setSessao: (sessao: SessaoEscrita | null) => void;
  setTextoCorrente: (texto: string) => void;
  setTextoGerado: (texto: string | null) => void;
  appendTextoGerado: (delta: string) => void;
  setModeloSelecionado: (modelo: string | null) => void;
  setModelos: (modelos: ModeloDisponivel[]) => void;
  setStatus: (status: EstudioState['status']) => void;
  setQualityGate: (qg: QualityGateResultado | null) => void;
  setDiff: (antes: string | null, depois: string | null) => void;
  setSugestao: (sugestao: string | null) => void;
  setLoading: (loading: boolean) => void;
  setError: (error: string | null) => void;
  resetStreaming: () => void;
  aceitarRevisao: () => void;
  descartarRevisao: () => void;
  reset: () => void;
}

export const useEstudioStore = create<EstudioState>((set) => ({
  sessao: null,
  textoCorrente: '',
  textoGerado: null,
  modeloSelecionado: null,
  modelos: [],
  status: 'aguardando',
  qualityGate: null,
  diff: { antes: null, depois: null },
  sugestao: null,
  loading: false,
  error: null,

  setSessao: (sessao) => set({ sessao }),
  setTextoCorrente: (textoCorrente) => set({ textoCorrente }),
  setTextoGerado: (textoGerado) => set({ textoGerado }),
  appendTextoGerado: (delta) => set((state) => ({ textoGerado: (state.textoGerado ?? '') + delta })),
  setModeloSelecionado: (modeloSelecionado) => set({ modeloSelecionado }),
  setModelos: (modelos) => set({ modelos }),
  setStatus: (status) => set({ status }),
  setQualityGate: (qualityGate) => set({ qualityGate }),
  setDiff: (antes, depois) => set({ diff: { antes, depois } }),
  setSugestao: (sugestao) => set({ sugestao }),
  setLoading: (loading) => set({ loading }),
  setError: (error) => set({ error }),
  resetStreaming: () => set({ textoGerado: null, qualityGate: null, sugestao: null, status: 'aguardando', diff: { antes: null, depois: null } }),
  aceitarRevisao: () => set((state) => ({ textoCorrente: state.diff.depois ?? state.textoCorrente, status: 'aprovado', sugestao: null })),
  descartarRevisao: () => set((state) => ({ textoCorrente: state.diff.antes ?? state.textoCorrente, status: 'descartado', sugestao: null })),
  reset: () => set({
    sessao: null,
    textoCorrente: '',
    textoGerado: null,
    modeloSelecionado: null,
    status: 'aguardando',
    qualityGate: null,
    diff: { antes: null, depois: null },
    sugestao: null,
    error: null,
  }),
}));
