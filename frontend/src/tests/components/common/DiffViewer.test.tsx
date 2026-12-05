// Component tests: Estudio — DiffViewer (VIT-10)
// Duas colunas (Antes / Depois) com conteúdo exato dos dados de entrada.

import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { DiffViewer } from '@/entrypoints/components/common/DiffViewer';

describe('DiffViewer (VIT-10)', () => {
  const antes = 'Texto original antes da revisão.';
  const depois = 'Texto revisado após a sugestão.';

  it('renderiza colunas Antes e Depois com conteúdo exato', () => {
    render(<DiffViewer antes={antes} depois={depois} />);
    expect(screen.getByText('Antes')).toBeInTheDocument();
    expect(screen.getByText('Depois')).toBeInTheDocument();
    expect(screen.getByText(antes)).toBeInTheDocument();
    expect(screen.getByText(depois)).toBeInTheDocument();
  });
});
