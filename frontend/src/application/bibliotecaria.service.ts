// Application service: Bibliotecaria API calls
// Wraps typed HTTP client; returns domain DTOs.

import { httpGet, httpPost } from '@/infrastructure/http.client';
import type { MetadadosCatalogo, Obra } from '@/domain';

export const bibliotecariaService = {
  // E1 - Analisar PDF (multipart/form-data)
  async analisarPdf(file: File, isbn?: string, isni?: string): Promise<{ obra_id: string; rascunho: MetadadosCatalogo; campos_preenchidos: string[]; campos_vazios: string[]; campos_incertos: string[]; sugestoes_catalogador: Record<string, string>; fontes_consultadas: Array<{ provedor: string; consulta: string; status: string }>; isni_datas: { nascimento: number | null; morte: number | null } | null; status_catalogacao: string }> {
    const formData = new FormData();
    formData.append('file', file);
    if (isbn) formData.append('isbn', isbn);
    if (isni) formData.append('isni', isni);
    return httpPost('/api/bibliotecaria/analisar-pdf', formData);
  },

  // E2 - Catalogar obra (multipart/form-data with arquivo + metadados JSON)
  async catalogar(arquivo: File, metadados: Obra): Promise<{ obra_id: string; slug_autor: string; slug_obra: string; chunks_indexados: number; status: string; caminho_pdf: string; caminho_metadados: string }> {
    const formData = new FormData();
    formData.append('arquivo', arquivo);
    formData.append('metadados', JSON.stringify(metadados));
    return httpPost('/api/bibliotecaria/catalogar', formData);
  },

  // E3 - Listar obras
  async listarObras(): Promise<{ obras: Obra[]; total: number }> {
    return httpGet('/api/bibliotecaria/obras');
  },

  // E4 - Reindexar acervo
  async reindexar(limpar_colecao?: boolean): Promise<{ colecao: string; obras_encontradas_no_disco: number; obras_processadas: number; chunks_indexados: number; pontos_na_colecao: number; erros: string[] }> {
    return httpPost('/api/bibliotecaria/reindexar', { limpar_colecao });
  },
};
