// Integration tests: Estudio — RevisaoCirurgica (VIT-09, VIT-11, VIT-12)
// Mocka SseClient.revisao: sugestao (deltas) → concluido {texto_antes, texto_depois}.
// Afirma sugestão exibida, Diff Antes/Depois, Aceitar substitui texto, Descartar mantém.

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, waitFor, act } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { RevisaoCirurgica } from '@/entrypoints/components/estudio/RevisaoCirurgica';
import { SseClient } from '@/infrastructure/sse.client';
import type { SseSugestao, SseConcluidoRevisao } from '@/domain/sse';

vi.mock('@/infrastructure/sse.client', () => ({
  SseClient: {
    revisao: vi.fn(),
  },
}));

const mockRevisao = vi.mocked(SseClient.revisao);

const TEXTO_ATUAL = 'Este é o texto corrente da unidade para revisão cirúrgica.';
const TEXTO_DEPOIS = 'Este é o texto revisado da unidade.';

let handlerSugestao: ((s: SseSugestao) => void) | null = null;
let handlerConcluido: ((c: SseConcluidoRevisao) => void) | null = null;

beforeEach(() => {
  vi.resetAllMocks();
  handlerSugestao = null;
  handlerConcluido = null;

  mockRevisao.mockReturnValue({
    client: {} as any,
    onSugestao: (h: (s: SseSugestao) => void) => {
      handlerSugestao = h;
      return () => {};
    },
    onConcluido: (h: (c: SseConcluidoRevisao) => void) => {
      handlerConcluido = h;
      return () => {};
    },
    onErro: vi.fn(),
    start: () => {},
  } as any);
});

afterEach(() => {
  vi.restoreAllMocks();
});

describe('RevisaoCirurgica (VIT-09, VIT-11, VIT-12)', () => {
  it('VIT-09: seleciona trecho + comando → exibe sugestão SSE e Diff Antes/Depois', () => {
    const onTextoAtualizado = vi.fn();

    render(
      <MemoryRouter initialEntries={['/roteiros/r1/estudio/u1']}>
        <RevisaoCirurgica
          roteiroId="r1"
          unidadeId="u1"
          textoAtual={TEXTO_ATUAL}
          modeloSelecionado="meta/llama-3.3-70b-instruct"
          onTextoAtualizado={onTextoAtualizado}
        />
      </MemoryRouter>
    );

    // Preenche trecho e comando
    fireEvent.change(screen.getByLabelText(/Trecho selecionado/i), {
      target: { value: 'trecho selecionado' },
    });
    const botaoRevisar = screen.getByRole('button', { name: /revisar trecho/i });
    fireEvent.click(botaoRevisar);

    // Simula sugestão SSE crescendo (embrulhado em act para atualizações de estado)
    act(() => {
      handlerSugestao?.({ delta: 'sugestão ' });
      handlerSugestao?.({ delta: 'do modelo' });
      // Concluido com antes/depois
      handlerConcluido?.({ texto_antes: TEXTO_ATUAL, texto_depois: TEXTO_DEPOIS });
    });

    // Sugestão exibida e Diff renderizado
    expect(screen.getByText('sugestão do modelo')).toBeInTheDocument();
    expect(screen.getByText('Antes')).toBeInTheDocument();
    expect(screen.getByText('Depois')).toBeInTheDocument();
    expect(screen.getByText(TEXTO_ATUAL)).toBeInTheDocument();
    expect(screen.getByText(TEXTO_DEPOIS)).toBeInTheDocument();
  });

  it('VIT-11: Aceitar substitui o texto corrente por texto_depois', () => {
    const onTextoAtualizado = vi.fn();

    render(
      <MemoryRouter initialEntries={['/roteiros/r1/estudio/u1']}>
        <RevisaoCirurgica
          roteiroId="r1"
          unidadeId="u1"
          textoAtual={TEXTO_ATUAL}
          modeloSelecionado="meta/llama-3.3-70b-instruct"
          onTextoAtualizado={onTextoAtualizado}
        />
      </MemoryRouter>
    );

    fireEvent.click(screen.getByRole('button', { name: /revisar trecho/i }));

    act(() => {
      handlerConcluido?.({ texto_antes: TEXTO_ATUAL, texto_depois: TEXTO_DEPOIS });
    });

    // Clica em Aceitar
    fireEvent.click(screen.getByRole('button', { name: /aceitar/i }));
    expect(onTextoAtualizado).toHaveBeenCalledWith(TEXTO_DEPOIS);
  });

  it('VIT-12: Descartar mantém o texto anterior (onTextoAtualizado não chamado)', () => {
    const onTextoAtualizado = vi.fn();

    render(
      <MemoryRouter initialEntries={['/roteiros/r1/estudio/u1']}>
        <RevisaoCirurgica
          roteiroId="r1"
          unidadeId="u1"
          textoAtual={TEXTO_ATUAL}
          modeloSelecionado="meta/llama-3.3-70b-instruct"
          onTextoAtualizado={onTextoAtualizado}
        />
      </MemoryRouter>
    );

    fireEvent.click(screen.getByRole('button', { name: /revisar trecho/i }));

    act(() => {
      handlerConcluido?.({ texto_antes: TEXTO_ATUAL, texto_depois: TEXTO_DEPOIS });
    });

    fireEvent.click(screen.getByRole('button', { name: /descartar/i }));
    expect(onTextoAtualizado).not.toHaveBeenCalled();
  });
});
