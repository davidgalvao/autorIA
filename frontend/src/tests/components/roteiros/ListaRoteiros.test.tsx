// Component tests: Roteiros — ListaRoteiros (VIT-04)
// Cards renderizados com id, titulo, status, capitulos, unidades, unidades_pendentes.

import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { ListaRoteiros } from '@/entrypoints/components/roteiros/ListaRoteiros';

describe('ListaRoteiros (VIT-04)', () => {
  const roteiros = [
    {
      id: 'roteiro-1',
      slug_autor: 'machado',
      slug_obra: 'dom-casmurro',
      titulo: 'Dom Casmurro',
      status: 'em_escrita' as const,
      capitulos: [{ id: 'c1', numero: 1, titulo: 'Capítulo 1', meta_yaml_path: '', status: 'rascunho', unidades: [], roteiro_id: 'roteiro-1' }],
      unidades: 5,
      unidades_pendentes: 2,
      atualizado_em: '2024-01-01',
    },
    {
      id: 'roteiro-2',
      slug_autor: 'clarice',
      slug_obra: 'a-hora-da-estrela',
      titulo: 'A Hora da Estrela',
      status: 'rascunho' as const,
      capitulos: [],
      unidades: 0,
      unidades_pendentes: 0,
      atualizado_em: '2024-01-02',
    },
  ];

  it('renderiza todos os roteiros mockados com os campos esperados', () => {
    render(
      <MemoryRouter initialEntries={['/roteiros']}>
        <ListaRoteiros roteiros={roteiros} total={2} />
      </MemoryRouter>
    );
    expect(screen.getByText('Dom Casmurro')).toBeInTheDocument();
    expect(screen.getByText('A Hora da Estrela')).toBeInTheDocument();
    expect(screen.getByText('em_escrita')).toBeInTheDocument();
    expect(screen.getByText('rascunho')).toBeInTheDocument();
    expect(screen.getByText('5')).toBeInTheDocument();
    expect(screen.getByText('2')).toBeInTheDocument();
    expect(screen.getByText('2 roteiro(s)')).toBeInTheDocument();
  });
});
