import React, { useState, useEffect } from 'react';
import api from '../services/api';
import { Plus, AlertTriangle, X } from 'lucide-react';
import DynamicInsightsDashboard from './DynamicInsightsDashboard';
import DynamicDashboardTile from './DynamicDashboardTile';


interface Card {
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
  card: Card;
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
  const [tiles, setTiles] = useState<TileWithCard[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedInsights, setSelectedInsights] = useState<any>(null);
  const [showInsightsModal, setShowInsightsModal] = useState(false);
  const [dataCache, setDataCache] = useState<Map<number, any>>(new Map());
  const [lastFetch, setLastFetch] = useState<number>(0);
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

    try {
      // Fetch all tiles first
      const tilesResponse = await api.get(`/dashboards/${dashboardId}/tiles`);
      
      if (!tilesResponse.data || tilesResponse.data.length === 0) {
        setTiles([]);
        setLoading(false);
        return;
      }

      // Get unique card IDs to batch fetch
      const uniqueCardIds = [...new Set(tilesResponse.data.map((t: Tile) => t.card_id))];
      
      // Initialize tiles with loading state
      const initialTiles: TileWithCard[] = tilesResponse.data.map((tile: Tile) => ({
        ...tile,
        card: { id: tile.card_id } as Card,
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
          card: cardData?.card || { id: tile.card_id } as Card,
          data: cardData?.data,
          loading: false,
          error: cardData?.error
        };
      });

      setTiles(updatedTiles);
      setDataCache(new Map(cardMap));
      setLastFetch(now);
    } catch (error) {
      console.error('Failed to fetch dashboard tiles:', error);
      setError('Failed to load dashboard tiles');
      setLoading(false);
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
        <div className="animate-spin w-8 h-8 border-4 border-blue-500 border-t-transparent rounded-full mx-auto mb-4"></div>
        <p className="text-gray-600">Loading dashboard...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-8 text-center text-red-600">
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
            className="absolute inset-0 bg-black/60 backdrop-blur-sm transition-opacity" 
            onClick={() => setDeleteModal({ isOpen: false, tileId: null, tileName: '' })}
          />
          
          <div className="relative bg-white rounded-2xl shadow-2xl max-w-md w-full transform transition-all animate-in fade-in slide-in-from-bottom-4 duration-300">
            <div className="relative overflow-hidden">
              <div className="absolute inset-0 bg-gradient-to-br from-red-500 to-pink-600 opacity-10" />
              <div className="relative p-6 pb-4">
                <div className="flex items-start justify-between">
                  <div className="flex items-center space-x-3">
                    <div className="flex-shrink-0 w-12 h-12 bg-red-100 rounded-full flex items-center justify-center">
                      <AlertTriangle className="w-6 h-6 text-red-600" />
                    </div>
                    <div>
                      <h3 className="text-xl font-semibold text-gray-900">Remove Dashboard Tile</h3>
                      <p className="text-sm text-gray-500 mt-0.5">This action cannot be undone</p>
                    </div>
                  </div>
                  <button
                    onClick={() => setDeleteModal({ isOpen: false, tileId: null, tileName: '' })}
                    className="text-gray-400 hover:text-gray-600 transition-colors"
                  >
                    <X className="w-5 h-5" />
                  </button>
                </div>
              </div>
            </div>
            
            <div className="px-6 py-8">
              <div className="bg-amber-50 border border-amber-200 rounded-xl p-4">
                <p className="text-sm text-amber-800 text-center">
                  Are you sure you want to remove <span className="font-semibold">"{deleteModal.tileName}"</span> from this dashboard?
                </p>
                <p className="text-xs text-amber-600 mt-2 text-center">
                  The tile will be permanently removed from your dashboard view.
                </p>
              </div>
              
              <div className="flex gap-3 mt-8">
                <button
                  onClick={() => setDeleteModal({ isOpen: false, tileId: null, tileName: '' })}
                  className="flex-1 px-4 py-2.5 bg-gray-100 hover:bg-gray-200 text-gray-700 font-medium rounded-xl transition-all hover:shadow-md"
                >
                  Cancel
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
                  Remove Tile
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      <div className="p-6">
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-gray-900">{dashboardName}</h1>
          <p className="text-gray-600">{tiles.length} tiles</p>
        </div>

        {tiles.length === 0 ? (
          <div className="text-center py-12">
            <div className="w-24 h-24 bg-gray-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <Plus className="w-12 h-12 text-gray-400" />
            </div>
            <h3 className="text-lg font-medium text-gray-900 mb-2">No tiles yet</h3>
            <p className="text-gray-600 mb-4">
              Start by asking questions in the AI chat and adding charts to this dashboard.
            </p>
          </div>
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
                    className="bg-white rounded-xl shadow-sm border border-gray-200 p-6"
                  >
                    <div className="animate-pulse">
                      <div className="h-4 bg-gray-200 rounded w-3/4 mb-4"></div>
                      <div className="h-32 bg-gray-100 rounded mb-4"></div>
                      <div className="h-4 bg-gray-200 rounded w-1/2"></div>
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
                    className="bg-white rounded-xl shadow-sm border border-red-200 p-6"
                  >
                    <div className="text-red-600 text-center">
                      <AlertTriangle className="w-12 h-12 mx-auto mb-2" />
                      <p className="font-medium">Failed to load tile</p>
                      <p className="text-sm text-gray-600 mt-2">{tile.error}</p>
                      <button
                        onClick={() => fetchTiles(true)}
                        className="mt-4 px-4 py-2 bg-red-100 hover:bg-red-200 text-red-700 rounded-lg transition-colors"
                      >
                        Retry
                      </button>
                    </div>
                  </div>
                );
              }

              // Get insights data - support multiple formats
              const insights = tile.card?.viz_spec?.config?.insights_data || 
                             tile.card?.viz_spec || 
                             tile.data;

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
                      setSelectedInsights({
                        data: insights,
                        connectionId: null,
                        query: tile.card?.nl_prompt || tile.card?.name || 'Data Analysis'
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
        />
      )}
    </>
  );
};

export default DashboardGrid;