// Common component: Select

import { SelectHTMLAttributes, forwardRef, useId } from 'react';

interface SelectOption {
  valor: string;
  label: string;
  disabled?: boolean;
}

interface SelectProps extends SelectHTMLAttributes<HTMLSelectElement> {
  label?: string;
  options: SelectOption[];
  value: string;
  erro?: string;
  helper?: string;
}

export const Select = forwardRef<HTMLSelectElement, SelectProps>(
  ({ label, options, value, erro, helper, className = '', id, ...props }, ref) => {
    const generatedId = useId();
    const inputId = id || (label ? String(label).toLowerCase().replace(/\s+/g, '-') : generatedId);
    return (
      <div className="mb-4">
        {label && (
          <label htmlFor={inputId} className="block text-sm font-medium text-autorIA-neutral-700 mb-1">
            {label}
          </label>
        )}
        <select
          ref={ref}
          id={inputId}
          value={value}
          className={[
            'block w-full rounded-md border shadow-sm px-3 py-2 text-base text-autorIA-neutral-900 bg-white transition-colors border-autorIA-neutral-300 focus:ring-autorIA-accent-500 focus:border-autorIA-accent-500',
            erro ? 'border-red-500 focus:ring-red-500 focus:border-red-500' : '',
            className,
          ].join(' ')}
          {...props}
        >
          {options.map((opt) => (
            <option key={opt.valor} value={opt.valor} disabled={opt.disabled}>
              {opt.label}
            </option>
          ))}
        </select>
        {erro && <p className="mt-1 text-sm text-red-600">{erro}</p>}
        {helper && !erro && <p className="mt-1 text-sm text-autorIA-neutral-500">{helper}</p>}
      </div>
    );
  }
);

Select.displayName = 'Select';
