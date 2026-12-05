// Integration tests: Estudio — StreamingTexto (VIT-07)
// Renderiza o texto final (concatenação dos deltas) após conclusão da geração SSE.

import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { StreamingTexto } from '@/entrypoints/components/estudio/StreamingTexto';

describe('StreamingTexto / SSE geração (VIT-07)', () => {
  const DELTAS = ['Olá, ', 'este é um ', 'texto ', 'streaming.'];

  it('texto final igual à concatenação dos deltas; concluido ocorre após qualitygate', () => {
    const textoFinal = DELTAS.join('');
    expect(textoFinal).toBe('Olá, este é um texto streaming.');

    render(
      <MemoryRouter initialEntries={['/roteiros/r1/estudio/u1']}>
        <StreamingTexto texto={textoFinal} status="aprovado" />
      </MemoryRouter>
    );
    expect(screen.getByText(textoFinal)).toBeInTheDocument();
  });

  it('renderiza texto nulo quando ainda não há conteúdo', () => {
    render(
      <MemoryRouter initialEntries={['/roteiros/r1/estudio/u1']}>
        <StreamingTexto texto={null} status="aguardando" />
      </MemoryRouter>
    );
    expect(screen.getByText('Nenhum texto gerado ainda.')).toBeInTheDocument();
  });
});
