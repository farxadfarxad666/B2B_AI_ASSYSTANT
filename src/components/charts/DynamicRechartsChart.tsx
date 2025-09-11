import React, { useMemo } from 'react';
import {
  Bar,
  BarChart,
  Line,
  LineChart,
  Pie,
  PieChart,
  Area,
  AreaChart,
  CartesianGrid,
  XAxis,
  YAxis,
  Cell,
  Legend,
  ResponsiveContainer,
  Tooltip as RechartsTooltip,
} from 'recharts';
import {
  ChartConfig,
  ChartContainer,
  ChartTooltip,
  ChartTooltipContent,
  ChartLegend,
  ChartLegendContent,
} from '../ui/chart';
import { cn } from '../../lib/utils';

interface ChartData {
  [key: string]: any;
}

interface DynamicRechartsChartProps {
  type: 'bar' | 'line' | 'area' | 'pie' | 'donut' | 'stacked' | 'multi-line';
  data: ChartData[];
  dataKey?: string; // For single series
  dataKeys?: string[]; // For multiple series
  xAxisKey?: string;
  height?: number;
  className?: string;
  colors?: string[];
  title?: string;
  showLegend?: boolean;
  showGrid?: boolean;
  showTooltip?: boolean;
  stacked?: boolean;
  animate?: boolean;
}

