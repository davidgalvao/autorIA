// Bibliotecaria component: ListaObras
// Cataloged works rendered as cards.

import { Card } from '@/entrypoints/components/common/Card';
import { Badge } from '@/entrypoints/components/common/Badge';
import type { Obra } from '@/domain';

interface ListaObrasProps {
  obras: Obra[];
  total: number;
}

export function ListaObras({ obras, total }: ListaObrasProps) {
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-semibold text-autorIA-neutral-900">Obras catalogadas</h2>
        <span className="text-sm text-autorIA-neutral-500">{total} obra(s)</span>
      </div>
      {obras.length === 0 ? (
        <div className="text-center py-8 text-autorIA-neutral-500">Nenhuma obra catalogada ainda.</div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {obras.map((obra) => (
            <Card key={obra.obra_id} padded={false} className="hover:shadow-md transition-shadow">
              <div className="p-4">
                <div className="flex items-center justify-between mb-2">
                  <h3 className="font-semibold text-autorIA-neutral-900">{obra.obra}</h3>
                  <Badge variacao="neutro">{obra.status_catalogacao}</Badge>
                </div>
                <p className="text-sm text-autorIA-neutral-600 truncate">{obra.autor}</p>
                <div className="mt-3 grid grid-cols-2 gap-2 text-xs text-autorIA-neutral-500">
                  <span>Ano: <span className="font-medium">{obra.ano ?? '—'}</span></span>
                  <span>Chunks: <span className="font-medium">{obra.chunks}</span></span>
                </div>
                {obra.isbn && (
                  <p className="mt-2 text-xs text-autorIA-neutral-400">ISBN: {obra.isbn}</p>
                )}
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
