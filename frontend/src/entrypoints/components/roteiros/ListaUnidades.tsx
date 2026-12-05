// Roteiros component: ListaUnidades
// List of units of a chapter with status.

import type { UnidadeResumo } from '@/domain';

interface ListaUnidadesProps {
  unidades: UnidadeResumo[];
}

export function ListaUnidades({ unidades }: ListaUnidadesProps) {
  return (
    <div className="space-y-2">
      {unidades.length === 0 ? (
        <div className="text-sm text-autorIA-neutral-500 italic">Nenhuma unidade ainda.</div>
      ) : (
        <div className="space-y-2">
          {unidades.map((un) => (
            <div key={un.id} className="flex items-center justify-between px-3 py-2 bg-autorIA-neutral-50 rounded border border-autorIA-neutral-200 text-sm">
              <div>
                <div className="font-medium text-autorIA-neutral-800">{un.tese}</div>
                <div className="text-xs text-autorIA-neutral-500">#{un.numero_ordem} · esperado {un.tamanho_esperado} chars</div>
              </div>
              <span className={`px-2 py-0.5 rounded text-xs font-medium ${un.gerado_disponivel ? 'bg-green-100 text-green-700' : 'bg-amber-100 text-amber-700'}`}>
                {un.gerado_disponivel ? 'Gerado' : 'Pendente'}
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
