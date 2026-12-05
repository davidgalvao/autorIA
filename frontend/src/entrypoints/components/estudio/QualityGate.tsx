// Estudio component: QualityGate
// Shows APPROVED -> save button; REPROVED -> pendencies list, no save button.

import { Badge } from '@/entrypoints/components/common/Badge';
import { Botao } from '@/entrypoints/components/common/Botao';
import type { QualityGateResultado } from '@/domain';

interface QualityGateProps {
  resultado: QualityGateResultado | null;
  onSalvar: () => void;
  classe?: string;
}

export function QualityGate({ resultado, onSalvar, classe = '' }: QualityGateProps) {
  if (!resultado) return null;

  const aprovado = resultado.status === 'APROVADO';

  return (
    <div className={['rounded-lg p-4', classe].join(' ')}>
      <div className="flex items-center gap-2 mb-3">
        <Badge variacao={aprovado ? 'sucesso' : 'erro'}>
          {aprovado ? 'QUALITY GATE: APROVADO' : 'QUALITY GATE: REPROVADO'}
        </Badge>
      </div>
      {aprovado ? (
        <div className="bg-green-50 border border-green-200 rounded-lg p-3">
          <p className="text-sm text-green-800 mb-3">O texto passou no quality gate e pode ser salvo como <code className="font-mono">.gerado.md</code>.</p>
          <Botao tipo="button" variante="sucesso" onClick={onSalvar}>
            Salvar como .gerado.md
          </Botao>
        </div>
      ) : (
        <div className="bg-red-50 border border-red-200 rounded-lg p-3">
          <p className="text-sm text-red-800 mb-3">O texto não passou no quality gate. Pendências:</p>
          <ul className="list-disc list-inside text-sm text-red-700 mb-3 space-y-1">
            {resultado.pendencias.map((p, i) => (
              <li key={i}>{p}</li>
            ))}
          </ul>
          {resultado.alertas && resultado.alertas.length > 0 && (
            <>
              <p className="text-xs font-semibold text-red-700 mb-1">Alertas:</p>
              <ul className="list-disc list-inside text-xs text-red-600 mb-3 space-y-1">
                {resultado.alertas.map((a, i) => (
                  <li key={i}>{a}</li>
                ))}
              </ul>
            </>
          )}
          <p className="text-xs text-autorIA-neutral-500">O texto não será salvo como .gerado.md até que as pendências sejam resolvidas.</p>
        </div>
      )}
    </div>
  );
}
