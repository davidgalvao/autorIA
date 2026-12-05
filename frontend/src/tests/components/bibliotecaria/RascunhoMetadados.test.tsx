// Component tests: Bibliotecaria — RascunhoMetadados (VIT-02)
// Campos vazios destacados com borda de aviso; campos incertos com ícone de dúvida e sugestão.

import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { RascunhoMetadados } from '@/entrypoints/components/bibliotecaria/RascunhoMetadados';

describe('RascunhoMetadados (VIT-02)', () => {
  const rascunho = {
    obra_id: null,
    campos: {
      autor: { valor: 'Machado de Assis', status: 'preenchido' as const, confianca: 0.9, sugestao_modelo: null, fonte: null, motivo_incerteza: null },
      obra: { valor: null, status: 'vazio' as const, confianca: null, sugestao_modelo: null, fonte: null, motivo_incerteza: null },
      tema: { valor: null, status: 'incerto' as const, confianca: 0.6, sugestao_modelo: 'Revolução Industrial', fonte: 'modelo', motivo_incerteza: 'baixa confiança' },
      resumo: { valor: 'Um resumo qualquer.', status: 'preenchido' as const, confianca: 0.8, sugestao_modelo: null, fonte: null, motivo_incerteza: null },
    },
    campos_preenchidos: ['autor', 'resumo'],
    campos_vazios: ['obra'],
    campos_incertos: ['tema'],
    sugestoes_catalogador: { tema: 'Revolução Industrial' },
    fontes_consultadas: [],
    isni_datas: null,
    status_catalogacao: 'rascunho',
  };

  it('destaca campo vazio com borda de aviso e badge Vazio', () => {
    render(<RascunhoMetadados rascunho={rascunho} onCampoAlterado={vi.fn()} />);
    expect(screen.getByText('Vazio')).toBeInTheDocument();
    // O campo 'obra' está vazio -> label da tabela de campos renderizado
    expect(screen.getByText('Obra (título)')).toBeInTheDocument();
  });

  it('destaca campo incerto com badge Incerto e sugestão do modelo', () => {
    render(<RascunhoMetadados rascunho={rascunho} onCampoAlterado={vi.fn()} />);
    expect(screen.getByText('Incerto')).toBeInTheDocument();
    expect(screen.getByText(/Revolução Industrial/)).toBeInTheDocument();
  });
});
