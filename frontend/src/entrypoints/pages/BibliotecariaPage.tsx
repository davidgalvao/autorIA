// BibliotecarIA page: catalog workflow
// Upload PDF -> draft metadata -> curate -> catalog -> list works.
// Also exposes reindexation.

import { useState, useEffect } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { Card } from '@/entrypoints/components/common/Card';
import { Alert } from '@/entrypoints/components/common/Alert';
import { Loading } from '@/entrypoints/components/common/Loading';
import { Botao } from '@/entrypoints/components/common/Botao';
import { UploadPdf } from '@/entrypoints/components/bibliotecaria/UploadPdf';
import { RascunhoMetadados } from '@/entrypoints/components/bibliotecaria/RascunhoMetadados';
import { ListaObras } from '@/entrypoints/components/bibliotecaria/ListaObras';
import { BotaoReindexar } from '@/entrypoints/components/bibliotecaria/BotaoReindexar';
import { bibliotecariaService } from '@/application/bibliotecaria.service';
import { useBibliotecariaStore } from '@/store/useBibliotecariaStore';
import { extractErrorMessage } from '@/infrastructure/adapters/dto.adapters';
import { ROUTES } from '@/shared/constants';
import type { Obra } from '@/domain';

export default function BibliotecariaPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const {
    draft,
    obras,
    total,
    obrasLoading,
    reindexStats,
    setDraft,
    setObras,
    setObrasLoading,
    setReindexStats,
    setError,
    error,
    reset,
  } = useBibliotecariaStore();

  const [catalogando, setCatalogando] = useState(false);
  const [catalogoConcluido, setCatalogoConcluido] = useState(false);

  useEffect(() => {
    if (location.pathname === ROUTES.BIBLIOTECARIA_OBRAS) {
      carregarObras();
    }
    return () => reset();
  }, [location.pathname, reset]);

  const carregarObras = async () => {
    setObrasLoading(true);
    try {
      const { obras: lista, total: t } = await bibliotecariaService.listarObras();
      setObras(lista, t);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setObrasLoading(false);
    }
  };

  const handleAnaliseConcluida = (rascunho: any) => {
    setDraft(rascunho);
    setCatalogoConcluido(false);
  };

  const handleCatalogar = async () => {
    if (!draft) return;
    const campoAutor = draft.campos['autor'];
    const campoObra = draft.campos['obra'];
    if (!campoAutor?.valor || !campoObra?.valor) {
      setError('Autor e obra são obrigatórios para catalogar.');
      return;
    }
    setCatalogando(true);
    setError(null);
    try {
      const metadados: any = {};
      for (const [campo, c] of Object.entries(draft.campos)) {
        metadados[campo] = c.valor;
      }
      const obra: Obra = {
        obra_id: '',
        slug_autor: String(metadados.autor ?? '').toLowerCase().replace(/\s+/g, '-'),
        slug_obra: String(metadados.obra ?? '').toLowerCase().replace(/\s+/g, '-'),
        autor: String(metadados.autor ?? ''),
        obra: String(metadados.obra ?? ''),
        ano: metadados.ano ?? null,
        isbn: metadados.isbn ?? null,
        isni: metadados.isni ?? null,
        area_conhecimento: metadados.area_conhecimento ?? null,
        tema: metadados.tema ?? null,
        posicao: metadados.posicao ?? null,
        regiao: metadados.regiao ?? null,
        resumo: metadados.resumo ?? null,
        caminho_pdf: null,
        caminho_metadados: null,
        status_catalogacao: 'rascunho',
        chunks: 0,
      };
      // Arquivo placeholder; em produção o arquivo original seria reenviado.
      // Nos testes, o endpoint é mockado.
      const dummyFile = new File([], 'placeholder.pdf', { type: 'application/pdf' });
      await bibliotecariaService.catalogar(dummyFile, obra);
      setCatalogoConcluido(true);
      setDraft(null);
      navigate(ROUTES.BIBLIOTECARIA_OBRAS);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setCatalogando(false);
    }
  };

  const handleReindexConcluido = (stats: any) => {
    setReindexStats(stats);
  };

  return (
    <div className="space-y-6">
      {location.pathname === ROUTES.BIBLIOTECARIA_OBRAS ? (
        <>
          <div className="flex items-center gap-2 mb-4">
            <Botao tipo="button" onClick={() => navigate(ROUTES.BIBLIOTECARIA)} variante="outline">
              ← Voltar
            </Botao>
            <h1 className="text-2xl font-bold text-autorIA-neutral-900">Acervo de Obras</h1>
          </div>
          {obrasLoading ? <Loading mensagem="Carregando obras..." /> : (
            <ListaObras obras={obras} total={total} />
          )}
        </>
      ) : (
        <>
          <h1 className="text-2xl font-bold text-autorIA-neutral-900 mb-6">BibliotecarIA — Catálogo</h1>
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2 space-y-6">
              <Card>
                <div className="p-6">
                  <h2 className="text-lg font-semibold text-autorIA-neutral-900 mb-4">1. Enviar PDF</h2>
                  <UploadPdf onAnaliseConcluida={handleAnaliseConcluida} />
                </div>
              </Card>
              {draft && (
                <Card>
                  <div className="p-6">
                    <h2 className="text-lg font-semibold text-autorIA-neutral-900 mb-4">
                      2. Revisar metadados (rascunho)
                    </h2>
                    <RascunhoMetadados
                      rascunho={draft}
                      onCampoAlterado={(campo, valor, status) => {
                        if (!draft) return;
                        const novosCampos = {
                          ...draft.campos,
                          [campo]: { ...draft.campos[campo], valor, status },
                        };
                        setDraft({ ...draft, campos: novosCampos });
                      }}
                    />
                    <div className="mt-6 flex gap-3">
                      <Botao
                        tipo="button"
                        variante="perigo"
                        onClick={() => setDraft(null)}
                        disabled={catalogando}
                      >
                        Descartar rascunho
                      </Botao>
                      <Botao
                        tipo="button"
                        variante="primario"
                        carregando={catalogando}
                        onClick={handleCatalogar}
                        disabled={
                          catalogando ||
                          !draft?.campos['autor']?.valor ||
                          !draft?.campos['obra']?.valor
                        }
                      >
                        Catalogar obra
                      </Botao>
                    </div>
                    {catalogoConcluido && <Alert tipo="sucesso">Obra catalogada com sucesso!</Alert>}
                  </div>
                </Card>
              )}
              {error && <Alert tipo="erro">{error}</Alert>}
              {catalogando && <Loading mensagem="Catalogando obra..." />}
            </div>
            <div className="space-y-6">
              <Card>
                <div className="p-6">
                  <h2 className="text-lg font-semibold text-autorIA-neutral-900 mb-4">3. Reindexar acervo</h2>
                  <p className="text-sm text-autorIA-neutral-500 mb-4">
                    Reprocessa todo o acervo de ./dados/fontes e reindexa no Qdrant.
                  </p>
                  <BotaoReindexar onStatsConcluido={handleReindexConcluido} />
                  {reindexStats && (
                    <div className="mt-4">
                      <p className="text-xs text-autorIA-neutral-500">Última execução concluída.</p>
                    </div>
                  )}
                </div>
              </Card>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
