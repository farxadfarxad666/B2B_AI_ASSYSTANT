import React, { useState } from 'react';
import {
  LineChart, Line, BarChart, Bar, PieChart, Pie, Cell,
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer
} from 'recharts';
import { ChevronRight, Maximize2, TrendingUp } from 'lucide-react';
import { Badge } from '../ui/badge';
import { Button } from '../ui/button';
import { Card, CardContent } from '../ui/card';

interface MiniChartRendererProps {
  data: any[];
  chartType?: string;
  visualization?: any;
  height?: number;
  onExpand?: () => void;
  className?: string;
}

const CHART_COLORS = ['#8b5cf6', '#ec4899', '#10b981', '#f59e0b', '#3b82f6'];

export const MiniChartRenderer: React.FC<MiniChartRendererProps> = ({
  data,
  chartType = 'bar',
  visualization,
  height = 200,
  onExpand,
  className = ''
}) => {
  const [hoveredIndex, setHoveredIndex] = useState<number | null>(null);
  
  // Determine chart type from visualization or props
  const type = visualization?.primary?.type || chartType;
  
  // Use visualization data if available, otherwise use props data
  const chartData = visualization?.primary?.data || data || [];
  
  if (!chartData || chartData.length === 0) {
    return (
      <Card className={`${className} bg-gray-50`}>
        <CardContent className="flex items-center justify-center h-32 text-gray-400">
          <p className="text-sm">No data to visualize</p>
        </CardContent>
      </Card>
    );
  }
  
  // Get data keys
  const dataKeys = Object.keys(chartData[0]).filter(key => key !== 'name' && key !== 'label');
  const numericKey = dataKeys.find(key => typeof chartData[0][key] === 'number') || 'value';
  const categoryKey = dataKeys.find(key => typeof chartData[0][key] === 'string') || 'name';
  
  const renderMiniChart = () => {
    switch (type) {
      case 'line':
      case 'time_series':
        return (
          <ResponsiveContainer width="100%" height={height}>
            <LineChart data={chartData}>
              <XAxis dataKey={categoryKey} hide />
              <YAxis hide />
              <Tooltip />
              <Line 
                type="monotone" 
                dataKey={numericKey} 
                stroke="#8b5cf6" 
                strokeWidth={2}
                dot={false}
              />
            </LineChart>
          </ResponsiveContainer>
        );
        
      case 'bar':
      case 'column':
        return (
          <ResponsiveContainer width="100%" height={height}>
            <BarChart data={chartData}>
              <XAxis dataKey={categoryKey} hide />
              <YAxis hide />
              <Tooltip />
              <Bar 
                dataKey={numericKey} 
                fill="#8b5cf6"
                onMouseEnter={(_, index) => setHoveredIndex(index)}
                onMouseLeave={() => setHoveredIndex(null)}
              >
                {chartData.map((entry, index) => (
                  <Cell 
                    key={`cell-${index}`} 
                    fill={hoveredIndex === index ? '#7c3aed' : '#8b5cf6'} 
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        );
        
      case 'pie':
      case 'donut':
        const pieData = chartData.slice(0, 5).map((item, index) => ({
          ...item,
          value: item[numericKey] || item.value || 1
        }));
        return (
          <ResponsiveContainer width="100%" height={height}>
            <PieChart>
              <Pie
                data={pieData}
                cx="50%"
                cy="50%"
                innerRadius={type === 'donut' ? 30 : 0}
                outerRadius={60}
                fill="#8884d8"
                dataKey="value"
                label={false}
              >
                {pieData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={CHART_COLORS[index % CHART_COLORS.length]} />
                ))}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        );
        
      case 'area':
        return (
          <ResponsiveContainer width="100%" height={height}>
            <AreaChart data={chartData}>
              <XAxis dataKey={categoryKey} hide />
              <YAxis hide />
              <Tooltip />
              <Area 
                type="monotone" 
                dataKey={numericKey} 
                stroke="#8b5cf6" 
                fill="#8b5cf6"
                fillOpacity={0.3}
              />
            </AreaChart>
          </ResponsiveContainer>
        );
        
      default:
        // Default to bar chart
        return (
          <ResponsiveContainer width="100%" height={height}>
            <BarChart data={chartData}>
              <XAxis dataKey={categoryKey} hide />
              <YAxis hide />
              <Tooltip />
              <Bar dataKey={numericKey} fill="#8b5cf6" />
            </BarChart>
          </ResponsiveContainer>
        );
    }
  };
  
  return (
    <Card className={`${className} overflow-hidden`}>
      <CardContent className="p-4">
        {/* Header */}
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-2">
            <TrendingUp className="w-4 h-4 text-muted-foreground" />
            <span className="text-sm font-medium">Data Visualization</span>
            {visualization?.confidence && (
              <Badge variant="secondary" className="text-xs">
                {(visualization.confidence * 100).toFixed(0)}%
              </Badge>
            )}
          </div>
          {onExpand && (
            <Button
              variant="ghost"
              size="sm"
              onClick={onExpand}
              className="h-7 px-2"
            >
              <Maximize2 className="w-3 h-3 mr-1" />
              Expand
            </Button>
          )}
        </div>
        
        {/* Chart */}
        <div className="relative">
          {renderMiniChart()}
        </div>
        
        {/* Insights Preview */}
        {visualization?.insights && visualization.insights.length > 0 && (
          <div className="mt-3 pt-3 border-t">
            <div className="flex items-start gap-2">
              <Badge variant="outline" className="text-xs shrink-0">Insight</Badge>
              <p className="text-xs text-muted-foreground line-clamp-2">
                {visualization.insights[0]}
              </p>
            </div>
          </div>
        )}
        
        {/* Alternative Charts Count */}
        {visualization?.alternatives && visualization.alternatives.length > 0 && (
          <div className="mt-2 flex items-center text-xs text-muted-foreground">
            <ChevronRight className="w-3 h-3 mr-1" />
            {visualization.alternatives.length} alternative visualizations available
          </div>
        )}
      </CardContent>
    </Card>
  );
};

export default MiniChartRenderer;