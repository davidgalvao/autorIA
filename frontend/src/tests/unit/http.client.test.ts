// Unit tests: http.client — mapeamento de erros HTTP (VIT-14).
// Mocka fetch global; afirma AppError com mensagem pt-BR para 502 e 422.

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { httpRequest } from '@/infrastructure/http.client';
import { AppError } from '@/domain/error';

beforeEach(() => {
  vi.restoreAllMocks();
  globalThis.fetch = vi.fn() as any;
});

describe('http.client — erro 502 (VIT-14)', () => {
  it('mapeia resposta 502 para AppError com mensagem amigável pt-BR', async () => {
    const mockedFetch = vi.mocked(globalThis.fetch);
    mockedFetch.mockResolvedValue(
      new Response(JSON.stringify({ mensagem: 'NIM indisponível', codigo: 502 }), {
        status: 502,
        headers: { 'Content-Type': 'application/json' },
      })
    );

    await expect(httpRequest('/api/estudio/gerar-unidade', { method: 'POST' })).rejects.toThrow(
      'Serviço de IA temporariamente indisponível. Tente novamente em instantes.'
    );
  });

  it('lança AppError com código 502 e detalhe', async () => {
    const mockedFetch = vi.mocked(globalThis.fetch);
    mockedFetch.mockResolvedValue(
      new Response(JSON.stringify({ mensagem: 'NIM fora do ar', codigo: 502, detalhe: 'timeout' }), {
        status: 502,
        headers: { 'Content-Type': 'application/json' },
      })
    );

    try {
      await httpRequest('/api/estudio/gerar-unidade', { method: 'POST' });
      throw new Error('não deveria chegar aqui');
    } catch (err) {
      expect(err).toBeInstanceOf(AppError);
      const appErr = err as AppError;
      expect(appErr.codigo).toBe(502);
      expect(appErr.detalhe).toBe('timeout');
    }
  });

  it('mapeia resposta 422 com pendências do quality gate', async () => {
    const mockedFetch = vi.mocked(globalThis.fetch);
    mockedFetch.mockResolvedValue(
      new Response(
        JSON.stringify({
          mensagem: 'Os dados informados estão incompletos ou inválidos.',
          pendencias: ['evidencias_obrigatorias', 'desenvolvimentos_obrigatorios'],
        }),
        { status: 422, headers: { 'Content-Type': 'application/json' } }
      )
    );

    try {
      await httpRequest('/api/estudio/gerar-unidade', { method: 'POST' });
      throw new Error('não deveria chegar aqui');
    } catch (err) {
      const appErr = err as AppError;
      expect(appErr.codigo).toBe(422);
      expect(appErr.pendencias).toContain('evidencias_obrigatorias');
      expect(appErr.pendencias).toContain('desenvolvimentos_obrigatorios');
    }
  });
});
