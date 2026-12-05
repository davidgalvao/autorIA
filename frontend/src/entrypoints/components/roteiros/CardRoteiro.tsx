// Roteiros component: CardRoteiro (summary card used in lists)

import { Card } from '@/entrypoints/components/common/Card';
import { Badge } from '@/entrypoints/components/common/Badge';
import type { Roteiro } from '@/domain';

interface CardRoteiroProps {
  roteiro: Roteiro;
  onClick: () => void;
}

export function CardRoteiro({ roteiro, onClick }: CardRoteiroProps) {
  return (
    <Card padded={false} className="hover:shadow-md transition-shadow cursor-pointer" onClick={onClick}>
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
      </div>
    </Card>
  );
}
