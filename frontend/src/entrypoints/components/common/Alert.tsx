// Common component: Alert

interface AlertProps {
  tipo?: 'sucesso' | 'erro' | 'aviso' | 'info';
  classe?: string;
  children: React.ReactNode;
}

const TIPO_CLASSES: Record<string, string> = {
  sucesso: 'bg-green-50 border-green-200 text-green-800',
  erro: 'bg-red-50 border-red-200 text-red-800',
  aviso: 'bg-amber-50 border-amber-200 text-amber-800',
  info: 'bg-autorIA-accent-50 border-autorIA-accent-200 text-autorIA-accent-800',
};

export function Alert({ tipo = 'info', classe = '', children }: AlertProps) {
  return (
    <div className={[
      'rounded-md border p-4 text-sm',
      TIPO_CLASSES[tipo],
      classe,
    ].join(' ')}>
      {children}
    </div>
  );
}
