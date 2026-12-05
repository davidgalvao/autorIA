// Estudio page: independent model selector, SSE streaming, Quality Gate, Surgical Revision.
// Routes: /roteiros/:roteiroId/estudio/:unidadeId  |  /roteiros/:roteiroId/estudio/corrente

import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Card } from '@/entrypoints/components/common/Card';
import { Alert } from '@/entrypoints/components/common/Alert';
import { Loading } from '@/entrypoints/components/common/Loading';
import { Botao } from '@/entrypoints/components/common/Botao';
import { EditorTexto } from '@/entrypoints/components/estudio/EditorTexto';
import { SeletorModelo } from '@/entrypoints/components/estudio/SeletorModelo';
import { StreamingTexto } from '@/entrypoints/components/estudio/StreamingTexto';
import { QualityGate } from '@/entrypoints/components/estudio/QualityGate';
import { RevisaoCirurgica } from '@/entrypoints/components/estudio/RevisaoCirurgica';
import { estudioService } from '@/application/estudio.service';
import { roteirosService } from '@/application/roteiros.service';
import { useEstudioStore } from '@/store/useEstudioStore';
import { SseClient } from '@/infrastructure/sse.client';
import { ROUTES, API_BASE_URL } from '@/shared/constants';
import { extractErrorMessage } from '@/infrastructure/adapters/dto.adapters';

