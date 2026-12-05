// Bibliotecaria component: RascunhoMetadados
// Draft metadata with empty/uncertain field highlighting.

import { Badge } from '@/entrypoints/components/common/Badge';
import { Input } from '@/entrypoints/components/common/Input';
import type { CampoCatalogo, MetadadosCatalogo } from '@/domain';
import { CAMPO_LABELS, CAMPO_PLACEHOLDERS } from '@/shared/campos';

interface RascunhoMetadadosProps {
  rascunho: MetadadosCatalogo;
  onCampoAlterado: (campo: string, valor: string, status: CampoCatalogo['status']) => void;
}

export function RascunhoMetadados({ rascunho, onCampoAlterado }: RascunhoMetadadosProps) {
  const campos = rascunho.campos;
  const camposVazios = new Set(rascunho.campos_vazios);
  const camposIncertos = new Set(rascunho.campos_incertos);

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2 mb-2">
        <Badge variacao="info">Rascunho de metadados</Badge>
        <span className="text-sm text-autorIA-neutral-500">
          {camposVazios.size} campo(s) vazio(s) · {camposIncertos.size} campo(s) incerto(s)
        </span>
      </div>

      {Object.entries(campos).map(([nomeCampo, campo]) => (
        <div key={nomeCampo} className="mb-3">
          <div className="flex items-center gap-2 mb-1">
            <label className="text-sm font-medium text-autorIA-neutral-700">
              {CAMPO_LABELS[nomeCampo] || nomeCampo}
            </label>
            {camposVazios.has(nomeCampo) && <Badge variacao="aviso">Vazio</Badge>}
            {camposIncertos.has(nomeCampo) && (
              <>
                <Badge variacao="info">Incerto</Badge>
                {campo.sugestao_modelo && (
                  <span className="text-xs text-autorIA-accent-700 bg-autorIA-accent-50 px-2 py-1 rounded">
                    Sugestão: {campo.sugestao_modelo}
                  </span>
                )}
              </>
            )}
          </div>
          {campo.status === 'incerto' && campo.sugestao_modelo ? (
            <Input
              label=""
              value={String(campo.valor ?? '')}
              estado={campo.status}
              helper="Sugestão do modelo disponível acima. Edite se necessário."
              onChange={(e) => onCampoAlterado(nomeCampo, e.target.value, 'preenchido')}
              placeholder={CAMPO_PLACEHOLDERS[nomeCampo] || ''}
            />
          ) : (
            <Input
              label=""
              value={String(campo.valor ?? '')}
              estado={campo.status}
              helper={camposVazios.has(nomeCampo) ? 'Preencha este campo antes de catalogar.' : undefined}
              onChange={(e) => onCampoAlterado(nomeCampo, e.target.value, campo.valor ? 'preenchido' : 'vazio')}
              placeholder={CAMPO_PLACEHOLDERS[nomeCampo] || ''}
            />
          )}
        </div>
      ))}
    </div>
  );
}
