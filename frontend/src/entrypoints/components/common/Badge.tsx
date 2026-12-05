// Common component: Badge

interface BadgeProps {
  variacao?: 'sucesso' | 'aviso' | 'erro' | 'neutro' | 'info';
  classe?: string;
  children: React.ReactNode;
}

const VARIACAO_CLASSES: Record<string, string> = {
  sucesso: 'bg-green-100 text-green-700',
  aviso: 'bg-amber-100 text-amber-700',
  erro: 'bg-red-100 text-red-700',
  neutro: 'bg-autorIA-neutral-100 text-autorIA-neutral-700',
  info: 'bg-autorIA-accent-100 text-autorIA-accent-800',
};

export function Badge({ variacao = 'neutro', classe = '', children }: BadgeProps) {
  return (
    <span className={[
      'inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium',
      VARIACAO_CLASSES[variacao],
      classe,
    ].join(' ')}>
      {children}
    </span>
  );
}