export function DynamicRechartsChart({
  type,
  data,
  dataKey,
  dataKeys,
  xAxisKey = 'name',
  height = 350,
  className,
  colors = [
    'hsl(var(--chart-1))',
    'hsl(var(--chart-2))',
    'hsl(var(--chart-3))',
    'hsl(var(--chart-4))',
    'hsl(var(--chart-5))',
  ],
  title,
  showLegend = true,
  showGrid = true,
  showTooltip = true,
  stacked = false,
  animate = true,
}: DynamicRechartsChartProps) {
  // Generate chart config dynamically
  const chartConfig = useMemo(() => {
    const config: ChartConfig = {};
    
    if (dataKeys && dataKeys.length > 0) {
      dataKeys.forEach((key, index) => {
        config[key] = {
          label: key.charAt(0).toUpperCase() + key.slice(1).replace(/_/g, ' '),
          color: colors[index % colors.length],
        };
      });
    } else if (dataKey) {
      config[dataKey] = {
        label: dataKey.charAt(0).toUpperCase() + dataKey.slice(1).replace(/_/g, ' '),
        color: colors[0],
      };
    }
    
    // Add default label for pie charts
    if ((type === 'pie' || type === 'donut') && xAxisKey) {
      config[xAxisKey] = {
        label: xAxisKey.charAt(0).toUpperCase() + xAxisKey.slice(1).replace(/_/g, ' '),
      };
    }
    
    return config;
  }, [dataKey, dataKeys, xAxisKey, colors, type]);

  // Prepare data for pie/donut charts
  const pieData = useMemo(() => {
    if (type === 'pie' || type === 'donut') {
      return data.map((item, index) => ({
        ...item,
        fill: colors[index % colors.length],
      }));
    }
    return data;
  }, [data, type, colors]);

  // Common props for Cartesian charts
  const cartesianProps = {
    margin: { top: 5, right: 10, left: 10, bottom: 5 },
  };

  const renderChart = () => {
    switch (type) {
      case 'bar':
        return (
          <BarChart {...cartesianProps} data={data}>
            {showGrid && <CartesianGrid strokeDasharray="3 3" className="stroke-muted" />}
            <XAxis 
              dataKey={xAxisKey}
              tick={{ fill: 'currentColor' }}
              tickLine={{ stroke: 'currentColor' }}
              className="text-muted-foreground text-xs"
            />
            <YAxis
              tick={{ fill: 'currentColor' }}
              tickLine={{ stroke: 'currentColor' }}
              className="text-muted-foreground text-xs"
            />
            {showTooltip && <ChartTooltip content={<ChartTooltipContent />} />}
            {showLegend && dataKeys && dataKeys.length > 1 && (
              <ChartLegend content={<ChartLegendContent />} />
            )}
            {dataKeys ? (
              dataKeys.map((key, index) => (
                <Bar
                  key={key}
                  dataKey={key}
                  fill={colors[index % colors.length]}
                  radius={[4, 4, 0, 0]}
                  stackId={stacked ? 'stack' : undefined}
                  animationBegin={animate ? index * 100 : 0}
                  animationDuration={animate ? 800 : 0}
                />
              ))
            ) : (
              <Bar
                dataKey={dataKey || 'value'}
                fill={colors[0]}
                radius={[4, 4, 0, 0]}
                animationDuration={animate ? 800 : 0}
              />
            )}
          </BarChart>
        );

      case 'line':
      case 'multi-line':
        return (
          <LineChart {...cartesianProps} data={data}>
            {showGrid && <CartesianGrid strokeDasharray="3 3" className="stroke-muted" />}
            <XAxis
              dataKey={xAxisKey}
              tick={{ fill: 'currentColor' }}
              tickLine={{ stroke: 'currentColor' }}
              className="text-muted-foreground text-xs"
            />
            <YAxis
              tick={{ fill: 'currentColor' }}
              tickLine={{ stroke: 'currentColor' }}
              className="text-muted-foreground text-xs"
            />
            {showTooltip && <ChartTooltip content={<ChartTooltipContent />} />}
            {showLegend && dataKeys && dataKeys.length > 1 && (
              <ChartLegend content={<ChartLegendContent />} />
            )}
            {dataKeys ? (
              dataKeys.map((key, index) => (
                <Line
                  key={key}
                  type="monotone"
                  dataKey={key}
                  stroke={colors[index % colors.length]}
                  strokeWidth={2}
                  dot={{ fill: colors[index % colors.length], r: 3 }}
                  activeDot={{ r: 5 }}
                  animationDuration={animate ? 800 : 0}
                />
              ))
            ) : (
              <Line
                type="monotone"
                dataKey={dataKey || 'value'}
                stroke={colors[0]}
                strokeWidth={2}
                dot={{ fill: colors[0], r: 3 }}
                activeDot={{ r: 5 }}
                animationDuration={animate ? 800 : 0}
              />
            )}
          </LineChart>
        );

      case 'area':
        return (
          <AreaChart {...cartesianProps} data={data}>
            {showGrid && <CartesianGrid strokeDasharray="3 3" className="stroke-muted" />}
            <XAxis
              dataKey={xAxisKey}
              tick={{ fill: 'currentColor' }}
              tickLine={{ stroke: 'currentColor' }}
              className="text-muted-foreground text-xs"
            />
            <YAxis
              tick={{ fill: 'currentColor' }}
              tickLine={{ stroke: 'currentColor' }}
              className="text-muted-foreground text-xs"
            />
            {showTooltip && <ChartTooltip content={<ChartTooltipContent />} />}
            {showLegend && dataKeys && dataKeys.length > 1 && (
              <ChartLegend content={<ChartLegendContent />} />
            )}
            {dataKeys ? (
              dataKeys.map((key, index) => (
                <Area
                  key={key}
                  type="monotone"
                  dataKey={key}
                  fill={colors[index % colors.length]}
                  stroke={colors[index % colors.length]}
                  fillOpacity={0.3}
                  stackId={stacked ? 'stack' : undefined}
                  animationDuration={animate ? 800 : 0}
                />
              ))
            ) : (
              <Area
                type="monotone"
                dataKey={dataKey || 'value'}
                fill={colors[0]}
                stroke={colors[0]}
                fillOpacity={0.3}
                animationDuration={animate ? 800 : 0}
              />
            )}
          </AreaChart>
        );

      case 'pie':
      case 'donut':
        const innerRadius = type === 'donut' ? '60%' : 0;
        return (
          <PieChart>
            {showTooltip && <ChartTooltip content={<ChartTooltipContent hideLabel />} />}
            {showLegend && <ChartLegend content={<ChartLegendContent />} />}
            <Pie
              data={pieData}
              dataKey={dataKey || 'value'}
              nameKey={xAxisKey}
              cx="50%"
              cy="50%"
              innerRadius={innerRadius}
              outerRadius="80%"
              paddingAngle={2}
              animationBegin={0}
              animationDuration={animate ? 800 : 0}
            >
              {pieData.map((entry, index) => (
                <Cell key={`cell-${index}`} fill={entry.fill || colors[index % colors.length]} />
              ))}
            </Pie>
          </PieChart>
        );

      default:
        return null;
    }
  };

  return (
    <div className={cn('w-full', className)}>
      {title && (
        <h3 className="text-lg font-semibold mb-4 text-foreground">{title}</h3>
      )}
      <ChartContainer config={chartConfig} className={cn('w-full', `h-[${height}px]`)}>
        {renderChart()}
      </ChartContainer>
    </div>
  );
}