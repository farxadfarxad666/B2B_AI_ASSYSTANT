import React, { useState, useEffect } from 'react';

interface CircularProgressChartProps {
  title: string;
  percentage: number;
  label: string;
  color?: string;
  size?: number;
  showPercentage?: boolean;
  strokeWidth?: number;
}

const CircularProgressChart: React.FC<CircularProgressChartProps> = ({
  title,
  percentage,
  label,
  color = 'from-blue-500 to-purple-600',
  size = 120,
  showPercentage = true,
  strokeWidth = 8
}) => {
  const [animatedPercentage, setAnimatedPercentage] = useState(0);
  const [isVisible, setIsVisible] = useState(false);

  useEffect(() => {
    const timer = setTimeout(() => setIsVisible(true), 200);
    return () => clearTimeout(timer);
  }, []);

  useEffect(() => {
    if (isVisible) {
      const duration = 1500;
      const steps = 60;
      const stepValue = percentage / steps;
      const stepTime = duration / steps;
      
      let currentStep = 0;
      const timer = setInterval(() => {
        currentStep++;
        setAnimatedPercentage(Math.min(currentStep * stepValue, percentage));
        
        if (currentStep >= steps) {
          clearInterval(timer);
          setAnimatedPercentage(percentage);
        }
      }, stepTime);
      
      return () => clearInterval(timer);
    }
  }, [percentage, isVisible]);

  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const strokeDasharray = circumference;
  const strokeDashoffset = circumference - (animatedPercentage / 100) * circumference;

  return (
    <div className={`
      relative bg-white/90 backdrop-blur-xl rounded-2xl p-6 border border-gray-200/50 shadow-xl
      hover:shadow-2xl transition-all duration-500 transform hover:-translate-y-2 hover:scale-105
      ${isVisible ? 'translate-y-0 opacity-100' : 'translate-y-8 opacity-0'}
      group overflow-hidden
    `}>
      {/* Background gradient effect */}
      <div className={`absolute inset-0 bg-gradient-to-br ${color} opacity-0 group-hover:opacity-5 transition-opacity duration-500`}></div>
      
      {/* Title */}
      <h4 className="text-sm font-semibold text-gray-600 uppercase tracking-wider mb-4 text-center relative z-10">
        {title}
      </h4>
      
      {/* Circular Progress */}
      <div className="flex items-center justify-center relative z-10">
        <div className="relative" style={{ width: size, height: size }}>
          {/* Background circle */}
          <svg
            width={size}
            height={size}
            className="transform -rotate-90"
          >
            <circle
              cx={size / 2}
              cy={size / 2}
              r={radius}
              stroke="currentColor"
              strokeWidth={strokeWidth}
              fill="none"
              className="text-gray-200"
            />
            {/* Progress circle with gradient */}
            <defs>
              <linearGradient id={`gradient-${title}`} x1="0%" y1="0%" x2="100%" y2="100%">
                <stop offset="0%" className={`text-${color.split('-')[1]}-400`} stopColor="currentColor" />
                <stop offset="100%" className={`text-${color.split('-')[3]}-600`} stopColor="currentColor" />
              </linearGradient>
            </defs>
            <circle
              cx={size / 2}
              cy={size / 2}
              r={radius}
              stroke={`url(#gradient-${title})`}
              strokeWidth={strokeWidth}
              fill="none"
              strokeDasharray={strokeDasharray}
              strokeDashoffset={strokeDashoffset}
              strokeLinecap="round"
              className="transition-all duration-1000 ease-out drop-shadow-lg"
              style={{
                filter: 'drop-shadow(0 4px 8px rgba(0, 0, 0, 0.1))'
              }}
            />
          </svg>
          
          {/* Center content */}
          <div className="absolute inset-0 flex flex-col items-center justify-center">
            {showPercentage && (
              <div className="text-2xl font-black text-gray-900 mb-1">
                {Math.round(animatedPercentage)}%
              </div>
            )}
            <div className="text-xs font-semibold text-gray-600 text-center">
              {label}
            </div>
          </div>
          
          {/* Glow effect */}
          <div className={`
            absolute inset-0 rounded-full bg-gradient-to-r ${color} opacity-0 group-hover:opacity-20 
            transition-opacity duration-500 blur-xl scale-110
          `}></div>
        </div>
      </div>
      
      {/* Percentage text for non-percentage mode */}
      {!showPercentage && (
        <div className="text-center mt-4 relative z-10">
          <div className="text-3xl font-black text-gray-900">
            {typeof value === 'number' ? Math.round(displayValue).toLocaleString() : value}
          </div>
        </div>
      )}
    </div>
  );
};

export default CircularProgressChart;