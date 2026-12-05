// Common component: TextArea

import { TextareaHTMLAttributes, forwardRef, useId } from 'react';

interface TextAreaProps extends TextareaHTMLAttributes<HTMLTextAreaElement> {
  label?: string;
  estado?: 'preenchido' | 'vazio' | 'incerto';
  erro?: string;
  helper?: string;
  rows?: number;
}

export const TextArea = forwardRef<HTMLTextAreaElement, TextAreaProps>(
  ({ label, estado, erro, helper, rows = 6, className = '', id, ...props }, ref) => {
    const generatedId = useId();
    const inputId = id || (label ? String(label).toLowerCase().replace(/\s+/g, '-') : generatedId);
    const estadoClasses: Record<string, string> = {
      preenchido: 'border-autorIA-neutral-300 focus:ring-autorIA-accent-500 focus:border-autorIA-accent-500 bg-autorIA-neutral-50',
      vazio: 'border-amber-500 focus:ring-amber-500 focus:border-amber-500 bg-amber-50',
      incerto: 'border-amber-400 focus:ring-amber-400 focus:border-amber-400 bg-amber-50',
    };
    return (
      <div className="mb-4">
        {label && (
          <label htmlFor={inputId} className="block text-sm font-medium text-autorIA-neutral-700 mb-1">
            {label}
          </label>
        )}
        <textarea
          ref={ref}
          id={inputId}
          rows={rows}
          className={[
            'block w-full rounded-md border shadow-sm px-3 py-2 text-base text-autorIA-neutral-900 placeholder-autorIA-neutral-400 transition-colors',
            estadoClasses[estado ?? 'preenchido'],
            erro ? 'border-red-500 focus:ring-red-500 focus:border-red-500' : '',
            className,
          ].join(' ')}
          {...props}
        />
        {erro && <p className="mt-1 text-sm text-red-600">{erro}</p>}
        {helper && !erro && <p className="mt-1 text-sm text-autorIA-neutral-500">{helper}</p>}
      </div>
    );
  }
);

TextArea.displayName = 'TextArea';
