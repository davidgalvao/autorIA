// Domain types for Modelo (model selector, Estudio-only)
// Mirrors backend DTOs defined in specs

export interface ModelosDisponiveis {
  default: string;
  options: string[];
}

export interface ModeloDisponivel {
  valor: string;
  label: string;
  ehDefault: boolean;
}
