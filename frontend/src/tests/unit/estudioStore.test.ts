// Unit tests: EstudioStore — sem chaves de API NVIDIA expostas (VIT-16).
// Varredura estática dos arquivos-fonte (excluindo testes): zero ocorrências de
// NVIDIA_API_KEY / NVIDIA_BASE_URL no código-fonte do frontend.

import { describe, it, expect } from 'vitest';
import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';

const FRONTEND_SRC = join(__dirname, '..', '..');

function listarArquivosTsx(dir: string): string[] {
  const resultados: string[] = [];
  function percorrer(atual: string) {
    for (const ent of readdirSync(atual, { withFileTypes: true })) {
      const caminho = join(atual, ent.name);
      if (ent.isDirectory()) {
        if (ent.name === 'tests') return; // não escanear arquivos de teste
        percorrer(caminho);
      } else if (/\.(ts|tsx|js)$/.test(ent.name)) resultados.push(caminho);
    }
  }
  percorrer(dir);
  return resultados;
}

describe('EstudioStore — isolamento de chaves NVIDIA (VIT-16)', () => {
  it('não expõe NVIDIA_API_KEY nem NVIDIA_BASE_URL no código-fonte do frontend', () => {
    const arquivos = listarArquivosTsx(FRONTEND_SRC);
    const sensiveis = ['NVIDIA_API_KEY', 'NVIDIA_BASE_URL'];
    let ocorrencias = 0;
    for (const arquivo of arquivos) {
      const conteudo = readFileSync(arquivo, { encoding: 'utf-8' });
      for (const chave of sensiveis) {
        ocorrencias += (conteudo.match(new RegExp(chave, 'g')) ?? []).length;
      }
    }
    expect(ocorrencias).toBe(0);
  });
});
