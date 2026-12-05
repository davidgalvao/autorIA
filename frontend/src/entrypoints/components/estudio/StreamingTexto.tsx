// Estudio component: StreamingTexto
// Displays growing text during SSE generation events.

interface StreamingTextoProps {
  texto: string | null;
  status: 'aguardando' | 'gerando' | 'revisando' | 'aprovado' | 'descartado';
  classe?: string;
}

export function StreamingTexto({ texto, status, classe = '' }: StreamingTextoProps) {
  return (
    <div className={['bg-autorIA-neutral-50 border border-autorIA-neutral-200 rounded-lg p-4 min-h-[300px]', classe].join(' ')}>
      <div className="flex items-center justify-between mb-3">
        <span className={`text-xs font-semibold uppercase tracking-wider ${status === 'gerando' ? 'text-autorIA-accent-600' : 'text-autorIA-neutral-500'}`}>
          {status === 'gerando' ? 'Gerando...' : 'Texto gerado'}
        </span>
        {texto && (
          <span className="text-xs text-autorIA-neutral-400">{texto.length} caracteres</span>
        )}
      </div>
      <div className="font-mono text-sm whitespace-pre-wrap break-words text-autorIA-neutral-800">
        {texto ?? 'Nenhum texto gerado ainda.'}
      </div>
    </div>
  );
}
