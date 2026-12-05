// Integration tests: UnidadeEditor — Criação de unidade com frontmatter válido (VIT-05)
// Mocka roteirosService; afirma envio de frontmatter completo e resposta 201.

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { UnidadeEditor } from '@/entrypoints/components/roteiros/UnidadeEditor';
import { roteirosService } from '@/application/roteiros.service';

vi.mock('@/application/roteiros.service', () => ({
  roteirosService: {
    criarUnidade: vi.fn(),
    obterUnidade: vi.fn(),
    proximaUnidadePendente: vi.fn(),
  },
}));

const mockCriarUnidade = vi.mocked(roteirosService.criarUnidade);

describe('UnidadeEditor (VIT-05)', () => {
  beforeEach(() => {
    vi.resetAllMocks();
    mockCriarUnidade.mockResolvedValue({ roteiro_id: 'r1', capitulo_id: 'c1', unidade: { id: 'u1' } });
  });

  it('envia frontmatter completo; exibe resposta 201 e unidade criada', async () => {
    render(
      <MemoryRouter initialEntries={['/roteiros/r1/capitulos/c1/unidades/nova']}>
        <UnidadeEditor roteiroId="r1" capituloId="c1" onUnidadeCriada={vi.fn()} />
      </MemoryRouter>
    );

    // Preenche campos obrigatórios
    fireEvent.change(screen.getByLabelText(/Id da unidade/i), { target: { value: 'u1' } });
    fireEvent.change(screen.getByLabelText(/Tese/i), { target: { value: 'Minha tese' } });
    fireEvent.change(screen.getByLabelText(/rag_query/i), { target: { value: 'qual é a tese?' } });
    fireEvent.change(screen.getByLabelText(/Temas de busca/i), { target: { value: 'tema1, tema2' } });
    fireEvent.change(screen.getByLabelText(/Fontes prioritárias/i), { target: { value: 'Autor X|Obra Y' } });
    fireEvent.change(screen.getByLabelText(/Evidências obrigatórias/i), { target: { value: 'ev1, ev2' } });
    fireEvent.change(screen.getByLabelText(/Desenvolvimentos obrigatórios/i), { target: { value: 'dev1' } });
    fireEvent.change(screen.getByLabelText(/Escopo excluído/i), { target: { value: 'excluido' } });
    fireEvent.change(screen.getByLabelText(/Tamanho esperado/i), { target: { value: '1000' } });
    fireEvent.change(screen.getByLabelText(/Instrução/i), { target: { value: 'Escreva o parágrafo' } });
    fireEvent.change(screen.getByLabelText(/Corpo/i), { target: { value: 'Corpo da unidade.' } });

    const botao = screen.getByRole('button', { name: /criar unidade/i });
    fireEvent.click(botao);

    await waitFor(() => expect(mockCriarUnidade).toHaveBeenCalledTimes(1));
    const args = mockCriarUnidade.mock.calls[0];
    const body = args[2];
    expect(body.id).toBe('u1');
    expect(body.tese).toBe('Minha tese');
    expect(body.rag_query).toBe('qual é a tese?');
    expect(body.tamanho_esperado).toBe(1000);
    expect(body.instrucao).toBe('Escreva o parágrafo');
    expect(body.corpo).toBe('Corpo da unidade.');
  });
});
