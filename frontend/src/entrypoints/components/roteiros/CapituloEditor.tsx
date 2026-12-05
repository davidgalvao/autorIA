// Roteiros component: CapituloEditor
// Create/edit chapter (meta.yaml).

import { useState } from 'react';
import { Botao } from '@/entrypoints/components/common/Botao';
import { Alert } from '@/entrypoints/components/common/Alert';
import { Input } from '@/entrypoints/components/common/Input';
import { roteirosService } from '@/application/roteiros.service';
import type { Capitulo } from '@/domain';
import { extractErrorMessage } from '@/infrastructure/adapters/dto.adapters';

interface CapituloEditorProps {
  roteiroId: string;
  capitulos: Capitulo[];
  onCapituloCriado: (capitulo: Capitulo) => void;
}

export function CapituloEditor({ roteiroId, capitulos, onCapituloCriado }: CapituloEditorProps) {
  const [numero, setNumero] = useState('');
  const [titulo, setTitulo] = useState('');
  const [id, setId] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const proximoNumero = capitulos.reduce((max, c) => Math.max(max, c.numero), 0) + 1;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!id.trim() || !titulo.trim()) {
      setError('Id e título do capítulo são obrigatórios.');
      return;
    }
    setLoading(true);
    try {
      const capitulo = await roteirosService.criarCapitulo(roteiroId, { id: id.trim(), numero: Number(numero) || proximoNumero, titulo: titulo.trim() });
      onCapituloCriado(capitulo);
      setId(''); setTitulo(''); setNumero('');
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <h3 className="text-sm font-semibold text-autorIA-neutral-800 mb-3">Novo capítulo</h3>
      <div>
        <label className="block text-sm font-medium text-autorIA-neutral-700 mb-1">Id (slug do capítulo)</label>
        <Input label="" value={id} onChange={(e) => setId(e.target.value)} placeholder="ex: capitulo-1" />
      </div>
      <div>
        <label className="block text-sm font-medium text-autorIA-neutral-700 mb-1">Título</label>
        <Input label="" value={titulo} onChange={(e) => setTitulo(e.target.value)} placeholder="Título do capítulo" />
      </div>
      <div>
        <label className="block text-sm font-medium text-autorIA-neutral-700 mb-1">Número</label>
        <Input label="" type="number" value={numero} onChange={(e) => setNumero(e.target.value)} placeholder={String(proximoNumero)} />
      </div>
      {error && <Alert tipo="erro">{error}</Alert>}
      <Botao tipo="submit" variante="primario" carregando={loading} disabled={loading}>
        {loading ? 'Criando...' : 'Criar capítulo'}
      </Botao>
    </form>
  );
}
