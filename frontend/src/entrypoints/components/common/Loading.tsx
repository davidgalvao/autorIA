// Common component: Loading spinner

export function Loading({ mensagem = 'Carregando...', classe = '' }: { mensagem?: string; classe?: string }) {
  return (
    <div className={`flex flex-col items-center justify-center gap-3 py-8 ${classe}`}>
      <div className="flex h-8 w-8 rounded-full border-4 border-autorIA-neutral-200 border-t-autorIA-accent-600 animate-spin" />
      <p className="text-autorIA-neutral-500 text-sm">{mensagem}</p>
    </div>
  );
}
