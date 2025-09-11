import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { Badge } from './ui/badge';
import { ScrollArea } from './ui/scroll-area';
import { Tabs, TabsContent, TabsList, TabsTrigger } from './ui/tabs';
import { Alert, AlertDescription } from './ui/alert';
import { Skeleton } from './ui/skeleton';
import { 
  Plus, 
  BarChart3, 
  LineChart, 
  PieChart, 
  TrendingUp, 
  Activity,
  Zap,
  Target,
  Sparkles,
  ChevronRight,
  Eye,
  Trash2,
  RefreshCw,
  Download,
  Share2,
  Settings,
  Grid3x3,
  LayoutGrid,
  Square,
  Info,
  AlertTriangle
} from 'lucide-react';
import api from '../services/api';
import DynamicChartTile from './charts/DynamicChartTile';
import InsightsSummary from './InsightsSummary';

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

interface EnhancedDashboardGridProps {
  dashboardId: number;
  dashboardName: string;
}

const EnhancedDashboardGrid: React.FC<EnhancedDashboardGridProps> = ({ 
  dashboardId, 
  dashboardName 
}) => {
  const [tiles, setTiles] = useState<TileWithCard[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [viewMode, setViewMode] = useState<'grid' | 'list' | 'masonry'>('grid');
  const [selectedTile, setSelectedTile] = useState<TileWithCard | null>(null);
  const [showInsightsModal, setShowInsightsModal] = useState(false);

  useEffect(() => {
    fetchTiles();
    const interval = setInterval(() => fetchTiles(false), 300000); // Refresh every 5 minutes
    return () => clearInterval(interval);
  }, [dashboardId]);

  const fetchTiles = async (showLoader = true) => {
    if (showLoader) setLoading(true);
    setError(null);
    
    try {
      const response = await api.get(`/dashboards/${dashboardId}/tiles`);
      const tilesData = response.data;
      
      // Fetch detailed card data for each tile
      const tilesWithDetails = await Promise.all(
        tilesData.map(async (tile: any) => {
          try {
            const cardResponse = await api.get(`/cards/${tile.card_id}`);
            return { ...tile, card: cardResponse.data };
          } catch {
            return tile;
          }
        })
      );
      
      setTiles(tilesWithDetails);
    } catch (err: any) {
      setError(err.message || 'Failed to load dashboard tiles');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  const handleRefresh = () => {
    setRefreshing(true);
    fetchTiles(false);
  };

  const handleDeleteTile = async (tileId: number) => {
    try {
      await api.delete(`/tiles/${tileId}`);
      setTiles(prev => prev.filter(t => t.id !== tileId));
    } catch (err) {
      console.error('Failed to delete tile:', err);
    }
  };

  const getVisualizationIcon = (type?: string) => {
    switch (type?.toLowerCase()) {
      case 'bar':
      case 'column':
        return <BarChart3 className="w-4 h-4" />;
      case 'line':
      case 'area':
        return <LineChart className="w-4 h-4" />;
      case 'pie':
      case 'donut':
        return <PieChart className="w-4 h-4" />;
      case 'metric':
      case 'gauge':
        return <Target className="w-4 h-4" />;
      case 'trend':
        return <TrendingUp className="w-4 h-4" />;
      default:
        return <Activity className="w-4 h-4" />;
    }
  };

  if (loading) {
    return (
      <div className="flex-1 p-6">
        <div className="space-y-4">
          <div className="flex items-center justify-between mb-6">
            <div>
              <h1 className="text-2xl font-bold bg-gradient-to-r from-purple-600 to-blue-600 bg-clip-text text-transparent">
                {dashboardName}
              </h1>
              <p className="text-gray-500 text-sm mt-1">Loading dashboard...</p>
            </div>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {[1, 2, 3].map((i) => (
              <Card key={i} className="overflow-hidden">
                <CardHeader className="space-y-2">
                  <Skeleton className="h-4 w-3/4" />
                  <Skeleton className="h-3 w-1/2" />
                </CardHeader>
                <CardContent>
                  <Skeleton className="h-48 w-full" />
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex-1 p-6">
        <Alert className="border-red-200 bg-red-50">
          <AlertTriangle className="h-4 w-4 text-red-600" />
          <AlertDescription className="text-red-800">
            {error}
          </AlertDescription>
        </Alert>
      </div>
    );
  }

  return (
    <div className="flex-1 flex flex-col bg-gradient-to-br from-gray-50 via-purple-50/20 to-blue-50/20">
      {/* Enhanced Header */}
      <div className="bg-white border-b border-gray-200 px-6 py-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-4">
            <div className="relative">
              <div className="absolute inset-0 bg-gradient-to-r from-purple-600 to-blue-600 blur-lg opacity-25"></div>
              <h1 className="relative text-2xl font-bold bg-gradient-to-r from-purple-600 to-blue-600 bg-clip-text text-transparent">
                {dashboardName}
              </h1>
            </div>
            <Badge variant="outline" className="border-purple-200 text-purple-700">
              <Sparkles className="w-3 h-3 mr-1" />
              {tiles.length} tiles
            </Badge>
          </div>
          
          <div className="flex items-center space-x-2">
            {/* View Mode Selector */}
            <div className="flex items-center bg-gray-100 rounded-lg p-1">
              <Button
                variant={viewMode === 'grid' ? 'default' : 'ghost'}
                size="sm"
                onClick={() => setViewMode('grid')}
                className="h-8 px-3"
              >
                <Grid3x3 className="w-4 h-4" />
              </Button>
              <Button
                variant={viewMode === 'list' ? 'default' : 'ghost'}
                size="sm"
                onClick={() => setViewMode('list')}
                className="h-8 px-3"
              >
                <LayoutGrid className="w-4 h-4" />
              </Button>
              <Button
                variant={viewMode === 'masonry' ? 'default' : 'ghost'}
                size="sm"
                onClick={() => setViewMode('masonry')}
                className="h-8 px-3"
              >
                <Square className="w-4 h-4" />
              </Button>
            </div>

            <Button
              variant="outline"
              size="sm"
              onClick={handleRefresh}
              disabled={refreshing}
              className="border-gray-200"
            >
              <RefreshCw className={`w-4 h-4 mr-2 ${refreshing ? 'animate-spin' : ''}`} />
              Refresh
            </Button>
            
            <Button
              variant="outline"
              size="sm"
              className="border-gray-200"
            >
              <Download className="w-4 h-4 mr-2" />
              Export
            </Button>
            
            <Button
              className="bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-700 hover:to-blue-700"
              size="sm"
            >
              <Plus className="w-4 h-4 mr-2" />
              Add Tile
            </Button>
          </div>
        </div>

        {/* Quick Stats Bar */}
        <div className="flex items-center space-x-6 mt-4">
          <div className="flex items-center space-x-2">
            <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
            <span className="text-sm text-gray-600">Live data</span>
          </div>
          <div className="flex items-center space-x-2">
            <Zap className="w-4 h-4 text-yellow-500" />
            <span className="text-sm text-gray-600">Auto-refresh: 5 min</span>
          </div>
          <div className="flex items-center space-x-2">
            <Activity className="w-4 h-4 text-blue-500" />
            <span className="text-sm text-gray-600">Last updated: Just now</span>
          </div>
        </div>
      </div>

      {/* Dashboard Content */}
      <ScrollArea className="flex-1 p-6">
        {tiles.length === 0 ? (
          <Card className="border-dashed border-2 border-gray-300 bg-gray-50/50">
            <CardContent className="flex flex-col items-center justify-center py-16">
              <div className="w-20 h-20 bg-gradient-to-br from-purple-100 to-blue-100 rounded-full flex items-center justify-center mb-4">
                <Plus className="w-10 h-10 text-purple-600" />
              </div>
              <h3 className="text-lg font-semibold text-gray-900 mb-2">No tiles yet</h3>
              <p className="text-gray-500 text-center max-w-sm mb-6">
                Start by asking questions in the AI chat and adding charts to this dashboard.
              </p>
              <Button className="bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-700 hover:to-blue-700">
                <Plus className="w-4 h-4 mr-2" />
                Create Your First Tile
              </Button>
            </CardContent>
          </Card>
        ) : (
          <div className={`
            ${viewMode === 'grid' ? 'grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6' : ''}
            ${viewMode === 'list' ? 'space-y-4' : ''}
            ${viewMode === 'masonry' ? 'columns-1 md:columns-2 lg:columns-3 gap-6 space-y-6' : ''}
          `}>
            {tiles.map((tile) => (
              <DynamicChartTile
                key={tile.id}
                tile={tile}
                viewMode={viewMode}
                onDelete={() => handleDeleteTile(tile.id)}
                onViewDetails={() => {
                  setSelectedTile(tile);
                  setShowInsightsModal(true);
                }}
              />
            ))}
          </div>
        )}
      </ScrollArea>

      {/* Insights Modal */}
      {showInsightsModal && selectedTile && (
        <InsightsSummary
          insights={selectedTile.card.result_data}
          onClose={() => {
            setShowInsightsModal(false);
            setSelectedTile(null);
          }}
        />
      )}
    </div>
  );
};

export default EnhancedDashboardGrid;