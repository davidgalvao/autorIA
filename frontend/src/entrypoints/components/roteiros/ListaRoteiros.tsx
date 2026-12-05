// Roteiros component: ListaRoteiros
// List of scripts rendered as cards.

import { Card } from '@/entrypoints/components/common/Card';
import { Badge } from '@/entrypoints/components/common/Badge';
import { useNavigate } from 'react-router-dom';
import type { Roteiro } from '@/domain';

interface ListaRoteirosProps {
  roteiros: Roteiro[];
  total: number;
}

export function ListaRoteiros({ roteiros, total }: ListaRoteirosProps) {
  const navigate = useNavigate();
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-semibold text-autorIA-neutral-900">Roteiros</h2>
        <span className="text-sm text-autorIA-neutral-500">{total} roteiro(s)</span>
      </div>
      {roteiros.length === 0 ? (
        <div className="text-center py-8 text-autorIA-neutral-500">Nenhum roteiro criado ainda.</div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {roteiros.map((roteiro) => (
            <Card
              key={roteiro.id}
              padded={false}
              className="hover:shadow-md transition-shadow cursor-pointer"
              onClick={() => navigate(`/roteiros/${roteiro.id}`)}
            >
              <div className="p-4">
                <div className="flex items-center justify-between mb-2">
                  <h3 className="font-semibold text-autorIA-neutral-900">{roteiro.titulo}</h3>
                  <Badge variacao="neutro">{roteiro.status}</Badge>
                </div>
                <div className="mt-3 grid grid-cols-2 gap-2 text-xs text-autorIA-neutral-500">
                  <span>Capítulos: <span className="font-medium">{roteiro.capitulos.length}</span></span>
                  <span>Unidades: <span className="font-medium">{roteiro.unidades}</span></span>
                </div>
                <div className="mt-2 text-xs text-autorIA-neutral-500">
                  Pendentes: <span className="font-medium">{roteiro.unidades_pendentes}</span>
                </div>
                <p className="mt-3 text-xs text-autorIA-neutral-400 italic">Atualizado em: {roteiro.atualizado_em}</p>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
