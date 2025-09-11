import React, { useState, useEffect } from 'react';
import { useLanguage } from '@/contexts/LanguageContext';
import { useTheme } from '@/contexts/ThemeContext';
import api from '../services/api';
import { Plus, AlertTriangle, X, RefreshCw, Sparkles, Activity, Zap } from 'lucide-react';
import DynamicInsightsDashboard from './DynamicInsightsDashboard';
import DynamicDashboardTile from './DynamicDashboardTile';
import { Card, CardContent } from './ui/card';
import { Button } from './ui/button';
import { Badge } from './ui/badge';
import { Alert, AlertDescription } from './ui/alert';
import { Skeleton } from './ui/skeleton';


interface ICard {
  id: number;
  name: string;
  display_name?: string;
  description?: string;
  collection_id: number;
  owner_user_id: string;
  datasource_id: string;
  sql: string;
  params: Record<string, any>;
  viz_spec: any;
  nl_prompt: string;
  created_at: string;
}

interface Tile {
  id: number;
  dashboard_id: number;
  card_id: number;
  layout_x: number;
  layout_y: number;
  layout_w: number;
  layout_h: number;
  created_at: string;
}

interface TileWithCard extends Tile {
  card: ICard;
  data?: {
    columns: string[];
    rows: any[][];
    viz_spec: any;
  };
  loading?: boolean;
  error?: string;
}

interface DashboardGridProps {
  dashboardId: number;
  dashboardName: string;
}