export default function EstudioPage() {
  const { roteiroId, unidadeId } = useParams();
  const navigate = useNavigate();
  const {
    textoCorrente, textoGerado, modeloSelecionado, modelos, status, qualityGate,
    setTextoCorrente, setTextoGerado, appendTextoGerado, setModeloSelecionado, setModelos,
    setStatus, setQualityGate, setError, error, resetStreaming,
  } = useEstudioStore();

  const [unidadeDetalhe, setUnidadeDetalhe] = useState<any | null>(null);
  const [carregandoModelos, setCarregandoModelos] = useState(true);
  const [gerando, setGerando] = useState(false);

  useEffect(() => {
    carregarModelos();
    if (unidadeId) carregarUnidade(unidadeId);
    else carregarUnidadeCorrente(roteiroId!);
  }, [roteiroId, unidadeId]);

  const carregarModelos = async () => {
    setCarregandoModelos(true);
    try {
      const modelosDisponiveis = await estudioService.listarModelos();
      const lista = modelosDisponiveis.options.map((valor) => ({
        valor,
        label: valor,
        ehDefault: valor === modelosDisponiveis.default,
      }));
      setModelos(lista);
      if (!modeloSelecionado && modelosDisponiveis.default) {
        setModeloSelecionado(modelosDisponiveis.default);
      }
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setCarregandoModelos(false);
    }
  };

  const carregarUnidade = async (id: string) => {
    try {
      const unidade = await roteirosService.obterUnidade(roteiroId!, id);
      setUnidadeDetalhe(unidade);
      setTextoCorrente(unidade.corpo);
      if (unidade.conteudo_gerado) setTextoGerado(unidade.conteudo_gerado);
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const carregarUnidadeCorrente = async (id: string) => {
    try {
      const pendente = await roteirosService.proximaUnidadePendente(id);
      if (pendente.unidade_pendente) {
        setUnidadeDetalhe(pendente.unidade_pendente);
        setTextoCorrente(pendente.unidade_pendente.corpo);
      }
    } catch (err) {
      // ignore; unit may not exist yet
    }
  };

  const handleGerarUnidade = async () => {
    if (!modeloSelecionado) {
      setError('Selecione um modelo antes de gerar.');
      return;
    }
    if (!unidadeDetalhe?.unidade_id) {
      setError('Nenhuma unidade disponível para geração.');
      return;
    }
    setGerando(true);
    setError(null);
    resetStreaming();
    setStatus('gerando');

    const cliente = SseClient.geracao(`${API_BASE_URL}/api/estudio/gerar-unidade`, {
      roteiro_id: roteiroId!,
      unidade_id: unidadeDetalhe.unidade_id,
      modelo_selecionado: modeloSelecionado,
    });

    cliente.onIniciado(() => setStatus('gerando'));
    cliente.onFragmento((fragmento) => {
      appendTextoGerado(fragmento.delta);
    });
    cliente.onQualityGate((qg) => {
      setQualityGate(qg);
      setStatus(qg.status === 'APROVADO' ? 'aprovado' : 'revisando');
    });
    cliente.onConcluido(({ texto_final_aprovado }) => {
      setTextoGerado(texto_final_aprovado);
      setStatus('aprovado');
      setGerando(false);
    });
    cliente.onErro((err) => {
      setError(err.mensagem);
      setStatus('aguardando');
      setGerando(false);
    });

    cliente.start();
  };

  const handleSalvarGerado = () => {
    if (!unidadeDetalhe?.unidade_id || !textoGerado) return;
    roteirosService
      .atualizarUnidade(roteiroId!, unidadeDetalhe.unidade_id, { corpo: textoGerado })
      .then(() => {
        setStatus('aprovado');
      })
      .catch((err) => setError(extractErrorMessage(err)));
  };

  const handleAceitarRevisao = (texto: string) => {
    setTextoCorrente(texto);
    if (unidadeDetalhe?.unidade_id) {
      roteirosService
        .atualizarUnidade(roteiroId!, unidadeDetalhe.unidade_id, { corpo: texto })
        .catch((err) => setError(extractErrorMessage(err)));
    }
  };

  const handleTextoCorrenteChange = (valor: string) => setTextoCorrente(valor);

  if (carregandoModelos) return <Loading mensagem="Carregando modelos..." />;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between mb-4">
        <Botao
          tipo="button"
          onClick={() => navigate(ROUTES.ROTEIRO_DETALHE(roteiroId!))}
          variante="outline"
        >
          ← Voltar ao roteiro
        </Botao>
        <div>
          <h1 className="text-2xl font-bold text-autorIA-neutral-900">Estúdio de Escrita</h1>
          <p className="text-sm text-autorIA-neutral-500">
            Unidade: {unidadeDetalhe?.unidade_id ?? unidadeId ?? 'corrente'}
          </p>
        </div>
      </div>

      {error && <Alert tipo="erro">{error}</Alert>}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Centro: editor */}
        <div className="lg:col-span-7 space-y-6">
          <Card>
            <div className="p-6">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-lg font-semibold text-autorIA-neutral-900">Editor de texto</h2>
                <SeletorModelo
                  modelos={modelos}
                  valor={modeloSelecionado}
                  onChange={setModeloSelecionado}
                />
              </div>
              <EditorTexto valor={textoCorrente} onChange={handleTextoCorrenteChange} />
              <div className="mt-4 flex gap-3">
                <Botao
                  tipo="button"
                  variante="primario"
                  carregando={gerando}
                  onClick={handleGerarUnidade}
                  disabled={gerando || !modeloSelecionado || !unidadeDetalhe?.unidade_id}
                >
                  {gerando ? 'Gerando...' : 'Gerar unidade'}
                </Botao>
                {!modeloSelecionado && <span className="text-xs text-autorIA-neutral-500">Selecione um modelo</span>}
              </div>
            </div>
          </Card>

          {textoGerado && (
            <Card>
              <div className="p-6">
                <h2 className="text-lg font-semibold text-autorIA-neutral-900 mb-4">
                  Texto gerado (streaming)
                </h2>
                <StreamingTexto texto={textoGerado} status={status} />
              </div>
            </Card>
          )}

          {qualityGate && (
            <Card>
              <div className="p-6">
                <QualityGate resultado={qualityGate} onSalvar={handleSalvarGerado} />
              </div>
            </Card>
          )}

          {textoGerado && (
            <Card>
              <div className="p-6">
                <h2 className="text-lg font-semibold text-autorIA-neutral-900 mb-4">
                  Revisão cirúrgica
                </h2>
                <p className="text-sm text-autorIA-neutral-500 mb-3">
                  Selecione um trecho e envie para revisão cirúrgica via SSE.
                </p>
                <RevisaoCirurgica
                  roteiroId={roteiroId!}
                  unidadeId={unidadeDetalhe?.unidade_id ?? unidadeId!}
                  textoAtual={textoCorrente}
                  modeloSelecionado={modeloSelecionado}
                  onTextoAtualizado={handleAceitarRevisao}
                />
              </div>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
