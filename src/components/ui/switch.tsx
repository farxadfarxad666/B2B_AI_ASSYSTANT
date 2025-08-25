import React from 'react';

interface SwitchProps {
  checked: boolean;
  onCheckedChange: (checked: boolean) => void;
  disabled?: boolean;
  className?: string;
  id?: string;
}

export const Switch: React.FC<SwitchProps> = ({ 
  checked, 
  onCheckedChange, 
  disabled = false, 
  className = '',
  ...props 
}) => {
  return (
    <button
      role="switch"
      aria-checked={checked}
      disabled={disabled}
      className={`
        peer inline-flex h-6 w-11 shrink-0 cursor-pointer items-center rounded-full border-2 border-transparent transition-all duration-300
        focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500 focus-visible:ring-offset-2 
        disabled:cursor-not-allowed disabled:opacity-50 
        ${checked 
          ? 'bg-gradient-to-r from-blue-500 to-purple-600 shadow-lg' 
          : 'bg-gray-200 hover:bg-gray-300'
        }
        ${className}
      `}
      onClick={() => onCheckedChange(!checked)}
      {...props}
    >
      <span
        className={`
          pointer-events-none block h-5 w-5 rounded-full bg-white shadow-lg ring-0 transition-all duration-300
          ${checked ? 'translate-x-5 shadow-xl' : 'translate-x-0'}
        `}
      />
    </button>
  );
};