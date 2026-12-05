// Estudio component: SeletorModelo
// Independent model dropdown for Estudio only (NOT Bibliotecaria).
// Powered by GET /api/estudio/modelos. Never exposes Bibliotecaria models.

import { Select } from '@/entrypoints/components/common/Select';
import type { ModeloDisponivel } from '@/domain';

interface SeletorModeloProps {
  modelos: ModeloDisponivel[];
  valor: string | null;
  onChange: (valor: string) => void;
  classe?: string;
}

export function SeletorModelo({ modelos, valor, onChange, classe = '' }: SeletorModeloProps) {
  const opcoes: { valor: string; label: string }[] = modelos.map((m) => ({
    valor: m.valor,
    label: `${m.ehDefault ? '(padrão) ' : ''}${m.label}`,
  }));

  return (
    <div className={classe}>
      <Select
        label="Modelo de escrita (Estúdio)"
        options={opcoes}
        value={valor ?? ''}
        onChange={(e) => onChange(e.target.value)}
        helper="Seletor exclusivo do Estúdio de Escrita. Não afeta a BibliotecarIA."
      />
    </div>
  );
}
