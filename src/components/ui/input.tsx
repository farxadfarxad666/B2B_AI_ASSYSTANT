import React from 'react';
import { cn } from '@/lib/utils';

interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {}

export const Input: React.FC<InputProps> = ({ className = '', ...props }) => {
  return (
    <input
      className={cn(
        "flex h-11 w-full rounded-xl border-2 px-4 py-2 text-sm backdrop-blur-sm",
        "focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500",
        "disabled:cursor-not-allowed disabled:opacity-50 transition-all duration-300",
        "border-input bg-background text-foreground",
        "placeholder:text-gray-500 dark:placeholder:text-gray-400",
        "hover:border-gray-300 focus:border-blue-500",
        "dark:bg-gray-800 dark:border-gray-600 dark:text-white",
        "dark:placeholder:text-gray-300 dark:hover:border-gray-500",
        // Cosmic theme support
        "cosmic:bg-black/30 cosmic:border-cyan-500/30 cosmic:text-cyan-200",
        "cosmic:placeholder:text-cyan-400 cosmic:hover:border-cyan-400",
        "cosmic:focus:border-cyan-400 cosmic:focus:ring-cyan-400",
        className
      )}
      {...props}
    />
  );
};