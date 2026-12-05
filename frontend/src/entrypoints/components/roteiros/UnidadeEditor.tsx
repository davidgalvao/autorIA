// Roteiros component: UnidadeEditor
// Create/edit unit with full frontmatter + body.

import { useState } from 'react';
import { Botao } from '@/entrypoints/components/common/Botao';
import { Alert } from '@/entrypoints/components/common/Alert';
import { TextArea } from '@/entrypoints/components/common/TextArea';
import { roteirosService } from '@/application/roteiros.service';
import { validarFrontmatter } from '@/shared/validators';
import { extractErrorMessage } from '@/infrastructure/adapters/dto.adapters';
import type { UnidadeFrontmatter } from '@/domain';

interface UnidadeEditorProps {
  roteiroId: string;
  capituloId: string;
  onUnidadeCriada?: () => void;
  unidadeInicial?: UnidadeFrontmatter & { instrucao: string; corpo: string };
  modo?: 'criar' | 'editar';
}

const UNIDADE_VAZIA: UnidadeFrontmatter & { instrucao: string; corpo: string } = {
  id: '',
  tese: '',
  rag_query: '',
  temas_busca: [],
  fontes_prioritarias: [],
  evidencias_obrigatorias: [],
  desenvolvimentos_obrigatorios: [],
  escopo_excluido: [],
  tamanho_esperado: 1000,
  instrucao: '',
  corpo: '',
};

