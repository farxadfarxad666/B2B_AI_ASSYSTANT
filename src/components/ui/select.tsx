import React, { createContext, useContext, useState } from 'react';
import { ChevronDown, Check } from 'lucide-react';

interface SelectContextType {
  value: string;
  setValue: (value: string) => void;
  open: boolean;
  setOpen: (open: boolean) => void;
}

const SelectContext = createContext<SelectContextType | null>(null);

interface SelectProps {
  value: string;
  onValueChange: (value: string) => void;
  children: React.ReactNode;
}

export const Select: React.FC<SelectProps> = ({ value, onValueChange, children }) => {
  const [open, setOpen] = useState(false);

  return (
    <SelectContext.Provider value={{ value, setValue: onValueChange, open, setOpen }}>
      <div className="relative">
        {children}
      </div>
    </SelectContext.Provider>
  );
};

interface SelectTriggerProps {
  children: React.ReactNode;
  className?: string;
}

export const SelectTrigger: React.FC<SelectTriggerProps> = ({ children, className = '' }) => {
  const context = useContext(SelectContext);
  if (!context) throw new Error('SelectTrigger must be used within Select');
  
  const { open, setOpen } = context;

  return (
    <button
      className={`flex h-11 w-full items-center justify-between rounded-xl border-2 border-gray-200 bg-white/90 backdrop-blur-sm px-4 py-2 text-sm placeholder:text-gray-500 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 disabled:cursor-not-allowed disabled:opacity-50 transition-all duration-300 hover:border-gray-300 hover:shadow-md ${className}`}
      onClick={() => setOpen(!open)}
    >
      {children}
      <ChevronDown className={`h-4 w-4 opacity-50 transition-transform duration-200 ${open ? 'rotate-180' : ''}`} />
    </button>
  );
};

interface SelectValueProps {
  placeholder?: string;
  className?: string;
}

export const SelectValue: React.FC<SelectValueProps> = ({ placeholder, className = '' }) => {
  const context = useContext(SelectContext);
  if (!context) throw new Error('SelectValue must be used within Select');
  
  const { value } = context;

  return (
    <span className={`text-left ${className}`}>
      {value || <span className="text-gray-500">{placeholder}</span>}
    </span>
  );
};

interface SelectContentProps {
  children: React.ReactNode;
  className?: string;
}

export const SelectContent: React.FC<SelectContentProps> = ({ children, className = '' }) => {
  const context = useContext(SelectContext);
  if (!context) throw new Error('SelectContent must be used within Select');
  
  const { open, setOpen } = context;

  if (!open) return null;

  return (
    <>
      <div className="fixed inset-0 z-40" onClick={() => setOpen(false)} />
      <div className={`absolute z-50 min-w-[8rem] overflow-hidden rounded-xl border border-gray-200 bg-white/95 backdrop-blur-xl text-gray-950 shadow-2xl animate-in fade-in-0 zoom-in-95 duration-200 ${className}`}>
        <div className="p-1">
          {children}
        </div>
      </div>
    </>
  );
};

interface SelectItemProps {
  value: string;
  children: React.ReactNode;
  className?: string;
}

export const SelectItem: React.FC<SelectItemProps> = ({ value, children, className = '' }) => {
  const context = useContext(SelectContext);
  if (!context) throw new Error('SelectItem must be used within Select');
  
  const { value: selectedValue, setValue, setOpen } = context;
  const isSelected = selectedValue === value;

  const handleSelect = () => {
    setValue(value);
    setOpen(false);
  };

  return (
    <div
      className={`relative flex w-full cursor-pointer select-none items-center rounded-lg py-2 pl-3 pr-8 text-sm outline-none hover:bg-blue-50 focus:bg-blue-50 transition-colors duration-200 ${isSelected ? 'bg-blue-100 text-blue-900 font-medium' : ''} ${className}`}
      onClick={handleSelect}
    >
      {children}
      {isSelected && (
        <Check className="absolute right-2 h-4 w-4 text-blue-600" />
      )}
    </div>
  );
};