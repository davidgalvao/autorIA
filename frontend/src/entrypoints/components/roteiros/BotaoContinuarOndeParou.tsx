// Roteiros component: BotaoContinuarOndeParou
// "Continue where you left off" -> navigate to first unit without .gerado.md.

import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Botao } from '@/entrypoints/components/common/Botao';
import { useRoteirosStore } from '@/store/useRoteirosStore';
import { roteirosService } from '@/application/roteiros.service';
import { ROUTES } from '@/shared/constants';
import { extractErrorMessage } from '@/infrastructure/adapters/dto.adapters';
import { Alert } from '@/entrypoints/components/common/Alert';

interface BotaoContinuarOndeParouProps {
  roteiroId: string;
}

export function BotaoContinuarOndeParou({ roteiroId }: BotaoContinuarOndeParouProps) {
  const navigate = useNavigate();
  const { setCurrentUnidade } = useRoteirosStore();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleContinuar = async () => {
    setLoading(true);
    setError(null);
    try {
      const pendente = await roteirosService.proximaUnidadePendente(roteiroId);
      if (!pendente.unidade_pendente) {
        setError('Não há unidades pendentes para este roteiro.');
        return;
      }
      setCurrentUnidade(pendente.unidade_pendente);
      navigate(ROUTES.ESTUDIO(roteiroId, pendente.unidade_pendente.unidade_id));
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-3">
      <Botao tipo="button" variante="sucesso" carregando={loading} onClick={handleContinuar} disabled={loading}>
        {loading ? 'Buscando...' : 'Continuar de onde parou'}
      </Botao>
      {error && <Alert tipo="aviso">{error}</Alert>}
    </div>
  );
}
