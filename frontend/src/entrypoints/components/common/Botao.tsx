// Common reusable component: Botao (button)
// Tailwind-styled, no external UI framework.

import { ButtonHTMLAttributes, forwardRef } from 'react';

export type BotaoVariante = 'primario' | 'secundario' | 'sucesso' | 'perigo' | 'outline' | 'ghost';

interface BotaoProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variante?: BotaoVariante;
  tamanho?: 'pequeno' | 'medio' | 'grande';
  carregando?: boolean;
  tipo?: 'button' | 'submit' | 'reset';
}

const VARIANTE_CLASSES: Record<BotaoVariante, string> = {
  primario: 'bg-autorIA-accent-600 hover:bg-autorIA-accent-700 text-white',
  secundario: 'bg-autorIA-neutral-200 hover:bg-autorIA-neutral-300 text-autorIA-neutral-900',
  sucesso: 'bg-green-600 hover:bg-green-700 text-white',
  perigo: 'bg-red-600 hover:bg-red-700 text-white',
  outline: 'border border-autorIA-neutral-300 hover:bg-autorIA-neutral-100 text-autorIA-neutral-900',
  ghost: 'hover:bg-autorIA-neutral-100 text-autorIA-neutral-700',
};

const TAMANHO_CLASSES: Record<'pequeno' | 'medio' | 'grande', string> = {
  pequeno: 'px-3 py-1.5 text-sm',
  medio: 'px-4 py-2 text-base',
  grande: 'px-6 py-3 text-lg',
};

export const Botao = forwardRef<HTMLButtonElement, BotaoProps>(
  ({ variante = 'primario', tamanho = 'medio', carregando = false, tipo = 'button', children, className = '', disabled, ...props }, ref) => (
    <button
      ref={ref}
      type={tipo}
      disabled={disabled || carregando}
      className={[
        'inline-flex items-center justify-center rounded-md font-medium transition-colors disabled:opacity-50 disabled:pointer-events-none',
        VARIANTE_CLASSES[variante],
        TAMANHO_CLASSES[tamanho],
        className,
      ].join(' ')}
      {...props}
    >
      {carregando && (
        <svg className="animate-spin -ml-1 mr-2 h-4 w-4" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
          <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
        </svg>
      )}
      {children}
    </button>
  )
);

Botao.displayName = 'Botao';
