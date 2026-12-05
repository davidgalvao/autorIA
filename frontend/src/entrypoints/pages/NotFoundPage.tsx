// Not found page

import { useNavigate } from 'react-router-dom';
import { Botao } from '@/entrypoints/components/common/Botao';

export default function NotFoundPage() {
  const navigate = useNavigate();
  return (
    <div className="flex flex-col items-center justify-center text-center py-20">
      <h1 className="text-3xl font-bold text-autorIA-neutral-900 mb-2">Página não encontrada</h1>
      <p className="text-autorIA-neutral-500 mb-6">O caminho solicitado não existe.</p>
      <Botao tipo="button" onClick={() => navigate('/bibliotecaria')} variante="primario">
        Ir para BibliotecarIA
      </Botao>
    </div>
  );
}
