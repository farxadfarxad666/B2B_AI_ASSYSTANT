import React, { useState, useEffect } from 'react';

interface DonutChartData {
  name: string;
  value: number;
  percentage: number;
}

interface DonutChartProps {
  data: DonutChartData[];
  centerText: string;
  centerValue: string;
  size?: number;
  strokeWidth?: number;
}

const DonutChart: React.FC<DonutChartProps> = ({
  data,
  centerText,
  centerValue,
  size = 200,
  strokeWidth = 20
}) => {
  const [animatedData, setAnimatedData] = useState<DonutChartData[]>([]);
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

  const solidColors = [
    '#3B82F6', '#10B981', '#8B5CF6', '#F97316',
    '#EC4899', '#6366F1', '#14B8A6', '#EF4444'
  ];

  useEffect(() => {
    const timer = setTimeout(() => setIsVisible(true), 300);
    return () => clearTimeout(timer);
  }, []);

  useEffect(() => {
    if (isVisible && data.length > 0) {
      const duration = 1500;
      const steps = 60;
      const stepTime = duration / steps;
      
      let currentStep = 0;
      const timer = setInterval(() => {
        currentStep++;
        const progress = Math.min(currentStep / steps, 1);
        
        setAnimatedData(data.map(item => ({
          ...item,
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

  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  
  let cumulativePercentage = 0;

  return (
    <div className="flex flex-col lg:flex-row items-center justify-center lg:space-x-8 space-y-4 lg:space-y-0">
      {/* Donut Chart */}
      <div className="relative flex-shrink-0" style={{ width: size, height: size }}>
        <svg width={size} height={size} className="transform -rotate-90">
          {/* Background circle */}
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            stroke="#E5E7EB"
            strokeWidth={strokeWidth}
            fill="none"
          />
          
          {/* Data segments */}
          {animatedData.map((item, index) => {
            const segmentPercentage = item.percentage;
            const strokeDasharray = `${(segmentPercentage / 100) * circumference} ${circumference}`;
            const strokeDashoffset = -((cumulativePercentage / 100) * circumference);
            
            cumulativePercentage += segmentPercentage;
            
            return (
              <circle
                key={index}
                cx={size / 2}
                cy={size / 2}
                r={radius}
                stroke={solidColors[index % solidColors.length]}
                strokeWidth={strokeWidth}
                fill="none"
                strokeDasharray={strokeDasharray}
                strokeDashoffset={strokeDashoffset}
                strokeLinecap="round"
                className="transition-all duration-500 ease-out drop-shadow-lg"
                style={{
                  filter: 'drop-shadow(0 2px 4px rgba(0, 0, 0, 0.1))'
                }}
              />
            );
          })}
        </svg>
        
        {/* Center content */}
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <div className="text-2xl font-black text-gray-900 mb-1">
            {centerValue}
          </div>
          <div className="text-xs font-semibold text-gray-600 uppercase tracking-wider">
            {centerText}
          </div>
        </div>
        
        {/* Glow effect */}
        <div className="absolute inset-0 rounded-full bg-gradient-to-r from-blue-400/20 to-purple-400/20 opacity-0 group-hover:opacity-100 transition-opacity duration-500 blur-xl scale-110"></div>
      </div>
      
      {/* Legend */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-1 gap-2 w-full lg:max-w-xs">
        {data.slice(0, 10).map((item, index) => (
          <div key={index} className="flex items-center justify-between p-2 bg-gray-50/80 backdrop-blur-sm rounded-lg border border-gray-200/50 hover:shadow-md transition-all duration-300">
            <div className="flex items-center space-x-2">
              <div 
                className="w-3 h-3 rounded-full shadow-sm flex-shrink-0"
                style={{ backgroundColor: solidColors[index % solidColors.length] }}
              />
              <span className="text-xs font-medium text-gray-700 truncate max-w-[100px]">
                {item.name}
              </span>
            </div>
            <div className="text-right">
              <div className="text-xs font-bold text-gray-900">{item.percentage.toFixed(1)}%</div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export default DonutChart;