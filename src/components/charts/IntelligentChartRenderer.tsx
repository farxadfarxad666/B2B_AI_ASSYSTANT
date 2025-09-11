import React, { useState, useRef, useCallback } from 'react';
import {
  LineChart, Line, BarChart, Bar, PieChart, Pie, Cell,
  AreaChart, Area, ScatterChart, Scatter, RadarChart, Radar,
  ComposedChart, Treemap, Funnel, FunnelChart,
  XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
  PolarGrid, PolarAngleAxis, PolarRadiusAxis, Brush, ReferenceLine
} from 'recharts';
import { 
  Download, Maximize2, Filter, RefreshCw, 
  BarChart3, LineChart as LineChartIcon, PieChartIcon,
  TrendingUp, Info, ChevronDown, Activity, ScatterChart as ScatterIcon,
  Hexagon, TreePine, Layers, AreaChart as AreaChartIcon
} from 'lucide-react';
import { Button } from '../ui/button';
import { Badge } from '../ui/badge';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '../ui/dropdown-menu';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '../ui/card';
import { Alert, AlertDescription } from '../ui/alert';
import * as htmlToImage from 'html-to-image';
import { saveAs } from 'file-saver';
import { useLanguage } from '@/contexts/LanguageContext';

interface VisualizationData {
  primary: {
    type: string;
    data?: any[];
    config?: any;
    figure?: any;
    html?: string;
  };
  alternatives: Array<{
    type: string;
    confidence: number;
    reasoning: string;
  }>;
  insights: string[];
  interactive_features?: any;
  confidence?: number;
}

interface IntelligentChartRendererProps {
  visualization: VisualizationData;
  data: any[];
  title?: string;
  description?: string;
  height?: number;
  onChartTypeChange?: (type: string) => void;
}

// Color palette for charts
const CHART_COLORS = [
  '#8b5cf6', '#ec4899', '#10b981', '#f59e0b', 
  '#3b82f6', '#ef4444', '#14b8a6', '#6366f1'
];

// Chart type icons mapping
const CHART_ICONS: Record<string, React.ComponentType<any>> = {
  bar: BarChart3,
  line: LineChartIcon,
  pie: PieChartIcon,
  area: AreaChartIcon,
  scatter: ScatterIcon,
  radar: Hexagon,
  treemap: TreePine,
  funnel: TrendingUp,
  composed: Layers,
  heatmap: Activity,
  sunburst: PieChartIcon,
  sankey: TrendingUp,
  waterfall: BarChart3,
  boxplot: BarChart3,
  donut: PieChartIcon,
  column: BarChart3
};


