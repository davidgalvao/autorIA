// Estudio component: RevisaoCirurgica
// Select excerpt + command -> SSE suggestion -> Diff Antes/Depois -> Aceitar/Descartar.

import { useState } from 'react';
import { Botao } from '@/entrypoints/components/common/Botao';
import { Alert } from '@/entrypoints/components/common/Alert';
import { TextArea } from '@/entrypoints/components/common/TextArea';
import { Select } from '@/entrypoints/components/common/Select';
import { DiffViewer } from '@/entrypoints/components/common/DiffViewer';
import { COMANDOS_REVISAO } from '@/shared/constants';
import { SseClient } from '@/infrastructure/sse.client';
import { API_BASE_URL } from '@/shared/constants';
import { extractErrorMessage } from '@/infrastructure/adapters/dto.adapters';

interface RevisaoCirurgicaProps {
  roteiroId: string;
  unidadeId: string;
  textoAtual: string;
  modeloSelecionado: string | null;
  onTextoAtualizado: (texto: string) => void;
  classe?: string;
}

export function RevisaoCirurgica({
  roteiroId,
  unidadeId,
  textoAtual,
  modeloSelecionado,
  onTextoAtualizado,
  classe = '',
}: RevisaoCirurgicaProps) {
  const [trecho, setTrecho] = useState('');
  const [comando, setComando] = useState(COMANDOS_REVISAO[0].valor);
  const [promptLivre, setPromptLivre] = useState('');
  const [sugestao, setSugestao] = useState<string | null>(null);
  const [textoAntes, setTextoAntes] = useState<string | null>(null);
  const [textoDepois, setTextoDepois] = useState<string | null>(null);
  const [streaming, setStreaming] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const comandoEhLivre = comando === 'prompt livre';

  const handleRevisar = async () => {
    if (!modeloSelecionado) {
      setError('Selecione um modelo antes de revisar.');
      return;
    }
    const trechoSelecionado = trecho.trim() || textoAtual;
    if (!trechoSelecionado) {
      setError('Selecione um trecho para revisar.');
      return;
    }
    setError(null);
    setStreaming(true);
    setSugestao(null);
    setTextoAntes(null);
    setTextoDepois(null);

    const comandoFinal = comandoEhLivre && promptLivre.trim() ? promptLivre.trim() : comando;

    try {
      const revisao = SseClient.revisao(`${API_BASE_URL}/api/estudio/revisar-cirurgico`, {
        roteiro_id: roteiroId,
        unidade_id: unidadeId,
        trecho_selecionado: trechoSelecionado,
        comando: comandoFinal,
        modelo_selecionado: modeloSelecionado,
      });

      revisao.onSugestao((delta) => {
        setSugestao((prev) => (prev ?? '') + delta.delta);
      });

      revisao.onConcluido(({ texto_antes, texto_depois }) => {
        setTextoAntes(texto_antes);
        setTextoDepois(texto_depois);
        setStreaming(false);
      });

      revisao.onErro((err) => {
        setError(err.mensagem);
        setStreaming(false);
      });

      revisao.start();
    } catch (err) {
      setError(extractErrorMessage(err));
      setStreaming(false);
    }
  };

  const handleAceitar = () => {
    if (textoDepois) {
      onTextoAtualizado(textoDepois);
      setSugestao(null);
      setTextoAntes(null);
      setTextoDepois(null);
    }
  };

  const handleDescartar = () => {
    setTextoAntes(null);
    setTextoDepois(null);
    setSugestao(null);
  };

  return (
    <div className={['space-y-4', classe].join(' ')}>
      <div>
        <TextArea
          label="Trecho selecionado"
          value={trecho}
          onChange={(e) => setTrecho(e.target.value)}
          rows={4}
          placeholder="Cole ou digite o trecho que deseja revisar (ou deixe vazio para usar o texto corrente)"
        />
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium text-autorIA-neutral-700 mb-1">Comando</label>
          <Select
            label=""
            options={COMANDOS_REVISAO.map((c) => ({ valor: c.valor, label: c.label })).concat([
              { valor: 'prompt livre', label: 'Prompt livre' },
            ])}
            value={comando}
            onChange={(e) => {
              setComando(e.target.value);
              if (e.target.value !== 'prompt livre') setPromptLivre('');
            }}
          />
        </div>
        {comandoEhLivre && (
          <div>
            <label className="block text-sm font-medium text-autorIA-neutral-700 mb-1">Prompt livre</label>
            <TextArea label="" value={promptLivre} onChange={(e) => setPromptLivre(e.target.value)} rows={2} />
          </div>
        )}
      </div>
      <div className="flex items-center gap-2">
        <Botao
          tipo="button"
          variante="primario"
          carregando={streaming}
          onClick={handleRevisar}
          disabled={streaming || !modeloSelecionado}
        >
          {streaming ? 'Revisando...' : 'Revisar trecho'}
        </Botao>
        {!modeloSelecionado && <span className="text-xs text-autorIA-neutral-500">Selecione um modelo</span>}
      </div>
      {error && <Alert tipo="erro">{error}</Alert>}
      {sugestao && (
        <div className="bg-autorIA-accent-50 border border-autorIA-accent-200 rounded-lg p-3">
          <div className="flex items-center gap-2 mb-2">
            <span className="text-xs font-semibold text-autorIA-accent-700 uppercase">Sugestão (streaming)</span>
          </div>
          <div className="font-mono text-sm whitespace-pre-wrap break-words text-autorIA-neutral-800">
            {sugestao}
          </div>
        </div>
      )}
      {(textoAntes !== null || textoDepois !== null) && (
        <div className="border-t pt-4">
          <DiffViewer antes={textoAntes ?? textoAtual} depois={textoDepois ?? textoAtual} />
          <div className="flex gap-2 mt-4">
            <Botao
              tipo="button"
              variante="sucesso"
              onClick={handleAceitar}
              disabled={!textoDepois}
            >
              Aceitar (substitui .gerado.md)
            </Botao>
            <Botao
              tipo="button"
              variante="outline"
              onClick={handleDescartar}
              disabled={!textoDepois}
            >
              Descartar (mantém texto anterior)
            </Botao>
          </div>
        </div>
      )}
    </div>
  );
}
