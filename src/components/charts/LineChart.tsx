import React, { useState, useEffect } from 'react';

interface LineChartData {
  name: string;
  value: number;
  date?: string;
}

interface LineChartProps {
  data: LineChartData[];
  color?: string;
  height?: number;
  showDots?: boolean;
  showArea?: boolean;
  formatValue?: (value: number) => string;
}

const LineChart: React.FC<LineChartProps> = ({
  data,
  color = 'from-blue-500 to-purple-600',
  height = 200,
  showDots = true,
  showArea = true,
  formatValue = (value) => value.toLocaleString()
}) => {
  const [animatedData, setAnimatedData] = useState<LineChartData[]>([]);
  const [isVisible, setIsVisible] = useState(false);

  useEffect(() => {
    const timer = setTimeout(() => setIsVisible(true), 200);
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
          value: item.value * progress
        })));
        
        if (currentStep >= steps) {
          clearInterval(timer);
          setAnimatedData(data);
        }
      }, stepTime);
      
      return () => clearInterval(timer);
    }
  }, [data, isVisible]);

  if (animatedData.length === 0) return null;

  const maxValue = Math.max(...data.map(d => d.value));
  const minValue = Math.min(...data.map(d => d.value));
  const valueRange = maxValue - minValue || 1;
  
  const width = 400;
  const padding = 40;
  const chartWidth = width - padding * 2;
  const chartHeight = height - padding * 2;

  // Calculate points
  const points = animatedData.map((item, index) => {
    const x = padding + (index / (animatedData.length - 1)) * chartWidth;
    const y = padding + chartHeight - ((item.value - minValue) / valueRange) * chartHeight;
    return { x, y, value: item.value, name: item.name };
  });

  // Create path for line
  const linePath = points.reduce((path, point, index) => {
    return path + (index === 0 ? `M ${point.x} ${point.y}` : ` L ${point.x} ${point.y}`);
  }, '');

  // Create path for area
  const areaPath = linePath + 
    ` L ${points[points.length - 1].x} ${height - padding}` +
    ` L ${padding} ${height - padding} Z`;

  return (
    <div className="bg-white/90 backdrop-blur-xl rounded-2xl p-6 border border-gray-200/50 shadow-xl">
      <svg width={width} height={height} className="overflow-visible">
        {/* Grid lines */}
        <defs>
          <linearGradient id={`lineGradient-${color}`} x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="#3B82F6" />
            <stop offset="100%" stopColor="#8B5CF6" />
          </linearGradient>
          <linearGradient id={`areaGradient-${color}`} x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stopColor="#3B82F6" stopOpacity="0.3" />
            <stop offset="100%" stopColor="#8B5CF6" stopOpacity="0.1" />
          </linearGradient>
        </defs>
        
        {/* Grid */}
        {[...Array(5)].map((_, i) => (
          <line
            key={i}
            x1={padding}
            y1={padding + (i * chartHeight) / 4}
            x2={width - padding}
            y2={padding + (i * chartHeight) / 4}
            stroke="#E5E7EB"
            strokeWidth="1"
            opacity="0.5"
          />
        ))}
        
        {/* Area fill */}
        {showArea && (
          <path
            d={areaPath}
            fill={`url(#areaGradient-${color})`}
            className="transition-all duration-1000 ease-out"
          />
        )}
        
        {/* Line */}
        <path
          d={linePath}
          fill="none"
          stroke={`url(#lineGradient-${color})`}
          strokeWidth="3"
          strokeLinecap="round"
          strokeLinejoin="round"
          className="transition-all duration-1000 ease-out drop-shadow-sm"
        />
        
        {/* Data points */}
        {showDots && points.map((point, index) => (
          <g key={index}>
            {/* Glow effect */}
            <circle
              cx={point.x}
              cy={point.y}
              r="8"
              fill={`url(#lineGradient-${color})`}
              opacity="0.3"
              className="animate-pulse"
            />
            {/* Main dot */}
            <circle
              cx={point.x}
              cy={point.y}
              r="4"
              fill="white"
              stroke={`url(#lineGradient-${color})`}
              strokeWidth="3"
              className="transition-all duration-300 hover:r-6 cursor-pointer drop-shadow-lg"
            />
            
            {/* Tooltip on hover */}
            <g className="opacity-0 hover:opacity-100 transition-opacity duration-200">
              <rect
                x={point.x - 30}
                y={point.y - 35}
                width="60"
                height="25"
                fill="rgba(0, 0, 0, 0.8)"
                rx="4"
              />
              <text
                x={point.x}
                y={point.y - 20}
                textAnchor="middle"
                fill="white"
                fontSize="10"
                fontWeight="bold"
              >
                {formatValue(point.value)}
              </text>
            </g>
          </g>
        ))}
      </svg>
      
      {/* X-axis labels */}
      <div className="flex justify-between mt-4 px-10">
        {data.map((item, index) => (
          <span key={index} className="text-xs font-medium text-gray-600">
            {item.name}
          </span>
        ))}
      </div>
    </div>
  );
};

export default LineChart;