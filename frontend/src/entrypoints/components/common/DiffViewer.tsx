// Common component: DiffViewer (Antes vs Depois)
// Used by Estudio Surgical Revision.

interface DiffViewerProps {
  antes: string;
  depois: string;
  classe?: string;
}

export function DiffViewer({ antes, depois, classe = '' }: DiffViewerProps) {
  return (
    <div className={['grid grid-cols-1 md:grid-cols-2 gap-4', classe].join(' ')}>
      <div className="bg-red-50 border border-red-200 rounded-lg p-4">
        <div className="flex items-center gap-2 mb-3">
          <span className="flex-shrink-0 h-2 w-2 rounded-full bg-red-500" />
          <h3 className="text-sm font-semibold text-red-800 uppercase tracking-wider">Antes</h3>
        </div>
        <div className="font-mono text-xs bg-white p-3 rounded overflow-x-auto break-whitespace">{antes}</div>
      </div>
      <div className="bg-green-50 border border-green-200 rounded-lg p-4">
        <div className="flex items-center gap-2 mb-3">
          <span className="flex-shrink-0 h-2 w-2 rounded-full bg-green-500" />
          <h3 className="text-sm font-semibold text-green-800 uppercase tracking-wider">Depois</h3>
        </div>
        <div className="font-mono text-xs bg-white p-3 rounded overflow-x-auto break-whitespace">{depois}</div>
      </div>
    </div>
  );
}
