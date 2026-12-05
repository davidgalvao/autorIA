// Common component: Card

import { HTMLAttributes } from 'react';

interface CardProps extends HTMLAttributes<HTMLDivElement> {
  padded?: boolean;
}

export function Card({ padded = true, className = '', children, ...props }: CardProps) {
  return (
    <div
      {...props}
      className={[
        'bg-white border border-autorIA-neutral-200 rounded-lg shadow-sm',
        padded ? 'p-6' : 'p-4',
        className,
      ].join(' ')}
    >
      {children}
    </div>
  );
}
