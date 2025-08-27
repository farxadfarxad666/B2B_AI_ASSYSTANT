import React, { useState, useEffect } from 'react';
import { ArrowTrendingUpIcon, ArrowTrendingDownIcon, SparklesIcon } from '@heroicons/react/24/outline';

interface MetricCardProps {
  title: string;
  value: string | number;
  change?: number;
  trend?: string;
  description?: string;
  icon?: React.ReactNode;
  color?: string;
  animated?: boolean;
  subValue?: string;
}

const MetricCard: React.FC<MetricCardProps> = ({ 
  title, 
  value, 
  change, 
  trend, 
  description, 
  icon,
  color = 'from-blue-500 to-indigo-600',
  animated = true,
  subValue
}) => {
  const [displayValue, setDisplayValue] = useState(0);
  const [isVisible, setIsVisible] = useState(false);
  const [isHovered, setIsHovered] = useState(false);

  useEffect(() => {
    const timer = setTimeout(() => setIsVisible(true), 100);
    return () => clearTimeout(timer);
  }, []);

  useEffect(() => {
    if (animated && typeof value === 'number' && isVisible) {
      const duration = 1200;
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
  }, [value, animated, isVisible]);

  const formatDisplayValue = () => {
    if (typeof value === 'string') return value;
    if (typeof value === 'number' && animated) {
      return Math.round(displayValue).toLocaleString();
    }
    return typeof value === 'number' ? value.toLocaleString() : value;
  };

  const getTrendColor = () => {
    if (trend === 'up' || (change && change > 0)) return 'text-emerald-600 bg-emerald-50 border-emerald-200';
    if (trend === 'down' || (change && change < 0)) return 'text-red-600 bg-red-50 border-red-200';
    return 'text-gray-600 bg-gray-50 border-gray-200';
  };

  return (
    <div 
      className={`
        relative bg-white/90 backdrop-blur-xl rounded-2xl p-8 border border-gray-200/50 shadow-xl
        hover:shadow-2xl transition-all duration-500 transform hover:-translate-y-3 hover:scale-105
        ${isVisible ? 'translate-y-0 opacity-100' : 'translate-y-8 opacity-0'}
        group overflow-hidden cursor-pointer
      `}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
    >
      {/* Animated background gradient */}
      <div className={`
        absolute inset-0 bg-gradient-to-br ${color} opacity-0 group-hover:opacity-10 
        transition-all duration-500 scale-110
      `}></div>
      
      {/* Floating particles effect */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        {[...Array(8)].map((_, i) => (
          <div
            key={i}
            className={`
              absolute w-1 h-1 bg-gradient-to-r ${color} rounded-full opacity-20 
              ${isHovered ? 'animate-ping' : 'animate-pulse'}
            `}
            style={{
              left: `${Math.random() * 100}%`,
              top: `${Math.random() * 100}%`,
              animationDelay: `${i * 0.3}s`,
              animationDuration: `${1.5 + Math.random() * 1}s`
            }}
          />
        ))}
      </div>
      
      {/* Header */}
      <div className="flex items-center justify-between mb-6 relative z-10">
        <div className="flex items-center space-x-4">
          {icon && (
            <div className={`
              w-14 h-14 bg-gradient-to-br ${color} rounded-2xl flex items-center justify-center 
              shadow-xl group-hover:scale-110 group-hover:rotate-6 transition-all duration-500
              relative overflow-hidden
            `}>
              <div className="text-white [&>svg]:w-7 [&>svg]:h-7 relative z-10">
                {icon}
              </div>
              {/* Icon glow */}
              <div className="absolute inset-0 bg-white/20 rounded-2xl opacity-0 group-hover:opacity-100 transition-opacity duration-300"></div>
            </div>
          )}
          <div>
            <h4 className="text-sm font-bold text-gray-600 uppercase tracking-wider">{title}</h4>
            {subValue && (
              <p className="text-xs text-gray-500 mt-1 font-medium">{subValue}</p>
            )}
          </div>
        </div>
        
        {change !== undefined && (
          <div className={`
            flex items-center space-x-2 px-4 py-2 rounded-full text-sm font-bold
            transition-all duration-300 transform hover:scale-110 shadow-lg border-2
            ${getTrendColor()}
          `}>
            <span>{change > 0 ? '+' : ''}{change}%</span>
            {change > 0 ? (
              <ArrowTrendingUpIcon className="w-4 h-4" />
            ) : change < 0 ? (
              <ArrowTrendingDownIcon className="w-4 h-4" />
            ) : null}
          </div>
        )}
      </div>
      
      {/* Main value with enhanced effects */}
      <div className="mb-6 relative z-10">
        <div className={`
          text-5xl font-black text-gray-900 transition-all duration-700 leading-none mb-2
          ${animated ? 'transform group-hover:scale-110' : ''}
          bg-gradient-to-r from-gray-900 via-gray-800 to-gray-900 bg-clip-text text-transparent
          drop-shadow-sm
        `}>
          {formatDisplayValue()}
        </div>
        
        {/* Enhanced animated underline */}
        <div className="relative">
          <div className={`
            h-2 bg-gray-200 rounded-full transition-all duration-700 overflow-hidden
            ${isVisible ? 'w-full opacity-100' : 'w-0 opacity-0'}
          `}>
            <div 
              className={`h-full bg-gradient-to-r ${color} rounded-full transition-all duration-1000 ease-out relative overflow-hidden`}
              style={{ width: '100%' }}
            >
              {/* Multiple shimmer effects */}
              <div className="absolute inset-0 bg-gradient-to-r from-transparent via-white/40 to-transparent transform -skew-x-12 animate-pulse"></div>
              <div className="absolute inset-0 bg-gradient-to-r from-white/20 to-transparent opacity-60"></div>
            </div>
          </div>
          
          {/* Glow effect under the bar */}
          <div className={`
            absolute inset-0 bg-gradient-to-r ${color} opacity-0 group-hover:opacity-40 
            transition-opacity duration-500 rounded-full blur-md scale-110
          `}></div>
        </div>
      </div>
      
      {/* Description with enhanced styling */}
      {description && (
        <div className="relative z-10">
          <p className="text-sm text-gray-600 leading-relaxed bg-gray-50/70 backdrop-blur-sm rounded-xl p-4 border border-gray-200/50 group-hover:bg-gray-50 transition-all duration-300">
            <SparklesIcon className="w-4 h-4 inline mr-2 text-gray-400" />
            {description}
          </p>
        </div>
      )}
      
      {/* Hover effect overlay with gradient */}
      <div className={`
        absolute inset-0 bg-gradient-to-br ${color} opacity-0 group-hover:opacity-5 
        transition-all duration-500 pointer-events-none rounded-2xl
      `}></div>
      
      {/* Border glow effect */}
      <div className={`
        absolute inset-0 rounded-2xl border-2 border-transparent bg-gradient-to-r ${color} opacity-0 
        group-hover:opacity-20 transition-opacity duration-500 pointer-events-none
      `} style={{ mask: 'linear-gradient(#fff 0 0) content-box, linear-gradient(#fff 0 0)', maskComposite: 'exclude' }}></div>
    </div>
  );
};

export default MetricCard;