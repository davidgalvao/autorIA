// Application service: Estudio API calls
// Wraps typed HTTP client; SSE for streaming endpoints.

import { httpGet, httpPost } from '@/infrastructure/http.client';
import type { ModelosDisponiveis } from '@/domain';

export const estudioService = {
  // E15 - Listar modelos disponíveis (Estudio only)
  async listarModelos(): Promise<ModelosDisponiveis> {
    return httpGet('/api/estudio/modelos');
  },

  // E13 - Gerar unidade (SSE)
  async gerarUnidade(body: { roteiro_id: string; unidade_id: string; modelo_selecionado: string }): Promise<Response> {
    return httpPost('/api/estudio/gerar-unidade', body, { Accept: 'text/event-stream' }) as Promise<Response>;
  },

  // E14 - Revisar cirúrgico (SSE)
  async revisarCirurgico(body: { roteiro_id: string; unidade_id: string; trecho_selecionado: string; comando: string; modelo_selecionado: string }): Promise<Response> {
    return httpPost('/api/estudio/revisar-cirurgico', body, { Accept: 'text/event-stream' }) as Promise<Response>;
  },
};
