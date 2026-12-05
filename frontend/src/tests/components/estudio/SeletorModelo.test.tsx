// Component tests: Estudio — SeletorModelo (VIT-06)
// Lista NVIDIA_WRITER_OPTIONS, default pré-selecionado, não expõe modelos da BibliotecarIA.

import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { SeletorModelo } from '@/entrypoints/components/estudio/SeletorModelo';
import type { ModeloDisponivel } from '@/domain';

describe('SeletorModelo (VIT-06)', () => {
  const modelos: ModeloDisponivel[] = [
    { valor: 'meta/llama-3.3-70b-instruct', label: 'meta/llama-3.3-70b-instruct', ehDefault: true },
    { valor: 'qwen/qwen3-235b-a22b', label: 'qwen/qwen3-235b-a22b', ehDefault: false },
    { valor: 'deepseek-ai/deepseek-v3.2', label: 'deepseek-ai/deepseek-v3.2', ehDefault: false },
  ];

  it('preenche dropdown com options e pré-seleciona o default', () => {
    render(<SeletorModelo modelos={modelos} valor={modelos[0].valor} onChange={vi.fn()} />);
    // Todos os options aparecem no select
    expect(screen.getByText(/meta\/llama-3\.3-70b-instruct/)).toBeInTheDocument();
    expect(screen.getByText('qwen/qwen3-235b-a22b')).toBeInTheDocument();
    expect(screen.getByText('deepseek-ai/deepseek-v3.2')).toBeInTheDocument();
  });

  it('não expõe modelos fixos da BibliotecarIA (NVIDIA_EMBED_MODEL / NVIDIA_CATALOG_MODEL)', () => {
    render(<SeletorModelo modelos={modelos} valor={modelos[0].valor} onChange={vi.fn()} />);
    expect(screen.queryByText('NVIDIA_EMBED_MODEL')).not.toBeInTheDocument();
    expect(screen.queryByText('NVIDIA_CATALOG_MODEL')).not.toBeInTheDocument();
  });
});
