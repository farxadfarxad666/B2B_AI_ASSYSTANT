import React, { useState, useEffect } from 'react';
import api from '../services/api';
import { BarChart3, Table, Eye, Trash2, Plus, Settings } from 'lucide-react';

interface Card {
  id: number;
  name: string;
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
}

interface DashboardGridProps {
  dashboardId: number;
  dashboardName: string;
}

const DashboardGrid: React.FC<DashboardGridProps> = ({ dashboardId, dashboardName }) => {
  const [tiles, setTiles] = useState<TileWithCard[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchTiles = async () => {
    try {
      // Note: This endpoint would need to be implemented in the backend
      const response = await api.get(`/api/v1/dashboards/${dashboardId}/tiles`);
      const tilesWithCards: TileWithCard[] = [];

      for (const tile of response.data) {
        // Fetch card data for each tile
        const cardResponse = await api.get(`/api/v1/cards/${tile.card_id}`);
        
        // Execute card to get current data
        try {
          const dataResponse = await api.post(`/api/v1/cards/${tile.card_id}/run`, {
            params: cardResponse.data.params || {}
          });
          
          tilesWithCards.push({
            ...tile,
            card: cardResponse.data,
            data: dataResponse.data
          });
        } catch (dataError) {
          console.error(`Failed to fetch data for card ${tile.card_id}:`, dataError);
          tilesWithCards.push({
            ...tile,
            card: cardResponse.data
          });
        }
      }

      setTiles(tilesWithCards);
    } catch (error) {
      console.error('Failed to fetch dashboard tiles:', error);
      setError('Failed to load dashboard tiles');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchTiles();
  }, [dashboardId]);

  const renderTileContent = (tile: TileWithCard) => {
    const { card, data } = tile;

    if (!data) {
      return (
        <div className="p-4 text-center text-gray-500">
          <Settings className="w-8 h-8 mx-auto mb-2" />
          <p>Unable to load data</p>
        </div>
      );
    }

    const vizType = card.viz_spec.type;

    if (vizType === 'table') {
      return (
        <div className="p-4">
          <div className="overflow-auto max-h-64">
            <table className="min-w-full text-xs">
              <thead className="bg-gray-50">
                <tr>
                  {data.columns.map((col, idx) => (
                    <th key={idx} className="px-2 py-1 text-left text-gray-700 font-medium">
                      {col}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {data.rows.slice(0, 10).map((row, idx) => (
                  <tr key={idx} className="border-t border-gray-100">
                    {row.map((cell, cellIdx) => (
                      <td key={cellIdx} className="px-2 py-1 text-gray-600">
                        {String(cell)}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
            {data.rows.length > 10 && (
              <div className="text-xs text-gray-500 p-2 bg-gray-50">
                ... and {data.rows.length - 10} more rows
              </div>
            )}
          </div>
        </div>
      );
    }

    // For chart types, show a simple visualization placeholder
    // In a real implementation, you would use a charting library like Chart.js or D3
    return (
      <div className="p-4">
        <div className="h-48 bg-gray-100 rounded-lg flex items-center justify-center">
          <div className="text-center">
            <BarChart3 className="w-12 h-12 mx-auto text-blue-500 mb-2" />
            <p className="text-sm text-gray-600">
              {vizType.toUpperCase()} Chart
            </p>
            <p className="text-xs text-gray-500">
              {data.rows.length} data points
            </p>
          </div>
        </div>
      </div>
    );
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
            gridAutoRows: '80px'
          }}
        >
          {tiles.map((tile) => (
            <div
              key={tile.id}
              className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden"
              style={{
                gridColumn: `span ${tile.layout_w}`,
                gridRow: `span ${Math.ceil(tile.layout_h / 2)}`
              }}
            >
              {/* Tile Header */}
              <div className="px-4 py-3 border-b border-gray-100 bg-gray-50">
                <div className="flex items-center justify-between">
                  <div>
                    <h3 className="font-medium text-gray-900 truncate">
                      {tile.card.name}
                    </h3>
                    <p className="text-xs text-gray-500">
                      {tile.card.viz_spec.type} • Updated {new Date(tile.created_at).toLocaleDateString()}
                    </p>
                  </div>
                  <div className="flex items-center space-x-1">
                    <button
                      onClick={() => {/* TODO: Implement refresh */}}
                      className="p-1 text-gray-400 hover:text-gray-600 rounded"
                      title="Refresh data"
                    >
                      <Eye className="w-4 h-4" />
                    </button>
                    <button
                      onClick={() => {/* TODO: Implement delete */}}
                      className="p-1 text-gray-400 hover:text-red-600 rounded"
                      title="Remove from dashboard"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              </div>

              {/* Tile Content */}
              <div className="flex-1 overflow-hidden">
                {renderTileContent(tile)}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default DashboardGrid;