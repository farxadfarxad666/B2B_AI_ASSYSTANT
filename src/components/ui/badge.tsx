import React from 'react';

interface BadgeProps {
  variant?: 'default' | 'secondary' | 'destructive' | 'outline' | 'success';
  className?: string;
  children: React.ReactNode;
}

export const Badge: React.FC<BadgeProps> = ({ 
  variant = 'default', 
  className = '', 
  children 
}) => {
  const variants = {
    default: 'bg-gradient-to-r from-blue-100 to-blue-200 text-blue-800 border border-blue-300',
    secondary: 'bg-gradient-to-r from-gray-100 to-gray-200 text-gray-800 border border-gray-300',
    destructive: 'bg-gradient-to-r from-red-100 to-red-200 text-red-800 border border-red-300',
    outline: 'border-2 border-gray-300 text-gray-700 bg-white/80 backdrop-blur-sm',
    success: 'bg-gradient-to-r from-green-100 to-green-200 text-green-800 border border-green-300'
  };

  return (
    <span className={`inline-flex items-center rounded-full px-3 py-1 text-xs font-semibold transition-all duration-200 hover:scale-105 ${variants[variant]} ${className}`}>
      {children}
    </span>
  );
};