const DashboardGrid: React.FC<DashboardGridProps> = ({ dashboardId, dashboardName }) => {
  const { t } = useLanguage();
  const { resolvedTheme } = useTheme();
  const [tiles, setTiles] = useState<TileWithCard[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedInsights, setSelectedInsights] = useState<any>(null);
  const [showInsightsModal, setShowInsightsModal] = useState(false);
  const [dataCache, setDataCache] = useState<Map<number, any>>(new Map());
  const [lastFetch, setLastFetch] = useState<number>(0);
  const [refreshing, setRefreshing] = useState(false);
  const [deleteModal, setDeleteModal] = useState<{ isOpen: boolean; tileId: number | null; tileName: string }>({ 
    isOpen: false, 
    tileId: null, 
    tileName: '' 
  });

  const fetchTiles = async (forceRefresh = false) => {
    // Check cache validity (5 minutes)
    const now = Date.now();
    if (!forceRefresh && lastFetch && (now - lastFetch) < 300000 && tiles.length > 0) {
      return; // Use cached data
    }

    if (forceRefresh) setRefreshing(true);

    try {
      // Fetch all tiles first
      const tilesResponse = await api.get(`/dashboards/${dashboardId}/tiles`);
      
      if (!tilesResponse.data || tilesResponse.data.length === 0) {
        setTiles([]);
        setLoading(false);
        setRefreshing(false);
        return;
      }

      // Get unique card IDs to batch fetch
      const uniqueCardIds = [...new Set(tilesResponse.data.map((t: Tile) => t.card_id))];
      
      // Initialize tiles with loading state
      const initialTiles: TileWithCard[] = tilesResponse.data.map((tile: Tile) => ({
        ...tile,
        card: { id: tile.card_id } as ICard,
        loading: true
      }));
      setTiles(initialTiles);
      setLoading(false);

      // Batch fetch cards and their data in parallel
      const cardPromises = uniqueCardIds.map(async (cardId: any) => {
        // Check cache first
        if (!forceRefresh && dataCache.has(cardId)) {
          return { cardId, card_id: cardId, ...dataCache.get(cardId) };
        }

        try {
          const [cardResponse, dataResponse] = await Promise.all([
            api.get(`/cards/${cardId}`),
            api.post(`/cards/${cardId}/run`, { params: {} }).catch(() => null)
          ]);
          
          const result = {
            cardId,
            card_id: cardId,
            card: cardResponse.data,
            data: dataResponse?.data || null
          };
          
          // Update cache
          dataCache.set(cardId, result);
          return result;
        } catch (error) {
          console.error(`Failed to fetch card ${cardId}:`, error);
          return { cardId, card_id: cardId, error: 'Failed to load' };
        }
      });

      const cardResults = await Promise.all(cardPromises);
      const cardMap = new Map(cardResults.map(r => [r.cardId || r.card_id, r]));

      // Update tiles with fetched data
      const updatedTiles: TileWithCard[] = tilesResponse.data.map((tile: Tile) => {
        const cardData = cardMap.get(tile.card_id);
        return {
          ...tile,
          card: cardData?.card || { id: tile.card_id } as ICard,
          data: cardData?.data,
          loading: false,
          error: cardData?.error
        };
      });

      setTiles(updatedTiles);
      setDataCache(new Map(cardMap));
      setLastFetch(now);
      setRefreshing(false);
    } catch (error) {
      console.error('Failed to fetch dashboard tiles:', error);
      setError(t('dashboardGrid.errorLoading'));
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    fetchTiles();
    
    // Set up auto-refresh every 5 minutes
    const interval = setInterval(() => {
      fetchTiles(false); // Use cache if valid
    }, 300000);
    
    return () => clearInterval(interval);
  }, [dashboardId]);

  const handleDeleteTile = (tileId: number, tileName: string) => {
    setDeleteModal({ isOpen: true, tileId, tileName });
  };

  if (loading) {
    return (
      <div className="p-8 text-center">
        <div className="animate-spin w-8 h-8 border-4 border-t-transparent rounded-full mx-auto mb-4 border-primary"></div>
        <p className="text-muted-foreground">{t('dashboardGrid.loading')}</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-8 text-center text-destructive">
        <p>{error}</p>
      </div>
    );
  }

  return (
    <>
      {/* Delete Confirmation Modal */}
      {deleteModal.isOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <div
            className="absolute inset-0 bg-background/80 backdrop-blur-sm transition-opacity"
            onClick={() => setDeleteModal({ isOpen: false, tileId: null, tileName: '' })}
          />
          
          <div className={`relative rounded-2xl shadow-2xl max-w-md w-full transform transition-all animate-in fade-in slide-in-from-bottom-4 duration-300 ${
            resolvedTheme === 'cosmic'
              ? 'bg-black/90 border border-cyan-500/30'
              : resolvedTheme === 'dark'
              ? 'bg-card border border-gray-700'
              : 'bg-white'
          }`}>
            <div className="relative overflow-hidden">
              <div className={`absolute inset-0 opacity-10 ${
                resolvedTheme === 'cosmic'
                  ? 'bg-gradient-to-br from-purple-500 to-cyan-600'
                  : 'bg-gradient-to-br from-red-500 to-pink-600'
              }`} />
              <div className="relative p-6 pb-4">
                <div className="flex items-start justify-between">
                  <div className="flex items-center space-x-3">
                    <div className={`flex-shrink-0 w-12 h-12 rounded-full flex items-center justify-center ${
                      resolvedTheme === 'cosmic'
                        ? 'bg-purple-900/50 border border-purple-500/30'
                        : resolvedTheme === 'dark'
                        ? 'bg-red-900/50 border border-red-700/30'
                        : 'bg-red-100'
                    }`}>
                      <AlertTriangle className={`w-6 h-6 ${
                        resolvedTheme === 'cosmic'
                          ? 'text-purple-400'
                          : resolvedTheme === 'dark'
                          ? 'text-red-400'
                          : 'text-red-600'
                      }`} />
                    </div>
                    <div>
                      <h3 className={`text-xl font-semibold ${
                        resolvedTheme === 'cosmic'
                          ? 'text-cyan-100'
                          : resolvedTheme === 'dark'
                          ? 'text-foreground'
                          : 'text-foreground'
                      }`}>{t('dashboardGrid.removeTileTitle')}</h3>
                      <p className={`text-sm mt-0.5 ${
                        resolvedTheme === 'cosmic'
                          ? 'text-cyan-300'
                          : resolvedTheme === 'dark'
                          ? 'text-muted-foreground'
                          : 'text-gray-500'
                      }`}>{t('dashboardGrid.removeTileSubtitle')}</p>
                    </div>
                  </div>
                  <button
                    onClick={() => setDeleteModal({ isOpen: false, tileId: null, tileName: '' })}
                    className={`transition-colors ${
                      resolvedTheme === 'cosmic'
                        ? 'text-cyan-400 hover:text-cyan-300'
                        : resolvedTheme === 'dark'
                        ? 'text-muted-foreground hover:text-muted-foreground'
                        : 'text-muted-foreground hover:text-muted-foreground'
                    }`}
                  >
                    <X className="w-5 h-5" />
                  </button>
                </div>
              </div>
            </div>
            
            <div className="px-6 py-8">
              <div className={`rounded-xl p-4 ${
                resolvedTheme === 'cosmic'
                  ? 'bg-amber-900/30 border border-amber-500/30'
                  : resolvedTheme === 'dark'
                  ? 'bg-amber-900/20 border border-amber-700/50'
                  : 'bg-amber-50 border border-amber-200'
              }`}>
                <p className={`text-sm text-center ${
                  resolvedTheme === 'cosmic'
                    ? 'text-amber-200'
                    : resolvedTheme === 'dark'
                    ? 'text-amber-300'
                    : 'text-amber-800'
                }`}>
                  {t('dashboardGrid.confirmRemove').replace('{{name}}', deleteModal.tileName)}
                </p>
                <p className={`text-xs mt-2 text-center ${
                  resolvedTheme === 'cosmic'
                    ? 'text-amber-300'
                    : resolvedTheme === 'dark'
                    ? 'text-amber-400'
                    : 'text-amber-600'
                }`}>
                  {t('dashboardGrid.removeWarning')}
                </p>
              </div>
              
              <div className="flex gap-3 mt-8">
                <button
                  onClick={() => setDeleteModal({ isOpen: false, tileId: null, tileName: '' })}
                  className={`flex-1 px-4 py-2.5 font-medium rounded-xl transition-all hover:shadow-md ${
                    resolvedTheme === 'cosmic'
                      ? 'bg-card/50 hover:bg-muted/50 text-cyan-200 border border-cyan-500/30'
                      : resolvedTheme === 'dark'
                      ? 'bg-muted hover:bg-gray-600 text-gray-200'
                      : 'bg-gray-100 hover:bg-gray-200 text-gray-700'
                  }`}
                >
                  {t('common.cancel')}
                </button>
                <button
                  onClick={async () => {
                    if (deleteModal.tileId) {
                      try {
                        await api.delete(`/dashboards/${dashboardId}/tiles/${deleteModal.tileId}`);
                        // Remove from cache
                        const tileToDelete = tiles.find(t => t.id === deleteModal.tileId);
                        if (tileToDelete) {
                          dataCache.delete(tileToDelete.card_id);
                        }
                        fetchTiles(true); // Force refresh
                        setDeleteModal({ isOpen: false, tileId: null, tileName: '' });
                      } catch (error) {
                        console.error('Failed to delete tile:', error);
                      }
                    }
                  }}
                  className="flex-1 px-4 py-2.5 bg-gradient-to-r from-red-500 to-red-600 hover:from-red-600 hover:to-red-700 text-white font-medium rounded-xl transition-all hover:shadow-lg transform hover:scale-105"
                >
                  {t('dashboardGrid.removeTileButton')}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      <div className={`flex-1 ${
        resolvedTheme === 'cosmic'
          ? 'bg-gradient-to-br from-black via-purple-900/20 to-cyan-900/20 relative overflow-hidden'
          : resolvedTheme === 'dark'
          ? 'bg-gradient-to-br from-gray-900 to-gray-800'
          : 'bg-gradient-to-br from-gray-50 via-purple-50/20 to-blue-50/20'
      }`}>
        {/* Cosmic Background Effects */}
        {resolvedTheme === 'cosmic' && (
          <>
            <div className="absolute inset-0 overflow-hidden pointer-events-none">
              <div className="absolute -top-40 -right-40 w-80 h-80 bg-purple-500/20 rounded-full blur-3xl animate-pulse"></div>
              <div className="absolute -bottom-40 -left-40 w-80 h-80 bg-cyan-500/20 rounded-full blur-3xl animate-pulse delay-1000"></div>
              <div className="absolute top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2 w-96 h-96 bg-violet-500/10 rounded-full blur-3xl animate-pulse delay-500"></div>
            </div>
          </>
        )}
        
        {/* Enhanced Header */}
        <div className={`border-b px-6 py-4 relative z-10 ${
          resolvedTheme === 'cosmic'
            ? 'bg-black/30 border-cyan-500/30 cosmic-glow'
            : resolvedTheme === 'dark'
            ? 'bg-background/90 border-border shadow-2xl'
            : 'bg-background border-border'
        }`}>
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-4">
              <div className="relative">
                {resolvedTheme === 'cosmic' ? (
                  <>
                    <div className="absolute inset-0 bg-gradient-to-r from-purple-600 to-cyan-600 blur-lg opacity-25"></div>
                    <h1 className="relative text-2xl font-bold bg-gradient-to-r from-purple-600 to-cyan-600 bg-clip-text text-transparent cosmic-text-glow">
                      {dashboardName}
                    </h1>
                  </>
                ) : resolvedTheme === 'dark' ? (
                  <h1 className="text-2xl font-bold text-foreground">
                    {dashboardName}
                  </h1>
                ) : (
                  <>
                    <div className="absolute inset-0 bg-gradient-to-r from-purple-600 to-blue-600 blur-lg opacity-25"></div>
                    <h1 className="relative text-2xl font-bold bg-gradient-to-r from-purple-600 to-blue-600 bg-clip-text text-transparent">
                      {dashboardName}
                    </h1>
                  </>
                )}
              </div>
              <Badge variant="outline" className={`${
                resolvedTheme === 'cosmic'
                  ? 'border-cyan-500/30 text-cyan-300 cosmic-glow'
                  : resolvedTheme === 'dark'
                  ? 'border-border text-muted-foreground'
                  : 'border-purple-200 text-purple-700'
              }`}>
                <Sparkles className="w-3 h-3 mr-1" />
                {tiles.length} {t('dashboardGrid.tiles')}
              </Badge>
            </div>
            
            <div className="flex items-center space-x-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => fetchTiles(true)}
                disabled={refreshing}
                className={`${
                  resolvedTheme === 'cosmic'
                    ? 'border-cyan-500/30 text-cyan-300 hover:bg-cyan-900/30 cosmic-glow'
                    : resolvedTheme === 'dark'
                    ? 'border-border text-muted-foreground hover:bg-muted'
                    : 'border-gray-200'
                }`}
              >
                <RefreshCw className={`w-4 h-4 mr-2 ${refreshing ? 'animate-spin' : ''}`} />
                {t('common.refresh')}
              </Button>
            </div>
          </div>

          {/* Quick Stats Bar */}
          <div className="flex items-center space-x-6 mt-4">
            <div className="flex items-center space-x-2">
              <div className={`w-2 h-2 rounded-full animate-pulse ${
                resolvedTheme === 'cosmic'
                  ? 'bg-green-400'
                  : resolvedTheme === 'dark'
                  ? 'bg-green-400'
                  : 'bg-green-500'
              }`}></div>
              <span className={`text-sm ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-300'
                  : resolvedTheme === 'dark'
                  ? 'text-muted-foreground'
                  : 'text-muted-foreground'
              }`}>{t('dashboardGrid.liveData')}</span>
            </div>
            <div className="flex items-center space-x-2">
              <Zap className={`w-4 h-4 ${
                resolvedTheme === 'cosmic'
                  ? 'text-yellow-400'
                  : resolvedTheme === 'dark'
                  ? 'text-yellow-400'
                  : 'text-yellow-500'
              }`} />
              <span className={`text-sm ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-300'
                  : resolvedTheme === 'dark'
                  ? 'text-muted-foreground'
                  : 'text-muted-foreground'
              }`}>{t('dashboardGrid.autoRefresh')}</span>
            </div>
            <div className="flex items-center space-x-2">
              <Activity className={`w-4 h-4 ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-400'
                  : resolvedTheme === 'dark'
                  ? 'text-blue-400'
                  : 'text-blue-500'
              }`} />
              <span className={`text-sm ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-300'
                  : resolvedTheme === 'dark'
                  ? 'text-muted-foreground'
                  : 'text-muted-foreground'
              }`}>{t('dashboardGrid.lastUpdated')}</span>
            </div>
          </div>
        </div>

        <div className="p-6">

        {tiles.length === 0 ? (
          <Card className={`border-dashed border-2 ${
            resolvedTheme === 'cosmic'
              ? 'border-cyan-500/30 bg-black/30 cosmic-glow'
              : resolvedTheme === 'dark'
              ? 'border-border bg-card/50'
              : 'border-gray-300 bg-gray-50/50'
          }`}>
            <CardContent className="flex flex-col items-center justify-center py-16">
              <div className={`w-20 h-20 rounded-full flex items-center justify-center mb-4 ${
                resolvedTheme === 'cosmic'
                  ? 'bg-gradient-to-br from-purple-500/20 to-cyan-500/20 cosmic-glow'
                  : resolvedTheme === 'dark'
                  ? 'bg-gradient-to-br from-gray-700 to-gray-600'
                  : 'bg-gradient-to-br from-purple-100 to-blue-100'
              }`}>
                <Plus className={`w-10 h-10 ${
                  resolvedTheme === 'cosmic'
                    ? 'text-cyan-400'
                    : resolvedTheme === 'dark'
                    ? 'text-muted-foreground'
                    : 'text-purple-600'
                }`} />
              </div>
              <h3 className={`text-lg font-semibold mb-2 ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-100 cosmic-text-glow'
                  : resolvedTheme === 'dark'
                  ? 'text-foreground'
                  : 'text-foreground'
              }`}>{t('dashboardGrid.noTiles')}</h3>
              <p className={`text-center max-w-sm ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-300'
                  : resolvedTheme === 'dark'
                  ? 'text-muted-foreground'
                  : 'text-gray-500'
              }`}>
                {t('dashboardGrid.noTilesDescription')}
              </p>
            </CardContent>
          </Card>
        ) : (
          <div 
            className="grid gap-6"
            style={{
              gridTemplateColumns: 'repeat(12, 1fr)',
              gridAutoRows: 'minmax(600px, auto)'
            }}
          >
            {tiles.map((tile) => {
              // Show loading state for tiles still loading
              if (tile.loading) {
                return (
                  <div
                    key={tile.id}
                    style={{
                      gridColumn: `span ${tile.layout_w}`,
                      gridRow: 'span 1'
                    }}
                    className={`rounded-xl shadow-sm border p-6 ${
                      resolvedTheme === 'cosmic'
                        ? 'bg-black/30 border-cyan-500/30 cosmic-glow'
                        : resolvedTheme === 'dark'
                        ? 'bg-card border-gray-700'
                        : 'bg-white border-gray-200'
                    }`}
                  >
                    <div className="animate-pulse">
                      <div className={`h-4 rounded w-3/4 mb-4 ${
                        resolvedTheme === 'cosmic'
                          ? 'bg-cyan-900/50'
                          : resolvedTheme === 'dark'
                          ? 'bg-muted'
                          : 'bg-gray-200'
                      }`}></div>
                      <div className={`h-32 rounded mb-4 ${
                        resolvedTheme === 'cosmic'
                          ? 'bg-cyan-900/30'
                          : resolvedTheme === 'dark'
                          ? 'bg-muted'
                          : 'bg-gray-100'
                      }`}></div>
                      <div className={`h-4 rounded w-1/2 ${
                        resolvedTheme === 'cosmic'
                          ? 'bg-cyan-900/50'
                          : resolvedTheme === 'dark'
                          ? 'bg-muted'
                          : 'bg-gray-200'
                      }`}></div>
                    </div>
                  </div>
                );
              }

              // Show error state if failed to load
              if (tile.error) {
                return (
                  <div
                    key={tile.id}
                    style={{
                      gridColumn: `span ${tile.layout_w}`,
                      gridRow: 'span 1'
                    }}
                    className={`rounded-xl shadow-sm border p-6 ${
                      resolvedTheme === 'cosmic'
                        ? 'bg-black/30 border-red-500/30 cosmic-glow'
                        : resolvedTheme === 'dark'
                        ? 'bg-card border-red-600'
                        : 'bg-white border-red-200'
                    }`}
                  >
                    <div className={`text-center ${
                      resolvedTheme === 'cosmic'
                        ? 'text-red-400'
                        : resolvedTheme === 'dark'
                        ? 'text-red-400'
                        : 'text-red-600'
                    }`}>
                      <AlertTriangle className="w-12 h-12 mx-auto mb-2" />
                      <p className="font-medium">{t('dashboardGrid.failedToLoadTile')}</p>
                      <p className={`text-sm mt-2 ${
                        resolvedTheme === 'cosmic'
                          ? 'text-cyan-300'
                          : resolvedTheme === 'dark'
                          ? 'text-muted-foreground'
                          : 'text-muted-foreground'
                      }`}>{tile.error}</p>
                      <button
                        onClick={() => fetchTiles(true)}
                        className={`mt-4 px-4 py-2 rounded-lg transition-colors ${
                          resolvedTheme === 'cosmic'
                            ? 'bg-red-900/30 hover:bg-red-800/40 text-red-300 border border-red-500/30 cosmic-glow'
                            : resolvedTheme === 'dark'
                            ? 'bg-red-900/30 hover:bg-red-800/40 text-red-300 border border-red-600'
                            : 'bg-red-100 hover:bg-red-200 text-red-700'
                        }`}
                      >
                        {t('common.retry')}
                      </button>
                    </div>
                  </div>
                );
              }

              // Get insights data - viz_spec contains the full insights data
              let insights = tile.card?.viz_spec || tile.data;
              
              // Log for debugging
              console.log('Tile insights data:', {
                tileId: tile.id,
                cardId: tile.card_id,
                cardName: tile.card?.name,
                hasVizSpec: !!tile.card?.viz_spec,
                vizSpecKeys: tile.card?.viz_spec ? Object.keys(tile.card.viz_spec) : [],
                extractedInsights: insights
              });

              return (
                <div
                  key={tile.id}
                  style={{
                    gridColumn: `span ${tile.layout_w}`,
                    gridRow: 'span 1'
                  }}
                >
                  <DynamicDashboardTile
                    insights={insights}
                    onDelete={() => handleDeleteTile(tile.id, tile.card?.display_name || tile.card?.name || 'Tile')}
                    onViewDetails={() => {
                      // Pass the full insights data including visualization
                      setSelectedInsights({
                        data: insights,
                        connectionId: insights?.data?.connectionId || null,
                        query: tile.card?.nl_prompt || tile.card?.name || t('dashboardTile.dataAnalysis'),
                        visualizationData: insights?.visualization || 
                                         insights?.visualizations ||
                                         (insights?.originalData?.visualizationData ? insights.originalData.visualizationData[0] : null),
                        cachedData: insights?.cachedData || insights?.originalData?.cachedData || []
                      });
                      setShowInsightsModal(true);
                    }}
                  />
                </div>
              );
            })}
          </div>
        )}
        </div>
      </div>
      
      {/* Insights Modal */}
      {showInsightsModal && selectedInsights && (
        <DynamicInsightsDashboard
          isOpen={showInsightsModal}
          onClose={() => {
            setShowInsightsModal(false);
            setSelectedInsights(null);
          }}
          insightsData={selectedInsights.data}
          connectionId={selectedInsights.connectionId}
          userQuery={selectedInsights.query}
          visualizationData={selectedInsights.visualizationData}
          cachedData={selectedInsights.cachedData}
          isFromDashboard={true}
        />
      )}
    </>
  );
};

export default DashboardGrid;