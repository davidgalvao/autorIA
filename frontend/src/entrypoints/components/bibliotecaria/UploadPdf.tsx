// Bibliotecaria component: UploadPdf
// PDF upload + optional ISBN/ISNI -> calls analisar-pdf -> shows draft metadata.

import { useState } from 'react';
import { Botao } from '@/entrypoints/components/common/Botao';
import { Alert } from '@/entrypoints/components/common/Alert';
import { Loading } from '@/entrypoints/components/common/Loading';
import { bibliotecariaService } from '@/application/bibliotecaria.service';
import type { MetadadosCatalogo } from '@/domain';
import { extractErrorMessage } from '@/infrastructure/adapters/dto.adapters';

interface UploadPdfProps {
  onAnaliseConcluida: (rascunho: MetadadosCatalogo) => void;
}

export function UploadPdf({ onAnaliseConcluida }: UploadPdfProps) {
  const [file, setFile] = useState<File | null>(null);
  const [isbn, setIsbn] = useState('');
  const [isni, setIsni] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;
    setLoading(true);
    setError(null);
    try {
      const resultado = await bibliotecariaService.analisarPdf(file, isbn || undefined, isni || undefined);
      onAnaliseConcluida(resultado.rascunho);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div>
        <label className="block text-sm font-medium text-autorIA-neutral-700 mb-2">PDF da obra</label>
        <input
          type="file"
          accept=".pdf"
          data-testid="pdf-file-input"
          onChange={(e) => {
            const f = e.target.files?.[0] ?? null;
            setFile(f);
            setError(null);
          }}
          className="block w-full text-sm text-autorIA-neutral-500 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:font-semibold file:bg-autorIA-accent-50 file:text-autorIA-accent-700 hover:file:bg-autorIA-accent-100 cursor-pointer"
        />
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium text-autorIA-neutral-700 mb-1">ISBN (opcional)</label>
          <input
            type="text"
            value={isbn}
            onChange={(e) => setIsbn(e.target.value)}
            placeholder="Ex: 97885..."
            className="w-full rounded-md border border-autorIA-neutral-300 px-3 py-2 text-base focus:ring-autorIA-accent-500 focus:border-autorIA-accent-500"
          />
        </div>
        <div>
          <label className="block text-sm font-medium text-autorIA-neutral-700 mb-1">ISNI (opcional)</label>
          <input
            type="text"
            value={isni}
            onChange={(e) => setIsni(e.target.value)}
            placeholder="Ex: 0000 0001..."
            className="w-full rounded-md border border-autorIA-neutral-300 px-3 py-2 text-base focus:ring-autorIA-accent-500 focus:border-autorIA-accent-500"
          />
        </div>
      </div>
      {error && <Alert tipo="erro">{error}</Alert>}
      <Botao tipo="submit" variante="primario" carregando={loading} disabled={!file || loading}>
        {loading ? 'Analisando PDF...' : 'Analisar PDF'}
      </Botao>
      {loading && <Loading mensagem="Analisando PDF com o modelo de catálogo..." />}
    </form>
  );
}
