// Roteiro detail page: chapters, units, continue where you left off.

import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Card } from '@/entrypoints/components/common/Card';
import { Alert } from '@/entrypoints/components/common/Alert';
import { Loading } from '@/entrypoints/components/common/Loading';
import { Botao } from '@/entrypoints/components/common/Botao';
import { CapituloEditor } from '@/entrypoints/components/roteiros/CapituloEditor';
import { UnidadeEditor } from '@/entrypoints/components/roteiros/UnidadeEditor';
import { ListaUnidades } from '@/entrypoints/components/roteiros/ListaUnidades';
import { BotaoContinuarOndeParou } from '@/entrypoints/components/roteiros/BotaoContinuarOndeParou';
import { roteirosService } from '@/application/roteiros.service';
import { useRoteirosStore } from '@/store/useRoteirosStore';
import { extractErrorMessage } from '@/infrastructure/adapters/dto.adapters';

export default function RoteiroDetalhePage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { currentRoteiro, loading, setLoading, setCurrentRoteiro, setError, error } = useRoteirosStore();
  const [capituloIdSelecionado, setCapituloIdSelecionado] = useState<string | null>(null);

  useEffect(() => {
    if (id) carregarRoteiro(id);
  }, [id]);

  const carregarRoteiro = async (roteiroId: string) => {
    setLoading(true);
    try {
      const roteiro = await roteirosService.obterRoteiro(roteiroId);
      setCurrentRoteiro(roteiro);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  if (loading) return <Loading mensagem="Carregando roteiro..." />;
  if (!currentRoteiro) return <div className="text-autorIA-neutral-500">Roteiro não encontrado.</div>;

  const capituloAtual =
    currentRoteiro.capitulos.find((c) => c.id === capituloIdSelecionado) ?? currentRoteiro.capitulos[0] ?? null;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between mb-4">
        <Botao tipo="button" onClick={() => navigate('/roteiros')} variante="outline">
          ← Voltar
        </Botao>
        <div>
          <h1 className="text-2xl font-bold text-autorIA-neutral-900">{currentRoteiro.titulo}</h1>
          <p className="text-sm text-autorIA-neutral-500">
            {currentRoteiro.unidades} unidades · {currentRoteiro.unidades_pendentes} pendentes
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        <div className="lg:col-span-1 space-y-6">
          <Card>
            <div className="p-6">
              <h2 className="text-lg font-semibold text-autorIA-neutral-900 mb-4">Capítulos</h2>
              {currentRoteiro.capitulos.map((cap) => (
                <div
                  key={cap.id}
                  onClick={() => setCapituloIdSelecionado(cap.id)}
                  className={`p-3 rounded border cursor-pointer hover:bg-autorIA-neutral-50 ${
                    capituloIdSelecionado === cap.id ? 'bg-autorIA-accent-50 border-autorIA-accent-200' : 'border-autorIA-neutral-200'
                  }`}
                >
                  <div className="font-medium text-autorIA-neutral-800">{cap.titulo}</div>
                  <div className="text-xs text-autorIA-neutral-500">
                    #{cap.numero} · {cap.unidades.length} unidades
                  </div>
                </div>
              ))}
              <hr className="my-4 border-autorIA-neutral-200" />
              <CapituloEditor
                roteiroId={currentRoteiro.id}
                capitulos={currentRoteiro.capitulos}
                onCapituloCriado={(cap) => {
                  setCurrentRoteiro({
                    ...currentRoteiro,
                    capitulos: [...currentRoteiro.capitulos, cap],
                  });
                  setCapituloIdSelecionado(cap.id);
                }}
              />
            </div>
          </Card>
          <Card>
            <div className="p-6">
              <h2 className="text-lg font-semibold text-autorIA-neutral-900 mb-4">Retomada</h2>
              <BotaoContinuarOndeParou roteiroId={currentRoteiro.id} />
            </div>
          </Card>
        </div>

        <div className="lg:col-span-3 space-y-6">
          {capituloAtual ? (
            <>
              <Card>
                <div className="p-6">
                  <h2 className="text-lg font-semibold text-autorIA-neutral-900 mb-4">
                    {capituloAtual.titulo}
                  </h2>
                  <ListaUnidades unidades={capituloAtual.unidades} />
                </div>
              </Card>
              <Card>
                <div className="p-6">
                  <h2 className="text-lg font-semibold text-autorIA-neutral-900 mb-4">
                    Nova unidade neste capítulo
                  </h2>
                  <UnidadeEditor
                    roteiroId={currentRoteiro.id}
                    capituloId={capituloAtual.id}
                    onUnidadeCriada={() => carregarRoteiro(currentRoteiro.id)}
                  />
                </div>
              </Card>
            </>
          ) : (
            <div className="text-center py-12 text-autorIA-neutral-500">
              Crie um capítulo para adicionar unidades.
            </div>
          )}
        </div>
      </div>
      {error && <Alert tipo="erro">{error}</Alert>}
    </div>
  );
}
