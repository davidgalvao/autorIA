// Bibliotecaria component: BotaoReindexar
// Reindex the whole collection from disk; shows stats.

import { useState } from 'react';
import { Botao } from '@/entrypoints/components/common/Botao';
import { Alert } from '@/entrypoints/components/common/Alert';
import { Loading } from '@/entrypoints/components/common/Loading';
import { bibliotecariaService } from '@/application/bibliotecaria.service';
import { extractErrorMessage } from '@/infrastructure/adapters/dto.adapters';

interface BotaoReindexarProps {
  onStatsConcluido?: (stats: any) => void;
}

export function BotaoReindexar({ onStatsConcluido }: BotaoReindexarProps) {
  const [loading, setLoading] = useState(false);
  const [stats, setStats] = useState<any | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleReindex = async () => {
    setLoading(true);
    setError(null);
    setStats(null);
    try {
      const resultado = await bibliotecariaService.reindexar(false);
      setStats(resultado);
      onStatsConcluido?.(resultado);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-3">
      <Botao tipo="button" variante="outline" carregando={loading} onClick={handleReindex} disabled={loading}>
        {loading ? 'Reindexando...' : 'Reindexar Acervo'}
      </Botao>
      {error && <Alert tipo="erro">{error}</Alert>}
      {stats && (
        <div className="bg-autorIA-accent-50 border border-autorIA-accent-200 rounded-lg p-4">
          <h4 className="text-sm font-semibold text-autorIA-accent-800 mb-2">Estatísticas de reindexação</h4>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-2 text-xs">
            <div>
              <div className="text-autorIA-neutral-500">Obras no disco</div>
              <div className="font-medium">{stats.obras_encontradas_no_disco}</div>
            </div>
            <div>
              <div className="text-autorIA-neutral-500">Processadas</div>
              <div className="font-medium">{stats.obras_processadas}</div>
            </div>
            <div>
              <div className="text-autorIA-neutral-500">Chunks indexados</div>
              <div className="font-medium">{stats.chunks_indexados}</div>
            </div>
            <div>
              <div className="text-autorIA-neutral-500">Pontos na coleção</div>
              <div className="font-medium">{stats.pontos_na_colecao}</div>
            </div>
          </div>
          {stats.erros && stats.erros.length > 0 && (
            <div className="mt-2">
              <div className="text-xs font-semibold text-red-700 mb-1">Erros:</div>
              <ul className="text-xs text-red-600 list-disc list-inside space-y-1">
                {stats.erros.map((e: string, i: number) => (
                  <li key={i}>{e}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
      {loading && <Loading mensagem="Reindexando acervo..." />}
    </div>
  );
}
