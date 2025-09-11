import React, { useState, useMemo } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../ui/card';
import { Button } from '../ui/button';
import { Badge } from '../ui/badge';
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from '../ui/tooltip';
import {
  ChartConfig,
  ChartContainer,
  ChartTooltip,
  ChartTooltipContent,
} from '../ui/chart';
import {
  BarChart,
  Bar,
  LineChart,
  Line,
  PieChart,
  Pie,
  AreaChart,
  Area,
  RadarChart,
  Radar,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  ScatterChart,
  Scatter,
  Treemap,
  XAxis,
  YAxis,
  CartesianGrid,
  ResponsiveContainer,
  Cell,
  Legend,
  Tooltip as RechartsTooltip,
} from 'recharts';
import {
  Eye,
  Trash2,
  Download,
  Share2,
  Maximize2,
  MoreVertical,
  TrendingUp,
  TrendingDown,
  Minus,
  BarChart3,
  LineChart as LineChartIcon,
  PieChart as PieChartIcon,
  Activity,
  Target,
  Zap,
  AlertCircle,
  Info,
} from 'lucide-react';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '../ui/dropdown-menu';

interface TileWithCard {
  id: number;
  dashboard_id: number;
  card_id: number;
  card: {
    id: number;
    name: string;
    display_name?: string;
    description?: string;
    visualization_type?: string;
    result_data?: any;
    metadata?: any;
  };
  position_x: number;
  position_y: number;
  width: number;
  height: number;
  options?: any;
  created_at: string;
  updated_at: string;
}

interface DynamicChartTileProps {
  tile: TileWithCard;
  viewMode: 'grid' | 'list' | 'masonry';
  onDelete: () => void;
  onViewDetails: () => void;
}

const CHART_COLORS = [
  '#8b5cf6', // Purple
  '#3b82f6', // Blue
  '#10b981', // Emerald
  '#f59e0b', // Amber
  '#ef4444', // Red
  '#ec4899', // Pink
  '#14b8a6', // Teal
  '#6366f1', // Indigo
];

