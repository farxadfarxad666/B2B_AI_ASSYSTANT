import React, { useState, useEffect } from 'react';
import { ArrowTrendingUpIcon, ArrowTrendingDownIcon, SparklesIcon } from '@heroicons/react/24/outline';

interface AnimatedKPICardProps {
  title: string;
  value: string | number;
  change?: number;
  trend?: string;
  description?: string;
  icon?: React.ReactNode;
  color?: string;
  animated?: boolean;
  subValue?: string;
  showProgress?: boolean;
  progressValue?: number;
}

const AnimatedKPICard: React.FC<AnimatedKPICardProps> = ({ 
  title, 
  value, 
  change, 
  trend, 
  description, 
  icon,
  color = 'from-blue-500 to-indigo-600',
  animated = true,
  subValue,
  showProgress = false,
  progressValue = 0
}) => {
  const [displayValue, setDisplayValue] = useState(0);
  const [isVisible, setIsVisible] = useState(false);
  const [currentProgress, setCurrentProgress] = useState(0);

  useEffect(() => {
    const timer = setTimeout(() => setIsVisible(true), 100);
    return () => clearTimeout(timer);
  }, []);

  useEffect(() => {
    if (animated && typeof value === 'number' && isVisible) {
      // Animate the number if it's numeric
      const duration = 1500;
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

  useEffect(() => {
    if (showProgress && isVisible) {
      const timer = setTimeout(() => {
        setCurrentProgress(progressValue);
      }, 300);
      return () => clearTimeout(timer);
    }
  }, [showProgress, progressValue, isVisible]);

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
    <div className={`
      relative bg-white/90 backdrop-blur-xl rounded-2xl p-8 border border-gray-200/50 shadow-xl
      hover:shadow-2xl transition-all duration-500 transform hover:-translate-y-2 hover:scale-105
      ${isVisible ? 'translate-y-0 opacity-100' : 'translate-y-8 opacity-0'}
      group overflow-hidden
    `}>
      {/* Animated background gradient */}
      <div className={`absolute inset-0 bg-gradient-to-br ${color} opacity-0 group-hover:opacity-5 transition-opacity duration-500`}></div>
      
      {/* Floating particles effect */}
      <div className="absolute inset-0 overflow-hidden">
        {[...Array(6)].map((_, i) => (
          <div
            key={i}
            className={`absolute w-1 h-1 bg-gradient-to-r ${color} rounded-full opacity-20 animate-pulse`}
            style={{
              left: `${Math.random() * 100}%`,
              top: `${Math.random() * 100}%`,
              animationDelay: `${i * 0.5}s`,
              animationDuration: `${2 + Math.random() * 2}s`
            }}
          />
        ))}
      </div>
      
      {/* Header with icon and change indicator */}
      <div className="flex items-center justify-between mb-6 relative z-10">
        <div className="flex items-center space-x-3">
          {icon && (
            <div className={`w-12 h-12 bg-gradient-to-br ${color} rounded-xl flex items-center justify-center shadow-lg group-hover:scale-110 group-hover:rotate-3 transition-all duration-300`}>
              <div className="text-white [&>svg]:w-6 [&>svg]:h-6">
                {icon}
              </div>
            </div>
          )}
          <div>
            <h4 className="text-sm font-semibold text-gray-600 uppercase tracking-wider">{title}</h4>
            {subValue && (
              <p className="text-xs text-gray-500 mt-1">{subValue}</p>
            )}
          </div>
        </div>
        
        {change !== undefined && (
          <div className={`
            flex items-center space-x-2 px-4 py-2 rounded-full text-sm font-bold
            transition-all duration-300 transform hover:scale-110 shadow-lg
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
      
      {/* Main value with enhanced typography */}
      <div className="mb-4 relative z-10">
        <div className={`
          text-4xl font-black text-gray-900 transition-all duration-700 leading-none
          ${animated ? 'transform hover:scale-110' : ''}
          bg-gradient-to-r from-gray-900 to-gray-700 bg-clip-text text-transparent
        `}>
          {formatDisplayValue()}
        </div>
        
        {/* Animated progress bar */}
        <div className={`
          h-1.5 bg-gray-200 rounded-full mt-4 overflow-hidden transition-all duration-700
          ${isVisible ? 'w-full opacity-100' : 'w-0 opacity-0'}
        `}>
          <div 
            className={`h-full bg-gradient-to-r ${color} rounded-full transition-all duration-1000 ease-out relative overflow-hidden`}
            style={{ width: showProgress ? `${currentProgress}%` : '100%' }}
          >
            {/* Shimmer effect */}
            <div className="absolute inset-0 bg-gradient-to-r from-transparent via-white/30 to-transparent transform -skew-x-12 animate-pulse"></div>
          </div>
        </div>
      </div>
      
      {/* Description with enhanced styling */}
      {description && (
        <div className="relative z-10">
          <p className="text-sm text-gray-600 leading-relaxed bg-gray-50/50 rounded-lg p-3 border border-gray-200/50">
            {description}
          </p>
        </div>
      )}
      
      {/* Hover effect overlay */}
      <div className="absolute inset-0 bg-gradient-to-r from-white/0 via-white/5 to-white/0 opacity-0 group-hover:opacity-100 transition-opacity duration-500 pointer-events-none"></div>
    </div>
  );
};

export default AnimatedKPICard;