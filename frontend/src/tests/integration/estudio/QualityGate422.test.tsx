// Integration tests: QualityGate / erro 422 (VIT-15)
// Geração reprovada: exibe lista de pendências; texto não salvo como .gerado.md.

import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { QualityGate } from '@/entrypoints/components/estudio/QualityGate';
import type { QualityGateResultado } from '@/domain';

describe('QualityGate / erro 422 (VIT-15)', () => {
  const reprovado422: QualityGateResultado = {
    status: 'REPROVADO',
    pendencias: [
      'Evidência obrigatória não coberta: fonte X',
      'Desenvolvimento obrigatório ausente: trecho Y',
    ],
    alertas: ['Cobertura de evidências abaixo do mínimo'],
  };

  it('exibe lista de pendências e não exibe/salva como .gerado.md', () => {
    const onSalvar = vi.fn();
    render(<QualityGate resultado={reprovado422} onSalvar={onSalvar} />);

    expect(screen.getByText('QUALITY GATE: REPROVADO')).toBeInTheDocument();
    expect(screen.getByText('Evidência obrigatória não coberta: fonte X')).toBeInTheDocument();
    expect(screen.getByText('Desenvolvimento obrigatório ausente: trecho Y')).toBeInTheDocument();
    // pendências listadas
    expect(screen.getByText('Cobertura de evidências abaixo do mínimo')).toBeInTheDocument();
    // sem botão de salvar
    expect(screen.queryByText('Salvar como .gerado.md')).not.toBeInTheDocument();
    // onSalvar não foi chamado (texto não salvo)
    expect(onSalvar).not.toHaveBeenCalled();
  });
});
