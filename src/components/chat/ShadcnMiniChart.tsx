import React from 'react';
import { 
  Bar, 
  BarChart, 
  Line, 
  LineChart, 
  Pie, 
  PieChart, 
  Cell,
  ResponsiveContainer,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid
} from 'recharts';
import {
  ChartConfig,
  ChartContainer,
  ChartTooltip,
  ChartTooltipContent,
} from '../ui/chart';
import { cn } from '@/lib/utils';
import { useTheme } from '@/contexts/ThemeContext';

interface MiniChartData {
  label: string;
  value: number | string;
  percentage?: number;
  color?: string;
  subtitle?: string;
}

interface ShadcnMiniChartProps {
  type: 'bar' | 'pie' | 'donut' | 'metric' | 'line' | 'area';
  data: MiniChartData[];
  title?: string;
  className?: string;
  height?: number;
}

export const ShadcnMiniChart: React.FC<ShadcnMiniChartProps> = ({ 
  type, 
  data, 
  title,
  className,
  height = 200 
}) => {
  const { theme: resolvedTheme } = useTheme();
  
  // Define color palette based on theme
  const colorPalette = resolvedTheme === 'cosmic' 
    ? ['#06b6d4', '#8b5cf6', '#ec4899', '#f59e0b', '#10b981', '#6366f1']
    : resolvedTheme === 'dark'
    ? ['#3b82f6', '#8b5cf6', '#ec4899', '#f59e0b', '#10b981', '#6366f1']
    : ['#3b82f6', '#8b5cf6', '#ec4899', '#f59e0b', '#10b981', '#6366f1'];

  // Prepare data for Recharts
  const chartData = data.map((item, index) => ({
    name: item.label,
    value: typeof item.value === 'number' ? item.value : parseFloat(item.value as string) || 0,
    fill: colorPalette[index % colorPalette.length],
  }));

  // Generate chart config
  const chartConfig: ChartConfig = data.reduce((acc, item, index) => {
    acc[item.label] = {
      label: item.label,
      color: colorPalette[index % colorPalette.length],
    };
    return acc;
  }, {} as ChartConfig);

  // Calculate total for pie charts
  const total = type === 'pie' || type === 'donut' 
    ? chartData.reduce((sum, item) => sum + item.value, 0)
    : 0;

  const renderChart = () => {
    switch (type) {
      case 'bar':
        return (
          <ChartContainer config={chartConfig} className="h-full w-full">
            <BarChart data={chartData} margin={{ top: 10, right: 10, bottom: 20, left: 10 }}>
              <CartesianGrid strokeDasharray="3 3" className="stroke-muted/30" />
              <XAxis 
                dataKey="name" 
                tick={{ fontSize: 10 }} 
                angle={-45}
                textAnchor="end"
                height={60}
                className="text-muted-foreground"
              />
              <YAxis 
                tick={{ fontSize: 10 }}
                className="text-muted-foreground"
              />
              <ChartTooltip content={<ChartTooltipContent />} />
              <Bar dataKey="value" radius={[4, 4, 0, 0]}>
                {chartData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={entry.fill} />
                ))}
              </Bar>
            </BarChart>
          </ChartContainer>
        );

      case 'line':
        return (
          <ChartContainer config={chartConfig} className="h-full w-full">
            <LineChart data={chartData} margin={{ top: 10, right: 10, bottom: 20, left: 10 }}>
              <CartesianGrid strokeDasharray="3 3" className="stroke-muted/30" />
              <XAxis 
                dataKey="name" 
                tick={{ fontSize: 10 }}
                className="text-muted-foreground"
              />
              <YAxis 
                tick={{ fontSize: 10 }}
                className="text-muted-foreground"
              />
              <ChartTooltip content={<ChartTooltipContent />} />
              <Line 
                type="monotone" 
                dataKey="value" 
                stroke={colorPalette[0]}
                strokeWidth={2}
                dot={{ fill: colorPalette[0], r: 3 }}
              />
            </LineChart>
          </ChartContainer>
        );

      case 'pie':
        return (
          <ChartContainer config={chartConfig} className="h-full w-full">
            <PieChart>
              <ChartTooltip content={<ChartTooltipContent hideLabel />} />
              <Pie
                data={chartData}
                dataKey="value"
                nameKey="name"
                cx="50%"
                cy="50%"
                outerRadius={70}
                paddingAngle={2}
                label={({ value, percent }) => `${(percent * 100).toFixed(0)}%`}
                labelLine={false}
              >
                {chartData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={entry.fill} />
                ))}
              </Pie>
            </PieChart>
          </ChartContainer>
        );

      case 'donut':
        return (
          <ChartContainer config={chartConfig} className="h-full w-full">
            <PieChart>
              <ChartTooltip content={<ChartTooltipContent hideLabel />} />
              <Pie
                data={chartData}
                dataKey="value"
                nameKey="name"
                cx="50%"
                cy="50%"
                innerRadius={40}
                outerRadius={70}
                paddingAngle={2}
              >
                {chartData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={entry.fill} />
                ))}
              </Pie>
              <text x="50%" y="50%" textAnchor="middle" dominantBaseline="middle" className="fill-foreground">
                <tspan className="text-2xl font-bold">{data.length}</tspan>
                <tspan x="50%" dy="1.2em" className="text-xs fill-muted-foreground">items</tspan>
              </text>
            </PieChart>
          </ChartContainer>
        );

      case 'metric':
        return (
          <div className="grid grid-cols-2 gap-3">
            {data.slice(0, 4).map((item, index) => (
              <div key={index} className={cn(
                "rounded-lg p-3 border transition-all hover:shadow-md",
                resolvedTheme === 'cosmic' 
                  ? "bg-gray-800/50 border-cyan-500/20 hover:border-cyan-500/40" 
                  : resolvedTheme === 'dark' 
                  ? "bg-gray-700 border-gray-600 hover:border-gray-500" 
                  : "bg-gray-50 border-gray-200 hover:border-gray-300"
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

  return (
    <div className={cn('w-full', className)}>
      {title && (
        <h4 className="text-sm font-semibold mb-2 text-foreground">{title}</h4>
      )}
      <div style={{ height: type === 'metric' ? 'auto' : height }}>
        {renderChart()}
      </div>
      
      {/* Legend for pie/donut charts */}
      {(type === 'pie' || type === 'donut') && (
        <div className="mt-3 space-y-1">
          {chartData.slice(0, 5).map((item, index) => (
            <div key={index} className="flex items-center justify-between text-xs">
              <div className="flex items-center gap-2">
                <div 
                  className="w-3 h-3 rounded-full" 
                  style={{ backgroundColor: item.fill }}
                />
                <span className="text-muted-foreground truncate max-w-[100px]" title={item.name}>
                  {item.name}
                </span>
              </div>
              <span className="font-medium text-foreground">
                {item.value.toLocaleString()} ({((item.value / total) * 100).toFixed(1)}%)
              </span>
            </div>
          ))}
          {data.length > 5 && (
            <div className="text-xs text-muted-foreground italic">
              +{data.length - 5} more items
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default ShadcnMiniChart;