export const IntelligentChartRenderer: React.FC<IntelligentChartRendererProps> = ({
  visualization,
  data,
  title,
  description,
  height = 400,
  onChartTypeChange
}) => {
  const { t } = useLanguage();
  
  // All available chart types with descriptions
  const CHART_TYPES = [
    { 
      type: 'bar', 
      name: t('charts.barChart'), 
      description: t('charts.barChartDesc'),
      icon: BarChart3,
      suitable: t('charts.barChartSuitable')
    },
    { 
      type: 'line', 
      name: t('charts.lineChart'), 
      description: t('charts.lineChartDesc'),
      icon: LineChartIcon,
      suitable: t('charts.lineChartSuitable')
    },
    { 
      type: 'table', 
      name: t('charts.tableChart'), 
      description: t('charts.tableChartDesc'),
      icon: BarChart3,
      suitable: t('charts.tableChartSuitable')
    },
    { 
      type: 'metric', 
      name: t('charts.metricChart'), 
      description: t('charts.metricChartDesc'),
      icon: TrendingUp,
      suitable: t('charts.metricChartSuitable')
    },
    { 
      type: 'pie', 
      name: t('charts.pieChart'), 
      description: t('charts.pieChartDesc'),
      icon: PieChartIcon,
      suitable: t('charts.pieChartSuitable')
    },
    { 
      type: 'donut', 
      name: t('charts.donutChart'), 
      description: t('charts.donutChartDesc'),
      icon: PieChartIcon,
      suitable: t('charts.donutChartSuitable')
    },
    { 
      type: 'area', 
      name: t('charts.areaChart'), 
      description: t('charts.areaChartDesc'),
      icon: AreaChartIcon,
      suitable: t('charts.areaChartSuitable')
    },
    { 
      type: 'scatter', 
      name: t('charts.scatterPlot'), 
      description: t('charts.scatterPlotDesc'),
      icon: ScatterIcon,
      suitable: t('charts.scatterPlotSuitable')
    },
    { 
      type: 'radar', 
      name: t('charts.radarChart'), 
      description: t('charts.radarChartDesc'),
      icon: Hexagon,
      suitable: t('charts.radarChartSuitable')
    },
    { 
      type: 'treemap', 
      name: t('charts.treemap'), 
      description: t('charts.treemapDesc'),
      icon: TreePine,
      suitable: t('charts.treemapSuitable')
    },
    { 
      type: 'composed', 
      name: t('charts.composedChart'), 
      description: t('charts.composedChartDesc'),
      icon: Layers,
      suitable: t('charts.composedChartSuitable')
    }
  ];
  
  // Handle cases where visualization or visualization.primary might be undefined
  const primaryVisualization = visualization?.primary || { type: 'bar', data: null };
  
  const [selectedChartType, setSelectedChartType] = useState(primaryVisualization.type || 'bar');
  const [showInsights, setShowInsights] = useState(true);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [filterValue, setFilterValue] = useState('');
  const chartRef = useRef<HTMLDivElement>(null);

  // Use visualization data if provided, otherwise fall back to props data
  const chartData = primaryVisualization.data || data || [];

  // Get data keys for axes
  const dataKeys = chartData.length > 0 ? Object.keys(chartData[0]).filter(key => key !== 'name' && key !== 'label') : [];
  const numericKeys = dataKeys.filter(key => 
    chartData.some(item => typeof item[key] === 'number')
  );
  const categoryKey = dataKeys.find(key => 
    chartData.some(item => typeof item[key] === 'string')
  ) || 'name';

  // Handle chart type change
  const handleChartTypeChange = (type: string) => {
    setSelectedChartType(type);
    if (onChartTypeChange) {
      onChartTypeChange(type);
    }
  };

  // Export functions
  const exportAsPNG = async () => {
    if (chartRef.current) {
      try {
        const dataUrl = await htmlToImage.toPng(chartRef.current);
        saveAs(dataUrl, `chart-${Date.now()}.png`);
      } catch (error) {
        console.error('Failed to export chart as PNG:', error);
      }
    }
  };

  const exportAsSVG = async () => {
    if (chartRef.current) {
      try {
        const dataUrl = await htmlToImage.toSvg(chartRef.current);
        saveAs(dataUrl, `chart-${Date.now()}.svg`);
      } catch (error) {
        console.error('Failed to export chart as SVG:', error);
      }
    }
  };

  const exportAsCSV = () => {
    if (chartData.length === 0) return;
    
    const headers = Object.keys(chartData[0]).join(',');
    const rows = chartData.map(row => 
      Object.values(row).map(val => 
        typeof val === 'string' && val.includes(',') ? `"${val}"` : val
      ).join(',')
    );
    
    const csv = [headers, ...rows].join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    saveAs(blob, `data-${Date.now()}.csv`);
  };

  // Render chart based on type
  const renderChart = () => {
    if (!chartData || chartData.length === 0) {
      return (
        <div className="flex items-center justify-center h-full text-muted-foreground">
          <div className="text-center">
            <Info className="w-8 h-8 mx-auto mb-2" />
            <p>{t('charts.noDataAvailable')}</p>
          </div>
        </div>
      );
    }

    const chartHeight = isFullscreen ? window.innerHeight - 200 : height;

    switch (selectedChartType) {
      case 'metric':
        // Render metrics as cards
        return (
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            {chartData.slice(0, 4).map((metric: any, index: number) => (
              <div key={index} className="bg-card rounded-lg p-4 border border-border">
                <div className="text-sm text-muted-foreground">{metric.label}</div>
                <div className="text-2xl font-bold text-foreground mt-1">
                  {metric.value}
                </div>
                {metric.description && (
                  <div className="text-xs text-muted-foreground mt-1">
                    {metric.description}
                  </div>
                )}
              </div>
            ))}
          </div>
        );

      case 'table':
        // Render as a simple table
        if (!chartData || chartData.length === 0) return null;
        const tableKeys = Object.keys(chartData[0] || {});
        return (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-border">
              <thead className="bg-muted/50">
                <tr>
                  {tableKeys.map((key) => (
                    <th key={key} className="px-4 py-2 text-left text-xs font-medium text-muted-foreground uppercase tracking-wider">
                      {key}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="bg-card divide-y divide-border">
                {chartData.slice(0, 10).map((row: any, rowIndex: number) => (
                  <tr key={rowIndex}>
                    {tableKeys.map((key) => (
                      <td key={key} className="px-4 py-2 text-sm text-foreground">
                        {String(row[key] || '—')}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        );

      case 'line':
      case 'time_series':
        return (
          <ResponsiveContainer width="100%" height={chartHeight}>
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey={categoryKey} tick={{ fill: '#9CA3AF' }} axisLine={{ stroke: '#4B5563' }} tickLine={{ stroke: '#4B5563' }} />
              <YAxis tick={{ fill: '#9CA3AF' }} axisLine={{ stroke: '#4B5563' }} tickLine={{ stroke: '#4B5563' }} />
              <Tooltip contentStyle={{ backgroundColor: '#111827', border: '1px solid #374151', color: '#E5E7EB' }} />
              <Legend wrapperStyle={{ color: '#E5E7EB' }} />
              <Brush dataKey={categoryKey} height={30} stroke="#8b5cf6" />
              {numericKeys.map((key, index) => (
                <Line
                  key={key}
                  type="monotone"
                  dataKey={key}
                  stroke={CHART_COLORS[index % CHART_COLORS.length]}
                  strokeWidth={2}
                  dot={{ r: 4 }}
                  activeDot={{ r: 6 }}
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        );

      case 'bar':
      case 'column':
        return (
          <ResponsiveContainer width="100%" height={chartHeight}>
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey={categoryKey} tick={{ fill: '#9CA3AF' }} axisLine={{ stroke: '#4B5563' }} tickLine={{ stroke: '#4B5563' }} />
              <YAxis tick={{ fill: '#9CA3AF' }} axisLine={{ stroke: '#4B5563' }} tickLine={{ stroke: '#4B5563' }} />
              <Tooltip contentStyle={{ backgroundColor: '#111827', border: '1px solid #374151', color: '#E5E7EB' }} />
              <Legend wrapperStyle={{ color: '#E5E7EB' }} />
              <Brush dataKey={categoryKey} height={30} stroke="#8b5cf6" />
              {numericKeys.map((key, index) => (
                <Bar
                  key={key}
                  dataKey={key}
                  fill={CHART_COLORS[index % CHART_COLORS.length]}
                />
              ))}
            </BarChart>
          </ResponsiveContainer>
        );

      case 'pie':
      case 'donut':
        const pieData = chartData.map((item, index) => ({
          ...item,
          value: item[numericKeys[0]] || item.value || 1
        }));
        return (
          <ResponsiveContainer width="100%" height={chartHeight}>
            <PieChart>
              <Pie
                data={pieData}
                cx="50%"
                cy="50%"
                labelLine={false}
                label={({ name, percent }) => `${name}: ${(percent * 100).toFixed(0)}%`}
                outerRadius={selectedChartType === 'donut' ? 120 : 150}
                innerRadius={selectedChartType === 'donut' ? 60 : 0}
                fill="#8884d8"
                dataKey="value"
              >
                {pieData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={CHART_COLORS[index % CHART_COLORS.length]} />
                ))}
              </Pie>
              <Tooltip contentStyle={{ backgroundColor: '#111827', border: '1px solid #374151', color: '#E5E7EB' }} />
              <Legend wrapperStyle={{ color: '#E5E7EB' }} />
            </PieChart>
          </ResponsiveContainer>
        );

      case 'area':
        return (
          <ResponsiveContainer width="100%" height={chartHeight}>
            <AreaChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey={categoryKey} tick={{ fill: '#9CA3AF' }} axisLine={{ stroke: '#4B5563' }} tickLine={{ stroke: '#4B5563' }} />
              <YAxis tick={{ fill: '#9CA3AF' }} axisLine={{ stroke: '#4B5563' }} tickLine={{ stroke: '#4B5563' }} />
              <Tooltip contentStyle={{ backgroundColor: '#111827', border: '1px solid #374151', color: '#E5E7EB' }} />
              <Legend wrapperStyle={{ color: '#E5E7EB' }} />
              <Brush dataKey={categoryKey} height={30} stroke="#8b5cf6" />
              {numericKeys.map((key, index) => (
                <Area
                  key={key}
                  type="monotone"
                  dataKey={key}
                  stackId="1"
                  stroke={CHART_COLORS[index % CHART_COLORS.length]}
                  fill={CHART_COLORS[index % CHART_COLORS.length]}
                  fillOpacity={0.6}
                />
              ))}
            </AreaChart>
          </ResponsiveContainer>
        );

      case 'scatter':
        const scatterData = chartData.map(item => ({
          x: item[numericKeys[0]] || 0,
          y: item[numericKeys[1]] || 0,
          z: item[numericKeys[2]] || 100
        }));
        return (
          <ResponsiveContainer width="100%" height={chartHeight}>
            <ScatterChart>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis type="number" dataKey="x" name={numericKeys[0]} tick={{ fill: '#9CA3AF' }} axisLine={{ stroke: '#4B5563' }} tickLine={{ stroke: '#4B5563' }} />
              <YAxis type="number" dataKey="y" name={numericKeys[1]} tick={{ fill: '#9CA3AF' }} axisLine={{ stroke: '#4B5563' }} tickLine={{ stroke: '#4B5563' }} />
              <Tooltip cursor={{ strokeDasharray: '3 3' }} contentStyle={{ backgroundColor: '#111827', border: '1px solid #374151', color: '#E5E7EB' }} />
              <Legend wrapperStyle={{ color: '#E5E7EB' }} />
              <Scatter name="Data" data={scatterData} fill="#8b5cf6">
                {scatterData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={CHART_COLORS[index % CHART_COLORS.length]} />
                ))}
              </Scatter>
            </ScatterChart>
          </ResponsiveContainer>
        );

      case 'radar':
        return (
          <ResponsiveContainer width="100%" height={chartHeight}>
            <RadarChart data={chartData}>
              <PolarGrid />
              <PolarAngleAxis dataKey={categoryKey} tick={{ fill: '#9CA3AF' }} axisLine={{ stroke: '#4B5563' }} tickLine={{ stroke: '#4B5563' }} />
              <PolarRadiusAxis />
              <Tooltip contentStyle={{ backgroundColor: '#111827', border: '1px solid #374151', color: '#E5E7EB' }} />
              <Legend wrapperStyle={{ color: '#E5E7EB' }} />
              {numericKeys.map((key, index) => (
                <Radar
                  key={key}
                  name={key}
                  dataKey={key}
                  stroke={CHART_COLORS[index % CHART_COLORS.length]}
                  fill={CHART_COLORS[index % CHART_COLORS.length]}
                  fillOpacity={0.6}
                />
              ))}
            </RadarChart>
          </ResponsiveContainer>
        );

      case 'treemap':
        const treemapData = chartData.map((item, index) => ({
          name: item[categoryKey] || item.name || `Item ${index}`,
          size: item[numericKeys[0]] || item.value || 1,
          fill: CHART_COLORS[index % CHART_COLORS.length]
        }));
        return (
          <ResponsiveContainer width="100%" height={chartHeight}>
            <Treemap
              data={treemapData}
              dataKey="size"
              aspectRatio={4 / 3}
              stroke="#fff"
              content={({ x, y, width, height, name, value }) => (
                <g>
                  <rect x={x} y={y} width={width} height={height} fill={CHART_COLORS[0]} />
                  <text x={x + width / 2} y={y + height / 2} textAnchor="middle" fill="#fff">
                    {name}
                  </text>
                  <text x={x + width / 2} y={y + height / 2 + 20} textAnchor="middle" fill="#fff" fontSize={12}>
                    {value}
                  </text>
                </g>
              )}
            />
          </ResponsiveContainer>
        );

      case 'composed':
        return (
          <ResponsiveContainer width="100%" height={chartHeight}>
            <ComposedChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey={categoryKey} tick={{ fill: '#9CA3AF' }} axisLine={{ stroke: '#4B5563' }} tickLine={{ stroke: '#4B5563' }} />
              <YAxis tick={{ fill: '#9CA3AF' }} axisLine={{ stroke: '#4B5563' }} tickLine={{ stroke: '#4B5563' }} />
              <Tooltip contentStyle={{ backgroundColor: '#111827', border: '1px solid #374151', color: '#E5E7EB' }} />
              <Legend wrapperStyle={{ color: '#E5E7EB' }} />
              <Brush dataKey={categoryKey} height={30} stroke="#8b5cf6" />
              {numericKeys.length > 0 && (
                <Bar dataKey={numericKeys[0]} fill={CHART_COLORS[0]} />
              )}
              {numericKeys.length > 1 && (
                <Line type="monotone" dataKey={numericKeys[1]} stroke={CHART_COLORS[1]} />
              )}
              {numericKeys.length > 2 && (
                <Area type="monotone" dataKey={numericKeys[2]} fill={CHART_COLORS[2]} stroke={CHART_COLORS[2]} />
              )}
            </ComposedChart>
          </ResponsiveContainer>
        );

      default:
        // Default to bar chart
        return (
          <ResponsiveContainer width="100%" height={chartHeight}>
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey={categoryKey} tick={{ fill: '#9CA3AF' }} axisLine={{ stroke: '#4B5563' }} tickLine={{ stroke: '#4B5563' }} />
              <YAxis tick={{ fill: '#9CA3AF' }} axisLine={{ stroke: '#4B5563' }} tickLine={{ stroke: '#4B5563' }} />
              <Tooltip contentStyle={{ backgroundColor: '#111827', border: '1px solid #374151', color: '#E5E7EB' }} />
              <Legend wrapperStyle={{ color: '#E5E7EB' }} />
              <Brush dataKey={categoryKey} height={30} stroke="#8b5cf6" />
              {numericKeys.map((key, index) => (
                <Bar 
                  key={key} 
                  dataKey={key} 
                  fill={CHART_COLORS[index % CHART_COLORS.length]} 
                />
              ))}
            </BarChart>
          </ResponsiveContainer>
        );
    }
  };

  const ChartIcon = CHART_ICONS[selectedChartType] || BarChart3;

  return (
    <Card className={isFullscreen ? 'fixed inset-0 z-50 m-4' : ''}>
      <CardHeader>
        <div className="flex items-center justify-between">
          <div className="space-y-1">
            <CardTitle className="flex items-center gap-2">
              <ChartIcon className="w-5 h-5" />
              {title || t('charts.dataVisualization')}
            </CardTitle>
            {description && <CardDescription>{description}</CardDescription>}
          </div>
          
          <div className="flex items-center gap-2">
            {/* Confidence Badge */}
            {visualization?.confidence && (
              <Badge variant="secondary">
                {(visualization.confidence * 100).toFixed(0)}% {t('charts.confidence')}
              </Badge>
            )}
            
            {/* Chart Type Selector */}
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="outline" size="sm">
                  <ChartIcon className="w-4 h-4 mr-2" />
                  {CHART_TYPES.find(t => t.type === selectedChartType)?.name || selectedChartType}
                  <ChevronDown className="w-4 h-4 ml-2" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="w-72 max-h-96 overflow-y-auto">
                {/* Recommended option */}
                {primaryVisualization.type && (
                  <>
                    <div className="px-2 py-1.5 text-xs font-semibold text-gray-600 dark:text-gray-400">
                      Recommended
                    </div>
                    <DropdownMenuItem 
                      onClick={() => handleChartTypeChange(primaryVisualization.type)}
                      className="flex items-start space-x-2 p-2"
                    >
                      <div className="flex-1">
                        <div className="flex items-center">
                          <Badge variant="default" className="mr-2">AI Pick</Badge>
                          <span className="font-medium">
                            {CHART_TYPES.find(t => t.type === primaryVisualization.type)?.name || primaryVisualization.type}
                          </span>
                        </div>
                        <p className="text-xs text-gray-600 dark:text-gray-400 mt-1">
                          {CHART_TYPES.find(t => t.type === primaryVisualization.type)?.description}
                        </p>
                      </div>
                    </DropdownMenuItem>
                    <div className="my-1 border-t" />
                  </>
                )}
                
                {/* Alternative suggestions if available */}
                {visualization?.alternatives && visualization.alternatives.length > 0 && (
                  <>
                    <div className="px-2 py-1.5 text-xs font-semibold text-gray-600 dark:text-gray-400">
                      AI Alternatives
                    </div>
                    {visualization.alternatives.map((alt, idx) => {
                      const chartInfo = CHART_TYPES.find(t => t.type === alt.type);
                      return (
                        <DropdownMenuItem 
                          key={idx} 
                          onClick={() => handleChartTypeChange(alt.type)}
                          className="flex items-start space-x-2 p-2"
                        >
                          <div className="flex-1">
                            <div className="flex items-center justify-between">
                              <span className="font-medium">{chartInfo?.name || alt.type}</span>
                              <Badge variant="outline" className="ml-2 text-xs">
                                {(alt.confidence * 100).toFixed(0)}%
                              </Badge>
                            </div>
                            <p className="text-xs text-gray-600 dark:text-gray-400 mt-1">
                              {chartInfo?.description}
                            </p>
                          </div>
                        </DropdownMenuItem>
                      );
                    })}
                    <div className="my-1 border-t" />
                  </>
                )}
                
                {/* All available chart types */}
                <div className="px-2 py-1.5 text-xs font-semibold text-muted-foreground">
                  All Chart Types
                </div>
                {CHART_TYPES.map((chart) => {
                  const isSelected = selectedChartType === chart.type;
                  const isRecommended = primaryVisualization.type === chart.type;
                  const ChartTypeIcon = chart.icon;
                  
                  return (
                    <DropdownMenuItem 
                      key={chart.type} 
                      onClick={() => handleChartTypeChange(chart.type)}
                      className={`flex items-start space-x-3 p-2 ${isSelected ? 'bg-accent' : ''}`}
                    >
                      <ChartTypeIcon className="w-4 h-4 mt-0.5 text-gray-600 dark:text-gray-400" />
                      <div className="flex-1">
                        <div className="flex items-center">
                          <span className={`font-medium ${isSelected ? 'text-primary' : ''}`}>
                            {chart.name}
                          </span>
                          {isRecommended && (
                            <Badge variant="secondary" className="ml-2 text-xs">Recommended</Badge>
                          )}
                          {isSelected && (
                            <Badge variant="default" className="ml-2 text-xs">Current</Badge>
                          )}
                        </div>
                        <p className="text-xs text-gray-600 dark:text-gray-400 mt-1">
                          {chart.description}
                        </p>
                        <p className="text-xs text-gray-500 dark:text-gray-500 mt-0.5">
                          {t('charts.bestFor')}: {chart.suitable}
                        </p>
                      </div>
                    </DropdownMenuItem>
                  );
                })}
              </DropdownMenuContent>
            </DropdownMenu>
            
            {/* Export Menu */}
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="outline" size="sm">
                  <Download className="w-4 h-4" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end">
                <DropdownMenuItem onClick={exportAsPNG}>
                  {t('charts.exportAsPNG')}
                </DropdownMenuItem>
                <DropdownMenuItem onClick={exportAsSVG}>
                  {t('charts.exportAsSVG')}
                </DropdownMenuItem>
                <DropdownMenuItem onClick={exportAsCSV}>
                  {t('charts.exportAsCSV')}
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
            
            {/* Fullscreen Toggle */}
            <Button
              variant="outline"
              size="sm"
              onClick={() => setIsFullscreen(!isFullscreen)}
            >
              <Maximize2 className="w-4 h-4" />
            </Button>
          </div>
        </div>
      </CardHeader>
      
      <CardContent>
        {/* Chart Container */}
        <div ref={chartRef} className="w-full">
          {renderChart()}
        </div>
        
        {/* Data Insights */}
        {visualization?.insights && visualization.insights.length > 0 && showInsights && (
          <Alert className="mt-4">
            <Info className="h-4 w-4" />
            <AlertDescription>
              <div className="space-y-1">
                <div className="font-semibold mb-2">Data Insights:</div>
                {visualization.insights.map((insight, idx) => (
                  <div key={idx} className="text-sm">
                    • {insight}
                  </div>
                ))}
              </div>
            </AlertDescription>
          </Alert>
        )}
        
        {/* Chart Type Reasoning */}
        <div className="mt-4 p-3 bg-muted rounded-lg">
          <div className="text-sm">
            <div className="font-semibold mb-2 text-foreground">
              {t('charts.whyChart').replace('{{chartName}}', CHART_TYPES.find(t => t.type === selectedChartType)?.name || selectedChartType)}
            </div>
            {/* Show AI reasoning if available */}
            <div className="text-muted-foreground mb-2">
              {visualization?.alternatives?.find(alt => alt.type === selectedChartType)?.reasoning ||
                (primaryVisualization.type === selectedChartType && visualization?.primary?.reasoning) ||
                /* Otherwise show default description */
                CHART_TYPES.find(t => t.type === selectedChartType)?.description ||
                t('charts.chartSuitableForData').replace('{{chartType}}', selectedChartType)}
            </div>
            <div className="text-xs text-muted-foreground">
              <span className="font-medium text-foreground">{t('charts.bestFor')}: </span>
              {CHART_TYPES.find(t => t.type === selectedChartType)?.suitable || t('charts.generalDataVisualization')}
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  );
};

export default IntelligentChartRenderer;