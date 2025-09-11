import React from 'react';
import { ChartBarIcon, UserGroupIcon, BuildingOffice2Icon, CurrencyDollarIcon, ChartPieIcon } from '@heroicons/react/24/outline';
import { useTheme } from '@/contexts/ThemeContext';
import { cn } from '@/lib/utils';

interface MiniChartData {
  label: string;
  value: number | string;
  percentage?: number;
  color: string;
  subtitle?: string;
}

interface MiniChartProps {
  type: 'bar' | 'pie' | 'donut' | 'metric';
  data: MiniChartData[];
  title?: string;
}

const MiniChart: React.FC<MiniChartProps> = ({ type, data, title }) => {
  const { theme: resolvedTheme } = useTheme();
  
  // Calculate total for pie charts
  const total = type === 'pie' || type === 'donut' 
    ? data.reduce((sum, item) => sum + (typeof item.value === 'number' ? item.value : parseFloat(item.value as string) || 0), 0)
    : 0;

  switch (type) {
    case 'bar':
      return (
        <div className="space-y-2">
          {data.map((item, index) => {
            // Calculate max value for percentage
            const values = data.map(d => typeof d.value === 'number' ? d.value : parseFloat(d.value as string) || 0);
            const maxValue = Math.max(...values);
            const currentValue = typeof item.value === 'number' ? item.value : parseFloat(item.value as string) || 0;
            const percentage = item.percentage || (maxValue > 0 ? (currentValue / maxValue) * 100 : 0);
            
            return (
              <div key={index} className="space-y-1">
                <div className="flex justify-between items-center text-sm">
                  <span className={cn(
                    "font-medium truncate max-w-[150px]",
                    resolvedTheme === 'cosmic' ? "text-cyan-200" : resolvedTheme === 'dark' ? "text-gray-300" : "text-gray-700"
                  )} title={item.label}>
                    {item.label}
                  </span>
                  <span className={cn(
                    "font-semibold ml-2",
                    resolvedTheme === 'cosmic' ? "text-cyan-100" : resolvedTheme === 'dark' ? "text-white" : "text-gray-900"
                  )}>
                    {typeof item.value === 'number' ? item.value.toLocaleString() : item.value}
                  </span>
                </div>
                <div className={cn(
                  "w-full rounded-full h-3",
                  resolvedTheme === 'cosmic' ? "bg-gray-700" : resolvedTheme === 'dark' ? "bg-gray-600" : "bg-gray-200"
                )}>
                  <div 
                    className={`h-3 rounded-full transition-all duration-500 ${item.color}`}
                    style={{ width: `${Math.min(percentage, 100)}%` }}
                  />
                </div>
              </div>
            );
          })}
        </div>
      );

    case 'pie':
      // Simple pie chart visualization using CSS
      const pieSegments = data.map((item, index) => {
        const value = typeof item.value === 'number' ? item.value : parseFloat(item.value as string) || 0;
        const percentage = total > 0 ? (value / total) * 100 : 0;
        return { ...item, percentage };
      });

      return (
        <div className="space-y-3">
          {/* Visual pie representation */}
          <div className="flex justify-center">
            <div className="relative w-32 h-32">
              {/* SVG Pie Chart */}
              <svg className="w-full h-full transform -rotate-90">
                {(() => {
                  let cumulativePercentage = 0;
                  return pieSegments.map((segment, index) => {
                    const startAngle = (cumulativePercentage / 100) * 360;
                    const endAngle = ((cumulativePercentage + segment.percentage) / 100) * 360;
                    cumulativePercentage += segment.percentage;
                    
                    // Create path for pie segment
                    const x1 = 50 + 40 * Math.cos((startAngle * Math.PI) / 180);
                    const y1 = 50 + 40 * Math.sin((startAngle * Math.PI) / 180);
                    const x2 = 50 + 40 * Math.cos((endAngle * Math.PI) / 180);
                    const y2 = 50 + 40 * Math.sin((endAngle * Math.PI) / 180);
                    
                    const largeArcFlag = segment.percentage > 50 ? 1 : 0;
                    
                    const pathData = [
                      `M 50 50`,
                      `L ${x1} ${y1}`,
                      `A 40 40 0 ${largeArcFlag} 1 ${x2} ${y2}`,
                      'Z'
                    ].join(' ');
                    
                    return (
                      <path
                        key={index}
                        d={pathData}
                        className={`${segment.color.replace('bg-', 'fill-')} stroke-white`}
                        strokeWidth="1"
                      />
                    );
                  });
                })()}
              </svg>
            </div>
          </div>
          
          {/* Legend */}
          <div className="space-y-1">
            {pieSegments.slice(0, 5).map((item, index) => (
              <div key={index} className="flex items-center justify-between text-xs">
                <div className="flex items-center space-x-2">
                  <div className={`w-3 h-3 rounded-full ${item.color}`} />
                  <span className="text-gray-700 truncate max-w-[100px]" title={item.label}>
                    {item.label}
                  </span>
                </div>
                <span className="font-medium text-gray-900">
                  {item.percentage.toFixed(1)}%
                </span>
              </div>
            ))}
            {data.length > 5 && (
              <div className="text-xs text-gray-500 italic">
                +{data.length - 5} more items
              </div>
            )}
          </div>
        </div>
      );

    case 'donut':
      return (
        <div className="space-y-3">
          <div className="flex justify-center">
            <div className="relative w-24 h-24">
              <svg className="w-full h-full transform -rotate-90">
                <circle
                  cx="50"
                  cy="50"
                  r="30"
                  fill="none"
                  stroke="#e5e7eb"
                  strokeWidth="20"
                />
                {(() => {
                  let offset = 0;
                  const circumference = 2 * Math.PI * 30;
                  
                  return data.slice(0, 3).map((item, index) => {
                    const value = typeof item.value === 'number' ? item.value : parseFloat(item.value as string) || 0;
                    const percentage = total > 0 ? (value / total) * 100 : 0;
                    const strokeDasharray = `${(percentage / 100) * circumference} ${circumference}`;
                    const strokeDashoffset = -offset;
                    offset += (percentage / 100) * circumference;
                    
                    return (
                      <circle
                        key={index}
                        cx="50"
                        cy="50"
                        r="30"
                        fill="none"
                        className={`${item.color.replace('bg-', 'stroke-')}`}
                        strokeWidth="20"
                        strokeDasharray={strokeDasharray}
                        strokeDashoffset={strokeDashoffset}
                      />
                    );
                  });
                })()}
              </svg>
              <div className="absolute inset-0 flex items-center justify-center">
                <div className="text-center">
                  <div className="text-lg font-bold text-gray-900">{data.length}</div>
                  <div className="text-xs text-gray-500">items</div>
                </div>
              </div>
            </div>
          </div>
          
          {/* Legend */}
          <div className="space-y-1">
            {data.slice(0, 3).map((item, index) => (
              <div key={index} className="flex items-center justify-between text-xs">
                <div className="flex items-center space-x-2">
                  <div className={`w-3 h-3 rounded-full ${item.color}`} />
                  <span className="text-gray-700">{item.label}</span>
                </div>
                <span className="font-medium text-gray-900">
                  {typeof item.value === 'number' ? item.value.toLocaleString() : item.value}
                </span>
              </div>
            ))}
          </div>
        </div>
      );

    case 'metric':
      return (
        <div className="grid grid-cols-2 gap-3">
          {data.slice(0, 4).map((item, index) => (
            <div key={index} className={cn(
              "rounded-lg p-3 border",
              resolvedTheme === 'cosmic' 
                ? "bg-gray-800/50 border-cyan-500/20" 
                : resolvedTheme === 'dark' 
                ? "bg-gray-700 border-gray-600" 
                : "bg-gray-50 border-gray-200"
            )}>
              <div className={cn(
                "text-xs mb-1",
                resolvedTheme === 'cosmic' ? "text-cyan-200/70" : resolvedTheme === 'dark' ? "text-gray-400" : "text-gray-600"
              )}>{item.label}</div>
              <div className={cn(
                "text-lg font-bold",
                resolvedTheme === 'cosmic' ? "cosmic-text" : resolvedTheme === 'dark' ? "text-white" : "text-gray-900"
              )}>
                {typeof item.value === 'number' ? item.value.toLocaleString() : item.value}
              </div>
              {item.subtitle && (
                <div className={cn(
                  "text-xs mt-1",
                  resolvedTheme === 'cosmic' ? "text-cyan-200/60" : resolvedTheme === 'dark' ? "text-gray-500" : "text-gray-500"
                )}>{item.subtitle}</div>
              )}
            </div>
          ))}
        </div>
      );

    default:
      return null;
  }
};

export default MiniChart;