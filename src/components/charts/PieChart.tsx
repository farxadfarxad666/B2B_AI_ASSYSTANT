import React, { useState, useEffect } from 'react';

interface PieChartData {
  name: string;
  value: number;
  percentage: number;
  color?: string;
}

interface PieChartProps {
  data: PieChartData[];
  size?: number;
  showLegend?: boolean;
  centerText?: string;
  centerValue?: string;
}

const PieChart: React.FC<PieChartProps> = ({
  data,
  size = 200,
  showLegend = true,
  centerText,
  centerValue
}) => {
  const [animatedData, setAnimatedData] = useState<PieChartData[]>([]);
  const [isVisible, setIsVisible] = useState(false);

  const defaultColors = [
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

  const createPieSlice = (percentage: number, startAngle: number, color: string, index: number) => {
    const angle = (percentage / 100) * 360;
    const endAngle = startAngle + angle;
    const largeArcFlag = angle > 180 ? 1 : 0;
    
    const radius = size / 2 - 10;
    const centerX = size / 2;
    const centerY = size / 2;
    
    const startX = centerX + radius * Math.cos((startAngle * Math.PI) / 180);
    const startY = centerY + radius * Math.sin((startAngle * Math.PI) / 180);
    const endX = centerX + radius * Math.cos((endAngle * Math.PI) / 180);
    const endY = centerY + radius * Math.sin((endAngle * Math.PI) / 180);
    
    const pathData = [
      `M ${centerX} ${centerY}`,
      `L ${startX} ${startY}`,
      `A ${radius} ${radius} 0 ${largeArcFlag} 1 ${endX} ${endY}`,
      'Z'
    ].join(' ');
    
    return (
      <path
        key={index}
        d={pathData}
        fill={color}
        stroke="white"
        strokeWidth="2"
        className="transition-all duration-300 hover:opacity-80 cursor-pointer drop-shadow-lg"
        style={{
          filter: 'drop-shadow(0 2px 4px rgba(0, 0, 0, 0.1))'
        }}
      />
    );
  };

  let currentAngle = 0;

  return (
    <div className={`flex items-center justify-center space-x-8 ${showLegend ? '' : 'justify-center'}`}>
      {/* Pie Chart */}
      <div className="relative group" style={{ width: size, height: size }}>
        <svg width={size} height={size} className="transform hover:scale-105 transition-transform duration-300">
          {animatedData.map((item, index) => {
            const slice = createPieSlice(
              item.percentage, 
              currentAngle, 
              item.color || defaultColors[index % defaultColors.length],
              index
            );
            currentAngle += (item.percentage / 100) * 360;
            return slice;
          })}
        </svg>
        
        {/* Center content for donut style */}
        {centerText && centerValue && (
          <div className="absolute inset-0 flex flex-col items-center justify-center">
            <div className="text-2xl font-black text-gray-900 mb-1">
              {centerValue}
            </div>
            <div className="text-xs font-semibold text-gray-600 uppercase tracking-wider">
              {centerText}
            </div>
          </div>
        )}
        
        {/* Glow effect */}
        <div className="absolute inset-0 rounded-full bg-gradient-to-r from-blue-400/20 to-purple-400/20 opacity-0 group-hover:opacity-100 transition-opacity duration-500 blur-xl scale-110"></div>
      </div>
      
      {/* Enhanced Legend */}
      {showLegend && (
        <div className="space-y-3 max-w-xs">
          {data.map((item, index) => (
            <div key={index} className="flex items-center justify-between p-4 bg-white/80 backdrop-blur-sm rounded-xl border border-gray-200/50 shadow-sm hover:shadow-lg transition-all duration-300 transform hover:scale-105 group">
              <div className="flex items-center space-x-3">
                <div 
                  className="w-5 h-5 rounded-full shadow-md group-hover:scale-110 transition-transform duration-200"
                  style={{ backgroundColor: item.color || defaultColors[index % defaultColors.length] }}
                />
                <span className="text-sm font-semibold text-gray-700 group-hover:text-gray-900 transition-colors duration-200">
                  {item.name}
                </span>
              </div>
              <div className="text-right">
                <div className="text-sm font-bold text-gray-900">{item.percentage.toFixed(1)}%</div>
                <div className="text-xs text-gray-500">{item.value.toLocaleString()}</div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default PieChart;