const DynamicChartTile: React.FC<DynamicChartTileProps> = ({
  tile,
  viewMode,
  onDelete,
  onViewDetails,
}) => {
  const [isHovered, setIsHovered] = useState(false);

  // Extract and process data
  const { chartData, chartType, metrics } = useMemo(() => {
    const resultData = tile.card.result_data;
    if (!resultData) {
      return { chartData: [], chartType: 'bar', metrics: {} };
    }

    // Determine chart type from backend
    const vizType = tile.card.visualization_type || resultData.visualization_type || 'bar';
    
    // Extract data based on structure
    let data = [];
    let extractedMetrics = {};

    // Try different data structures
    if (resultData.data && Array.isArray(resultData.data)) {
      data = resultData.data;
    } else if (resultData.rows && Array.isArray(resultData.rows)) {
      data = resultData.rows;
    } else if (resultData.analysis?.distributions) {
      // Convert distributions to chart data
      const distributions = resultData.analysis.distributions;
      data = Object.entries(distributions).flatMap(([category, values]: [string, any]) => 
        Object.entries(values).map(([key, value]) => ({
          name: key,
          value: typeof value === 'number' ? value : 1,
          category,
        }))
      ).slice(0, 10);
    }

    // Extract metrics
    if (resultData.analysis?.keyMetrics) {
      extractedMetrics = resultData.analysis.keyMetrics;
    } else if (resultData.metrics) {
      extractedMetrics = resultData.metrics;
    }

    return {
      chartData: data,
      chartType: vizType.toLowerCase(),
      metrics: extractedMetrics,
    };
  }, [tile.card]);

  const renderChart = () => {
    if (!chartData || chartData.length === 0) {
      return (
        <div className="flex items-center justify-center h-48 text-gray-400">
          <div className="text-center">
            <AlertCircle className="w-8 h-8 mx-auto mb-2" />
            <p className="text-sm">No data available</p>
          </div>
        </div>
      );
    }

    const chartConfig = {
      value: {
        label: "Value",
        color: "hsl(var(--chart-1))",
      },
    } satisfies ChartConfig;

    switch (chartType) {
      case 'line':
      case 'time_series':
        return (
          <ChartContainer config={chartConfig} className="h-48 w-full">
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" className="stroke-gray-200" />
              <XAxis 
                dataKey="name" 
                className="text-xs"
                tick={{ fill: '#6b7280' }}
              />
              <YAxis 
                className="text-xs"
                tick={{ fill: '#6b7280' }}
              />
              <ChartTooltip content={<ChartTooltipContent />} />
              <Line
                type="monotone"
                dataKey="value"
                stroke="#8b5cf6"
                strokeWidth={2}
                dot={{ fill: '#8b5cf6', r: 4 }}
                activeDot={{ r: 6 }}
              />
            </LineChart>
          </ChartContainer>
        );

      case 'area':
        return (
          <ChartContainer config={chartConfig} className="h-48 w-full">
            <AreaChart data={chartData}>
              <defs>
                <linearGradient id="colorValue" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#8b5cf6" stopOpacity={0.3}/>
                  <stop offset="95%" stopColor="#8b5cf6" stopOpacity={0}/>
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" className="stroke-gray-200" />
              <XAxis 
                dataKey="name" 
                className="text-xs"
                tick={{ fill: '#6b7280' }}
              />
              <YAxis 
                className="text-xs"
                tick={{ fill: '#6b7280' }}
              />
              <ChartTooltip content={<ChartTooltipContent />} />
              <Area
                type="monotone"
                dataKey="value"
                stroke="#8b5cf6"
                fillOpacity={1}
                fill="url(#colorValue)"
              />
            </AreaChart>
          </ChartContainer>
        );

      case 'pie':
      case 'donut':
        return (
          <ChartContainer config={chartConfig} className="h-48 w-full">
            <PieChart>
              <Pie
                data={chartData}
                cx="50%"
                cy="50%"
                innerRadius={chartType === 'donut' ? 40 : 0}
                outerRadius={70}
                paddingAngle={2}
                dataKey="value"
              >
                {chartData.map((entry: any, index: number) => (
                  <Cell key={`cell-${index}`} fill={CHART_COLORS[index % CHART_COLORS.length]} />
                ))}
              </Pie>
              <ChartTooltip content={<ChartTooltipContent />} />
            </PieChart>
          </ChartContainer>
        );

      case 'scatter':
        return (
          <ChartContainer config={chartConfig} className="h-48 w-full">
            <ScatterChart>
              <CartesianGrid strokeDasharray="3 3" className="stroke-gray-200" />
              <XAxis 
                dataKey="x" 
                className="text-xs"
                tick={{ fill: '#6b7280' }}
              />
              <YAxis 
                dataKey="y"
                className="text-xs"
                tick={{ fill: '#6b7280' }}
              />
              <ChartTooltip content={<ChartTooltipContent />} />
              <Scatter data={chartData} fill="#8b5cf6" />
            </ScatterChart>
          </ChartContainer>
        );

      case 'radar':
        return (
          <ChartContainer config={chartConfig} className="h-48 w-full">
            <RadarChart data={chartData}>
              <PolarGrid stroke="#e5e7eb" />
              <PolarAngleAxis dataKey="name" className="text-xs" />
              <PolarRadiusAxis className="text-xs" />
              <Radar
                dataKey="value"
                stroke="#8b5cf6"
                fill="#8b5cf6"
                fillOpacity={0.6}
              />
            </RadarChart>
          </ChartContainer>
        );

      case 'bar':
      case 'column':
      default:
        return (
          <ChartContainer config={chartConfig} className="h-48 w-full">
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" className="stroke-gray-200" />
              <XAxis 
                dataKey="name" 
                className="text-xs"
                tick={{ fill: '#6b7280' }}
                angle={-45}
                textAnchor="end"
                height={60}
              />
              <YAxis 
                className="text-xs"
                tick={{ fill: '#6b7280' }}
              />
              <ChartTooltip content={<ChartTooltipContent />} />
              <Bar dataKey="value" radius={[4, 4, 0, 0]}>
                {chartData.map((entry: any, index: number) => (
                  <Cell key={`cell-${index}`} fill={CHART_COLORS[index % CHART_COLORS.length]} />
                ))}
              </Bar>
            </BarChart>
          </ChartContainer>
        );
    }
  };

  const getChartIcon = () => {
    switch (chartType) {
      case 'line':
      case 'area':
      case 'time_series':
        return <LineChartIcon className="w-4 h-4" />;
      case 'pie':
      case 'donut':
        return <PieChartIcon className="w-4 h-4" />;
      case 'scatter':
      case 'radar':
        return <Activity className="w-4 h-4" />;
      default:
        return <BarChart3 className="w-4 h-4" />;
    }
  };

  const formatTimestamp = (timestamp: string) => {
    const date = new Date(timestamp);
    return date.toLocaleDateString('en-US', { 
      month: 'short', 
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  return (
    <Card 
      className={`
        relative overflow-hidden transition-all duration-300
        ${isHovered ? 'shadow-xl scale-[1.02]' : 'shadow-lg'}
        ${viewMode === 'list' ? 'flex flex-row' : ''}
        ${viewMode === 'masonry' ? 'break-inside-avoid' : ''}
        hover:border-purple-200
      `}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
    >
      {/* Gradient accent */}
      <div className="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-purple-600 to-blue-600"></div>

      <CardHeader className={viewMode === 'list' ? 'flex-shrink-0 w-1/3' : ''}>
        <div className="flex items-start justify-between">
          <div className="flex items-start space-x-3">
            <div className="w-10 h-10 bg-gradient-to-br from-purple-100 to-blue-100 rounded-lg flex items-center justify-center">
              {getChartIcon()}
            </div>
            <div>
              <CardTitle className="text-base line-clamp-1">
                {tile.card.display_name || tile.card.name}
              </CardTitle>
              <CardDescription className="text-xs mt-1">
                {formatTimestamp(tile.updated_at)}
              </CardDescription>
            </div>
          </div>
          
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="ghost" size="sm" className="h-8 w-8 p-0">
                <MoreVertical className="h-4 w-4" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" className="w-48">
              <DropdownMenuItem onClick={onViewDetails}>
                <Eye className="mr-2 h-4 w-4" />
                View Details
              </DropdownMenuItem>
              <DropdownMenuItem>
                <Maximize2 className="mr-2 h-4 w-4" />
                Fullscreen
              </DropdownMenuItem>
              <DropdownMenuItem>
                <Download className="mr-2 h-4 w-4" />
                Export
              </DropdownMenuItem>
              <DropdownMenuItem>
                <Share2 className="mr-2 h-4 w-4" />
                Share
              </DropdownMenuItem>
              <DropdownMenuSeparator />
              <DropdownMenuItem className="text-red-600" onClick={onDelete}>
                <Trash2 className="mr-2 h-4 w-4" />
                Delete
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>

        {/* Quick metrics */}
        {Object.keys(metrics).length > 0 && (
          <div className="flex items-center space-x-2 mt-3">
            <Badge variant="outline" className="text-xs">
              <TrendingUp className="w-3 h-3 mr-1" />
              +12.5%
            </Badge>
            <Badge variant="outline" className="text-xs">
              <Zap className="w-3 h-3 mr-1" />
              Live
            </Badge>
          </div>
        )}
      </CardHeader>

      <CardContent className={viewMode === 'list' ? 'flex-1' : ''}>
        {renderChart()}
        
        {/* Hover overlay with actions */}
        {isHovered && (
          <div className="absolute inset-0 bg-gradient-to-t from-black/20 to-transparent pointer-events-none"></div>
        )}
      </CardContent>
    </Card>
  );
};

export default DynamicChartTile;