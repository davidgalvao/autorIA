// Roteiros page (lista): list scripts + create new.

import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Card } from '@/entrypoints/components/common/Card';
import { Alert } from '@/entrypoints/components/common/Alert';
import { Loading } from '@/entrypoints/components/common/Loading';
import { Botao } from '@/entrypoints/components/common/Botao';
import { ListaRoteiros } from '@/entrypoints/components/roteiros/ListaRoteiros';
import { NovoRoteiroForm } from '@/entrypoints/components/roteiros/NovoRoteiroForm';
import { roteirosService } from '@/application/roteiros.service';
import { useRoteirosStore } from '@/store/useRoteirosStore';
import { extractErrorMessage } from '@/infrastructure/adapters/dto.adapters';

export default function RoteirosPage() {
  const navigate = useNavigate();
  const { roteiros, total, loading, setRoteiros, setLoading, setError, error } = useRoteirosStore();
  const [criando, setCriando] = useState(false);

  useEffect(() => {
    carregarRoteiros();
  }, []);

  const carregarRoteiros = async () => {
    setLoading(true);
    try {
      const { roteiros: lista, total: t } = await roteirosService.listarRoteiros();
      setRoteiros(lista, t);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  const handleCriado = (id: string) => {
    setCriando(false);
    navigate(`/roteiros/${id}`);
  };

  if (loading) return <Loading mensagem="Carregando roteiros..." />;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between mb-4">
        <h1 className="text-2xl font-bold text-autorIA-neutral-900">Gestor de Roteiros</h1>
        <Botao tipo="button" onClick={() => setCriando(true)} variante="primario">
          Novo roteiro
        </Botao>
      </div>
      {criando && (
        <Card>
          <div className="p-6">
            <h2 className="text-lg font-semibold text-autorIA-neutral-900 mb-4">Criar roteiro</h2>
            <NovoRoteiroForm onCriado={handleCriado} />
            <Botao tipo="button" variante="outline" onClick={() => setCriando(false)} className="mt-4">
              Cancelar
            </Botao>
          </div>
        </Card>
      )}
      <ListaRoteiros roteiros={roteiros} total={total} />
      {error && <Alert tipo="erro">{error}</Alert>}
    </div>
  );
}
