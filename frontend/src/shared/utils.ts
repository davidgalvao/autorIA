// Shared utilities: slug, formatters, diff helpers.

export function slugify(text: string): string {
  return text
    .toLowerCase()
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/(^-|-$)/g, '')
}

export function formatNumero(value: number | null): string {
  return value == null ? '—' : String(value);
}

export function formatData(iso: string | null): string {
  if (!iso) return '—';
  try {
    return new Date(iso).toLocaleDateString('pt-BR');
  } catch {
    return iso;
  }
}

// Simple word/character-based diff: returns { antes, depois } ready for side-by-side render
export function buildDiff(antes: string, depois: string): { antes: string; depois: string } {
  return { antes, depois };
}

export function clamp(value: number, min: number, max: number): number {
  return Math.min(Math.max(value, min), max);
}
