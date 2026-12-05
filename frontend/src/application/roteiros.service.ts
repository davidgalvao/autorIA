// Application service: Roteiros API calls
// Wraps typed HTTP client; returns domain DTOs.

import { httpGet, httpPost, httpPut } from '@/infrastructure/http.client';
import type { Roteiro, Capitulo, UnidadeDetalhe, ProximaUnidadePendente } from '@/domain';

export const roteirosService = {
  // E5 - Criar roteiro
  async criarRoteiro(body: { id: string; slug_autor: string; slug_obra: string; titulo: string }): Promise<Roteiro> {
    return httpPost('/api/roteiros', body);
  },

  // E6 - Listar roteiros
  async listarRoteiros(): Promise<{ roteiros: Roteiro[]; total: number }> {
    return httpGet('/api/roteiros');
  },

  // E7 - Detalhe do roteiro
  async obterRoteiro(id: string): Promise<Roteiro> {
    return httpGet(`/api/roteiros/${encodeURIComponent(id)}`);
  },

  // E8 - Criar capítulo
  async criarCapitulo(roteiroId: string, body: { id: string; numero: number; titulo: string }): Promise<Capitulo> {
    return httpPost(`/api/roteiros/${encodeURIComponent(roteiroId)}/capitulos`, body);
  },

  // E9 - Criar unidade
  async criarUnidade(roteiroId: string, capituloId: string, body: any): Promise<{ roteiro_id: string; capitulo_id: string; unidade: any }> {
    return httpPost(`/api/roteiros/${encodeURIComponent(roteiroId)}/capitulos/${encodeURIComponent(capituloId)}/unidades`, body);
  },

  // E10 - Detalhe da unidade
  async obterUnidade(roteiroId: string, unidadeId: string): Promise<UnidadeDetalhe> {
    return httpGet(`/api/roteiros/${encodeURIComponent(roteiroId)}/unidades/${encodeURIComponent(unidadeId)}`);
  },

  // E11 - Atualizar unidade
  async atualizarUnidade(roteiroId: string, unidadeId: string, body: any): Promise<{ atualizado_em: string; campos_atualizados: string[] }> {
    return httpPut(`/api/roteiros/${encodeURIComponent(roteiroId)}/unidades/${encodeURIComponent(unidadeId)}`, body);
  },

  // E12 - Próxima unidade pendente
  async proximaUnidadePendente(roteiroId: string): Promise<ProximaUnidadePendente> {
    return httpGet(`/api/roteiros/${encodeURIComponent(roteiroId)}/proxima-unidade-pendente`);
  },
};
