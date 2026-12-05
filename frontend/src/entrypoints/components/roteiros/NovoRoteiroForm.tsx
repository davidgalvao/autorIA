// Roteiros component: NovoRoteiroForm
// Form to create a new roteiro: id (slug), slug_autor, slug_obra, titulo.

import { useState } from 'react';
import { Botao } from '@/entrypoints/components/common/Botao';
import { Alert } from '@/entrypoints/components/common/Alert';
import { Input } from '@/entrypoints/components/common/Input';
import { roteirosService } from '@/application/roteiros.service';
import { extractErrorMessage } from '@/infrastructure/adapters/dto.adapters';
import { validarObra } from '@/shared/validators';

interface NovoRoteiroFormProps {
  onCriado: (id: string) => void;
}

export function NovoRoteiroForm({ onCriado }: NovoRoteiroFormProps) {
  const [id, setId] = useState('');
  const [slugAutor, setSlugAutor] = useState('');
  const [slugObra, setSlugObra] = useState('');
  const [titulo, setTitulo] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    const { valido, erros } = validarObra({ autor: slugAutor, obra: slugObra });
    if (!valido) {
      setError(erros.join(' '));
      return;
    }
    if (!id.trim() || !titulo.trim()) {
      setError('O id (slug) e o título são obrigatórios.');
      return;
    }
    setLoading(true);
    try {
      const roteiro = await roteirosService.criarRoteiro({ id: id.trim(), slug_autor: slugAutor.trim(), slug_obra: slugObra.trim(), titulo: titulo.trim() });
      onCriado(roteiro.id);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div>
        <label className="block text-sm font-medium text-autorIA-neutral-700 mb-1">Id (slug do roteiro)</label>
        <Input label="" value={id} onChange={(e) => setId(e.target.value)} placeholder="ex: meu-roteiro" />
      </div>
      <div>
        <label className="block text-sm font-medium text-autorIA-neutral-700 mb-1">Slug do autor</label>
        <Input label="" value={slugAutor} onChange={(e) => setSlugAutor(e.target.value)} placeholder="ex: machado-de-assis" />
      </div>
      <div>
        <label className="block text-sm font-medium text-autorIA-neutral-700 mb-1">Slug da obra</label>
        <Input label="" value={slugObra} onChange={(e) => setSlugObra(e.target.value)} placeholder="ex: dom-casmurro" />
      </div>
      <div>
        <label className="block text-sm font-medium text-autorIA-neutral-700 mb-1">Título</label>
        <Input label="" value={titulo} onChange={(e) => setTitulo(e.target.value)} placeholder="Título do roteiro" />
      </div>
      {error && <Alert tipo="erro">{error}</Alert>}
      <Botao tipo="submit" variante="primario" carregando={loading} disabled={loading}>
        {loading ? 'Criando...' : 'Criar roteiro'}
      </Botao>
    </form>
  );
}
