// Domain types for EstudioEscrita (writing session)
// Mirrors backend DTOs defined in specs

export type StatusSessao = 'aguardando' | 'gerando' | 'revisando' | 'aprovado' | 'descartado';

export interface SessaoEscrita {
  id: string;
  roteiro_id: string;
  unidade_id: string;
  modelo_selecionado: string;
  status: StatusSessao;
  texto_antes: string | null;
  texto_depois: string | null;
  created_em: string;
}

export interface QualityGateResultado {
  status: 'APROVADO' | 'REPROVADO';
  pendencias: string[];
  alertas: string[];
}

export interface BlocoGerado {
  unidade_id: string;
  texto: string;
  aprovado_em: string | null;
  modelo_usado: string;
  qualitygate_resultado: QualityGateResultado;
}
