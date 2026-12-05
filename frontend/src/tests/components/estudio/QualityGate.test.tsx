// Component tests: Estudio — QualityGate (VIT-08)
// APROVADO exibe botão de salvar; REPROVADO exibe pendências, sem botão de salvar.

import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { QualityGate } from '@/entrypoints/components/estudio/QualityGate';
import type { QualityGateResultado } from '@/domain';

describe('QualityGate (VIT-08)', () => {
  const aprovado: QualityGateResultado = { status: 'APROVADO', pendencias: [], alertas: [] };
  const reprovado: QualityGateResultado = {
    status: 'REPROVADO',
    pendencias: ['Evidência obrigatória não coberta: fonte X'],
    alertas: ['Alerta de cobertura'],
  };

  it('APROVADO exibe botão Salvar como .gerado.md', () => {
    render(<QualityGate resultado={aprovado} onSalvar={vi.fn()} />);
    expect(screen.getByText('QUALITY GATE: APROVADO')).toBeInTheDocument();
    expect(screen.getByText('Salvar como .gerado.md')).toBeInTheDocument();
  });

  it('REPROVADO exibe pendências e não exibe botão de salvar', () => {
    render(<QualityGate resultado={reprovado} onSalvar={vi.fn()} />);
    expect(screen.getByText('QUALITY GATE: REPROVADO')).toBeInTheDocument();
    expect(screen.getByText('Evidência obrigatória não coberta: fonte X')).toBeInTheDocument();
    expect(screen.queryByText('Salvar como .gerado.md')).not.toBeInTheDocument();
  });
});
