// Integration tests: Roteiros — BotaoContinuarOndeParou (VIT-13)
// "Continuar de onde parou" navega para unidade sem .gerado.md.
// Mocka roteirosService.proximaUnidadePendente e react-router-dom useNavigate.

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { BotaoContinuarOndeParou } from '@/entrypoints/components/roteiros/BotaoContinuarOndeParou';
import { roteirosService } from '@/application/roteiros.service';

vi.mock('@/application/roteiros.service', () => ({
  roteirosService: {
    proximaUnidadePendente: vi.fn(),
  },
}));

vi.mock('react-router-dom', async (importOriginal) => {
  const actual = await importOriginal<typeof import('react-router-dom')>();
  return {
    ...actual,
    useNavigate: vi.fn(),
  };
});

const mockProximaUnidadePendente = vi.mocked(roteirosService.proximaUnidadePendente);
import { useNavigate } from 'react-router-dom';
const mockUseNavigate = vi.mocked(useNavigate);

const unidadePendente = {
  roteiro_id: 'r1',
  capitulo_id: 'c1',
  unidade_id: 'u-pendente',
  frontmatter: {
    id: 'u-pendente', tese: 'tese', rag_query: 'q', temas_busca: [], fontes_prioritarias: [],
    evidencias_obrigatorias: [], desenvolvimentos_obrigatorios: [], escopo_excluido: [], tamanho_esperado: 1000,
  },
  instrucao: 'escreva',
  corpo: '',
  gerado_disponivel: false,
  conteudo_gerado: null,
  versao_gerado: null,
  caminho_arquivo: '',
  caminho_gerado: null,
};

let navigateFn: ReturnType<typeof vi.fn>;

beforeEach(() => {
  vi.resetAllMocks();
  navigateFn = vi.fn();
  mockUseNavigate.mockReturnValue(navigateFn);
});

afterEach(() => {
  vi.restoreAllMocks();
});

describe('BotaoContinuarOndeParou (VIT-13)', () => {
  it('navega para a unidade retornada (primeira sem .gerado.md)', async () => {
    mockProximaUnidadePendente.mockResolvedValue({
      roteiro_id: 'r1',
      unidade_pendente: unidadePendente,
      mensagem: null,
    });

    render(
      <MemoryRouter initialEntries={['/roteiros/r1']}>
        <BotaoContinuarOndeParou roteiroId="r1" />
      </MemoryRouter>
    );

    fireEvent.click(screen.getByRole('button', { name: /continuar de onde parou/i }));

    await waitFor(() => {
      expect(mockProximaUnidadePendente).toHaveBeenCalledTimes(1);
    });

    expect(navigateFn).toHaveBeenCalledWith('/roteiros/r1/estudio/u-pendente');
  });

  it('null quando não houver unidades pendentes', async () => {
    mockProximaUnidadePendente.mockResolvedValue({
      roteiro_id: 'r1',
      unidade_pendente: null,
      mensagem: 'Todas as unidades já foram geradas.',
    });

    render(
      <MemoryRouter initialEntries={['/roteiros/r1']}>
        <BotaoContinuarOndeParou roteiroId="r1" />
      </MemoryRouter>
    );

    fireEvent.click(screen.getByRole('button', { name: /continuar de onde parou/i }));

    await waitFor(() => {
      expect(screen.getByText(/Não há unidades pendentes/)).toBeInTheDocument();
    });

    expect(navigateFn).not.toHaveBeenCalled();
  });
});