export function UnidadeEditor({
  roteiroId,
  capituloId,
  onUnidadeCriada,
  unidadeInicial,
  modo = 'criar',
}: UnidadeEditorProps) {
  const inicial: UnidadeFrontmatter & { instrucao: string; corpo: string } =
    unidadeInicial ?? UNIDADE_VAZIA;
  const [id, setId] = useState(inicial.id);
  const [tese, setTese] = useState(inicial.tese);
  const [ragQuery, setRagQuery] = useState(inicial.rag_query);
  const [temasBusca, setTemasBusca] = useState(inicial.temas_busca.join(', '));
  const [fontes, setFontes] = useState(
    inicial.fontes_prioritarias.map((f) => `${f.autor}|${f.obra_contem}`)
  );
  const [evidencias, setEvidencias] = useState(inicial.evidencias_obrigatorias.join(', '));
  const [desenvolvimentos, setDesenvolvimentos] = useState(
    inicial.desenvolvimentos_obrigatorios.join(', ')
  );
  const [escopoExcluido, setEscopoExcluido] = useState(inicial.escopo_excluido.join(', '));
  const [tamanhoEsperado, setTamanhoEsperado] = useState(String(inicial.tamanho_esperado));
  const [instrucao, setInstrucao] = useState(inicial.instrucao);
  const [corpo, setCorpo] = useState(inicial.corpo);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    const frontmatter: UnidadeFrontmatter = {
      id,
      tese,
      rag_query: ragQuery,
      temas_busca: temasBusca.split(',').map((s) => s.trim()).filter(Boolean),
      fontes_prioritarias: fontes.map((f: string) => {
        const [a, b] = f.split('|');
        return { autor: a.trim(), obra_contem: b.trim() };
      }),
      evidencias_obrigatorias: evidencias.split(',').map((s) => s.trim()).filter(Boolean),
      desenvolvimentos_obrigatorios: desenvolvimentos.split(',').map((s) => s.trim()).filter(Boolean),
      escopo_excluido: escopoExcluido.split(',').map((s) => s.trim()).filter(Boolean),
      tamanho_esperado: Number(tamanhoEsperado),
    };
    const { valido, erros } = validarFrontmatter(frontmatter);
    if (!valido) {
      setError(erros.join(' '));
      return;
    }
    setLoading(true);
    try {
      await roteirosService.criarUnidade(roteiroId, capituloId, {
        ...frontmatter,
        instrucao,
        corpo,
      });
      onUnidadeCriada?.();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <h3 className="text-sm font-semibold text-autorIA-neutral-800 mb-3">
        {modo === 'criar' ? 'Nova unidade' : 'Editar unidade'}
      </h3>
      <div>
        <label className="block text-sm font-medium text-autorIA-neutral-700 mb-1">Id da unidade</label>
        <TextArea
          label="Id da unidade"
          value={id}
          rows={1}
          onChange={(e) => setId(e.target.value)}
          placeholder="ex: unidade-1-1"
        />
      </div>
      <div>
        <label className="block text-sm font-medium text-autorIA-neutral-700 mb-1">Tese</label>
        <TextArea
          label="Tese"
          value={tese}
          rows={2}
          onChange={(e) => setTese(e.target.value)}
          placeholder="Tese central da unidade"
        />
      </div>
      <div>
        <label className="block text-sm font-medium text-autorIA-neutral-700 mb-1">rag_query</label>
        <TextArea
          label="rag_query"
          value={ragQuery}
          rows={2}
          onChange={(e) => setRagQuery(e.target.value)}
          placeholder="Consulta de busca semântica"
        />
      </div>
      <div>
        <label className="block text-sm font-medium text-autorIA-neutral-700 mb-1">
          Temas de busca (vírgula)
        </label>
        <TextArea
          label="Temas de busca"
          value={temasBusca}
          rows={2}
          onChange={(e) => setTemasBusca(e.target.value)}
          placeholder="tema 1, tema 2"
        />
      </div>
      <div>
        <label className="block text-sm font-medium text-autorIA-neutral-700 mb-1">
          Fontes prioritárias (autor|obra, uma por linha)
        </label>
        <TextArea
          label="Fontes prioritárias"
          value={fontes.join('\n')}
          rows={3}
          onChange={(e) => setFontes(e.target.value.split('\n'))}
          placeholder="Machado de Assis|Dom Casmurro"
        />
      </div>
      <div>
        <label className="block text-sm font-medium text-autorIA-neutral-700 mb-1">
          Evidências obrigatórias (vírgula)
        </label>
        <TextArea
          label="Evidências obrigatórias"
          value={evidencias}
          rows={3}
          onChange={(e) => setEvidencias(e.target.value)}
        />
      </div>
      <div>
        <label className="block text-sm font-medium text-autorIA-neutral-700 mb-1">
          Desenvolvimentos obrigatórios (vírgula)
        </label>
        <TextArea
          label="Desenvolvimentos obrigatórios"
          value={desenvolvimentos}
          rows={3}
          onChange={(e) => setDesenvolvimentos(e.target.value)}
        />
      </div>
      <div>
        <label className="block text-sm font-medium text-autorIA-neutral-700 mb-1">
          Escopo excluído (vírgula)
        </label>
        <TextArea
          label="Escopo excluído"
          value={escopoExcluido}
          rows={3}
          onChange={(e) => setEscopoExcluido(e.target.value)}
        />
      </div>
      <div>
        <label className="block text-sm font-medium text-autorIA-neutral-700 mb-1">Tamanho esperado</label>
        <TextArea
          label="Tamanho esperado"
          value={tamanhoEsperado}
          rows={1}
          onChange={(e) => setTamanhoEsperado(e.target.value)}
          placeholder="ex: 1000"
        />
      </div>
      <div>
        <label className="block text-sm font-medium text-autorIA-neutral-700 mb-1">Instrução</label>
        <TextArea
          label="Instrução"
          value={instrucao}
          rows={3}
          onChange={(e) => setInstrucao(e.target.value)}
        />
      </div>
      <div>
        <label className="block text-sm font-medium text-autorIA-neutral-700 mb-1">Corpo</label>
        <TextArea label="Corpo" value={corpo} rows={6} onChange={(e) => setCorpo(e.target.value)} />
      </div>
      {error && <Alert tipo="erro">{error}</Alert>}
      <Botao
        tipo="submit"
        variante="primario"
        carregando={loading}
        disabled={loading}
      >
        {loading ? 'Salvando...' : modo === 'criar' ? 'Criar unidade' : 'Salvar alterações'}
      </Botao>
    </form>
  );
}
