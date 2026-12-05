// SSE event types for Estudio endpoints
// Mirrors backend DTOs defined in specs

export type EventoGeracao = 'iniciado' | 'fragmento' | 'qualitygate' | 'concluido' | 'erro';
export type EventoRevisao = 'sugestao' | 'concluido';

export interface SseIniciado {
  unidade: string;
  modelo: string;
  timestamp: string;
}

export interface SseFragmento {
  delta: string;
}

export interface SseQualityGate {
  status: 'APROVADO' | 'REPROVADO';
  pendencias: string[];
  alertas: string[];
}

export interface SseConcluidoGeracao {
  texto_final_aprovado: string;
  unidade_id: string;
}

export interface SseErro {
  mensagem: string;
  codigo: number;
}

export interface SseSugestao {
  delta: string;
}

export interface SseConcluidoRevisao {
  texto_antes: string;
  texto_depois: string;
}
