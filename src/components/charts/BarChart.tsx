import React, { useState, useEffect } from 'react';

interface BarChartData {
  name: string;
  value: number;
  percentage: number;
}

interface BarChartProps {
  data: BarChartData[];
  maxValue: number;
  color?: string;
  formatValue?: (value: number) => string;
  showValues?: boolean;
}

const BarChart: React.FC<BarChartProps> = ({
  data,
  maxValue,
  color = 'from-blue-500 to-purple-600',
  formatValue = (value) => value.toLocaleString(),
  showValues = true
}) => {
  const [animatedData, setAnimatedData] = useState<BarChartData[]>([]);
  const [isVisible, setIsVisible] = useState(false);

  const colors = [
    'from-blue-400 to-blue-600',
    'from-green-400 to-green-600',
    'from-purple-400 to-purple-600',
    'from-orange-400 to-orange-600',
    'from-pink-400 to-pink-600',
    'from-indigo-400 to-indigo-600',
    'from-teal-400 to-teal-600',
    'from-red-400 to-red-600'
  ];

  useEffect(() => {
    const timer = setTimeout(() => setIsVisible(true), 200);
    return () => clearTimeout(timer);
  }, []);

  useEffect(() => {
    if (isVisible && data.length > 0) {
      const duration = 1200;
      const steps = 60;
      const stepTime = duration / steps;
      
      let currentStep = 0;
      const timer = setInterval(() => {
        currentStep++;
        const progress = Math.min(currentStep / steps, 1);
        
        setAnimatedData(data.map(item => ({
          ...item,
          value: item.value * progress,
          percentage: item.percentage * progress
        })));
        
        if (currentStep >= steps) {
          clearInterval(timer);
          setAnimatedData(data);
        }
      }, stepTime);
      
      return () => clearInterval(timer);
    }
  }, [data, isVisible]);

  return (
    <div className="space-y-4">
      {animatedData.map((item, index) => {
        const barColor = colors[index % colors.length];
        const percentage = maxValue > 0 ? (item.value / maxValue) * 100 : 0;
        
        return (
          <div key={index} className="group">
            <div className="flex justify-between items-center mb-2">
              <span className="text-sm font-semibold text-gray-700 truncate pr-2 group-hover:text-gray-900 transition-colors duration-200">
                {item.name}
              </span>
              {showValues && (
                <div className="text-right">
                  <span className="text-sm font-bold text-gray-900">
                    {formatValue(item.value)}
                  </span>
                  <div className="text-xs text-gray-500">
                    {item.percentage?.toFixed(1)}%
                  </div>
                </div>
              )}
            </div>
            
            {/* Enhanced progress bar */}
            <div className="relative">
              <div className="w-full bg-gray-200 rounded-full h-3 overflow-hidden shadow-inner">
                <div 
                  className={`h-full bg-gradient-to-r ${barColor} transition-all duration-1000 ease-out relative overflow-hidden shadow-lg`}
                  style={{ width: `${percentage}%` }}
                >
                  {/* Shimmer effect */}
                  <div className="absolute inset-0 bg-gradient-to-r from-transparent via-white/30 to-transparent transform -skew-x-12 animate-pulse"></div>
                  
                  {/* Glow effect */}
                  <div className="absolute inset-0 bg-gradient-to-r from-white/20 to-transparent opacity-50"></div>
                </div>
              </div>
              
              {/* Hover glow */}
              <div className={`
                absolute inset-0 bg-gradient-to-r ${barColor} opacity-0 group-hover:opacity-30 
                transition-opacity duration-300 rounded-full blur-sm scale-110
              `}></div>
            </div>
          </div>
        );
      })}
    </div>
  );
};

export default BarChart;