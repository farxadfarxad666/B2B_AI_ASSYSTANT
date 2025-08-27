import React, { useState, useEffect } from 'react';
import { ArrowTrendingUpIcon, ArrowTrendingDownIcon } from '@heroicons/react/24/outline';

interface AnimatedKPICardProps {
  title: string;
  value: string | number;
  change?: number;
  trend?: string;
  description?: string;
  icon?: React.ReactNode;
  color?: string;
  animated?: boolean;
}

const AnimatedKPICard: React.FC<AnimatedKPICardProps> = ({ 
  title, 
  value, 
  change, 
  trend, 
  description, 
  icon,
  color = 'from-blue-500 to-indigo-600',
  animated = true 
}) => {
  const [displayValue, setDisplayValue] = useState(0);
  const [isVisible, setIsVisible] = useState(false);

  useEffect(() => {
    setIsVisible(true);
    
    if (animated && typeof value === 'number') {
      // Animate the number if it's numeric
      const duration = 1000;
      const steps = 60;
      const stepValue = value / steps;
      const stepTime = duration / steps;
      
      let currentStep = 0;
      const timer = setInterval(() => {
        currentStep++;
        setDisplayValue(Math.min(currentStep * stepValue, value));
        
        if (currentStep >= steps) {
          clearInterval(timer);
          setDisplayValue(value);
        }
      }, stepTime);
      
      return () => clearInterval(timer);
    } else {
      setDisplayValue(value as number);
    }
  }, [value, animated]);

  const formatDisplayValue = () => {
    if (typeof value === 'string') return value;
    if (typeof value === 'number' && animated) {
      return Math.round(displayValue).toLocaleString();
    }
    return typeof value === 'number' ? value.toLocaleString() : value;
  };

  return (
    <div className={`
      relative bg-white rounded-xl p-6 border border-gray-200 shadow-sm 
      hover:shadow-lg transition-all duration-300 transform hover:-translate-y-1
      ${isVisible ? 'translate-y-0 opacity-100' : 'translate-y-4 opacity-0'}
      group overflow-hidden
    `}>
      {/* Background gradient effect */}
      <div className={`absolute top-0 right-0 w-20 h-20 bg-gradient-to-br ${color} opacity-5 rounded-full transform translate-x-6 -translate-y-6 group-hover:scale-110 transition-transform duration-300`}></div>
      
      {/* Header with icon and change indicator */}
      <div className="flex items-center justify-between mb-3 relative z-10">
        <div className="flex items-center space-x-2">
          {icon && (
            <div className={`w-8 h-8 bg-gradient-to-br ${color} rounded-lg flex items-center justify-center`}>
              <div className="text-white [&>svg]:w-4 [&>svg]:h-4">
                {icon}
              </div>
            </div>
          )}
          <h4 className="text-sm font-medium text-gray-600">{title}</h4>
        </div>
        
        {change !== undefined && (
          <div className={`
            flex items-center space-x-1 px-3 py-1 rounded-full text-xs font-medium
            transition-all duration-200 transform hover:scale-105
            ${change > 0 ? 'bg-green-100 text-green-700 hover:bg-green-200' : 
              change < 0 ? 'bg-red-100 text-red-700 hover:bg-red-200' : 
              'bg-gray-100 text-gray-700 hover:bg-gray-200'}
          `}>
            <span>{change > 0 ? '+' : ''}{change}%</span>
            {change > 0 ? (
              <ArrowTrendingUpIcon className="w-3 h-3" />
            ) : change < 0 ? (
              <ArrowTrendingDownIcon className="w-3 h-3" />
            ) : null}
          </div>
        )}
      </div>
      
      {/* Main value */}
      <div className="mb-2 relative z-10">
        <div className={`
          text-3xl font-bold text-gray-900 transition-all duration-500
          ${animated ? 'transform hover:scale-105' : ''}
        `}>
          {formatDisplayValue()}
        </div>
        
        {/* Animated underline */}
        <div className={`
          h-1 bg-gradient-to-r ${color} rounded-full mt-2 transition-all duration-500
          ${isVisible ? 'w-full' : 'w-0'}
        `}></div>
      </div>
      
      {/* Description */}
      {description && (
        <p className="text-xs text-gray-500 relative z-10 leading-relaxed">
          {description}
        </p>
      )}
    </div>
  );
};

export default AnimatedKPICard;