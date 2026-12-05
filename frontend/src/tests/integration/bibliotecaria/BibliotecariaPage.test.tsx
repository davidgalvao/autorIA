// Integration tests: BibliotecariaPage — UploadPdf (VIT-01) and Catalogar redirect (VIT-03)
// Mocka bibliotecariaService; renderiza a página dentro de MemoryRouter.

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import BibliotecariaPage from '@/entrypoints/pages/BibliotecariaPage';
import { bibliotecariaService } from '@/application/bibliotecaria.service';

vi.mock('@/application/bibliotecaria.service', () => ({
  bibliotecariaService: {
    analisarPdf: vi.fn(),
    catalogar: vi.fn(),
    listarObras: vi.fn(),
    reindexar: vi.fn(),
  },
}));

const mockAnalisarPdf = vi.mocked(bibliotecariaService.analisarPdf);
const mockCatalogar = vi.mocked(bibliotecariaService.catalogar);
const mockListarObras = vi.mocked(bibliotecariaService.listarObras);

const MOCK_RASCUNHO = {
  obra_id: null,
  campos: {
    autor: { valor: null, status: 'vazio', confianca: null, sugestao_modelo: null, fonte: null, motivo_incerteza: null },
    obra: { valor: null, status: 'vazio', confianca: null, sugestao_modelo: null, fonte: null, motivo_incerteza: null },
  },
  campos_preenchidos: [],
  campos_vazios: ['autor', 'obra'],
  campos_incertos: [],
  sugestoes_catalogador: {},
  fontes_consultadas: [],
  isni_datas: null,
  status_catalogacao: 'rascunho',
};

const MOCK_CATALOGAR = {
  obra_id: 'obra-1',
  slug_autor: 'machado',
  slug_obra: 'dom-casmurro',
  chunks_indexados: 10,
  status: 'indexado',
  caminho_pdf: '/x.pdf',
  caminho_metadados: '/x.json',
};

function renderPage(path = '/bibliotecaria') {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <BibliotecariaPage />
    </MemoryRouter>
  );
}

function selecionarArquivo(file: File) {
  const input = screen.getByTestId('pdf-file-input');
  Object.defineProperty(input, 'files', { value: [file], writable: false });
  fireEvent.change(input);
}

describe('BibliotecariaPage — UploadPdf (VIT-01)', () => {
  beforeEach(() => {
    vi.resetAllMocks();
    mockAnalisarPdf.mockResolvedValue({
      obra_id: null,
      rascunho: { ...MOCK_RASCUNHO },
      campos_preenchidos: [],
      campos_vazios: ['autor', 'obra'],
      campos_incertos: [],
      sugestoes_catalogador: {},
      fontes_consultadas: [],
      isni_datas: null,
      status_catalogacao: 'rascunho',
    });
    mockListarObras.mockResolvedValue({ obras: [], total: 0 });
  });

  it('chama analisar-pdf com file (multipart) uma vez e renderiza rascunho', async () => {
    renderPage();
    const file = new File(['conteudo pdf'], 'obra.pdf', { type: 'application/pdf' });
    selecionarArquivo(file);

    const botao = screen.getByRole('button', { name: /analisar pdf/i });
    fireEvent.click(botao);

    await waitFor(() => expect(mockAnalisarPdf).toHaveBeenCalledTimes(1));
    const args = mockAnalisarPdf.mock.calls[0];
    expect(args[0]).toBe(file);

    await waitFor(() => expect(screen.getByText('Rascunho de metadados')).toBeInTheDocument());
    expect(screen.getAllByText('Vazio').length).toBeGreaterThanOrEqual(1);
  });
});

describe('BibliotecariaPage — Catalogar e redireciona (VIT-03)', () => {
  beforeEach(() => {
    vi.resetAllMocks();
    mockAnalisarPdf.mockResolvedValue({
      obra_id: null,
      rascunho: {
        ...MOCK_RASCUNHO,
        campos: {
          autor: { ...MOCK_RASCUNHO.campos.autor, valor: 'Machado de Assis', status: 'preenchido' },
          obra: { ...MOCK_RASCUNHO.campos.obra, valor: 'Dom Casmurro', status: 'preenchido' },
        },
        campos_preenchidos: ['autor', 'obra'],
        campos_vazios: [],
      },
      campos_preenchidos: ['autor', 'obra'],
      campos_vazios: [],
    });
    mockCatalogar.mockResolvedValue(MOCK_CATALOGAR);
    mockListarObras.mockResolvedValue({ obras: [], total: 0 });
  });

  it('após sucesso 201, exibe mensagem de sucesso e chama catalogar com metadados', async () => {
    renderPage();
    const file = new File(['conteudo pdf'], 'obra.pdf', { type: 'application/pdf' });
    selecionarArquivo(file);

    const botaoAnalisar = screen.getByRole('button', { name: /analisar pdf/i });
    fireEvent.click(botaoAnalisar);

    await waitFor(() => expect(screen.getByText('Rascunho de metadados')).toBeInTheDocument());

    const catalogarBtn = screen.getByRole('button', { name: /catalogar obra/i });
    expect(catalogarBtn).not.toBeDisabled();
    fireEvent.click(catalogarBtn);

    await waitFor(() => expect(mockCatalogar).toHaveBeenCalledTimes(1));
    const args = mockCatalogar.mock.calls[0];
    const metadados = args[1];
    expect(metadados.obra).toContain('Dom Casmurro');
    expect(metadados.autor).toContain('Machado de Assis');

    // Navega para lista de obras após sucesso
    await waitFor(() => expect(screen.getByText('Acervo de Obras')).toBeInTheDocument());
  });
});
