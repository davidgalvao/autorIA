// Estudio component: EditorTexto
// Text editor for the current writing unit.

import { TextArea } from '@/entrypoints/components/common/TextArea';

interface EditorTextoProps {
  valor: string;
  onChange: (valor: string) => void;
  placeholder?: string;
}

export function EditorTexto({ valor, onChange, placeholder }: EditorTextoProps) {
  return (
    <TextArea
      label="Texto da unidade"
      estado="preenchido"
      value={valor}
      onChange={(e) => onChange(e.target.value)}
      rows={20}
      placeholder={placeholder || 'Digite o texto da unidade aqui...'}
      className="font-mono text-sm"
    />
  );
}
