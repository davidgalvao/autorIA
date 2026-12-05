// Domain error types for frontend API errors
// Mirrors backend error contract defined in specs

export interface ApiError {
  codigo: number;
  mensagem: string; // amigável (pt-BR)
  detalhe?: string; // técnico opcional
  pendencias?: string[]; // quando 422 / quality gate
}

export class AppError extends Error {
  public readonly codigo: number;
  public readonly detalhe?: string;
  public readonly pendencias?: string[];

  constructor(codigo: number, mensagem: string, detalhe?: string, pendencias?: string[]) {
    super(mensagem);
    this.name = 'AppError';
    this.codigo = codigo;
    this.detalhe = detalhe;
    this.pendencias = pendencias;
  }
}
