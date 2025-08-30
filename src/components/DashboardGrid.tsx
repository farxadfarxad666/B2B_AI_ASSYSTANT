import React, { useState, useEffect } from 'react';
import api from '../services/api';
import { BarChart3, Table, Eye, Trash2, Plus, Settings, TrendingUp, Users, DollarSign, Package } from 'lucide-react';
import DynamicInsightsDashboard from './DynamicInsightsDashboard';
import MiniDonutChart from './charts/MiniDonutChart';
import MiniBarChart from './charts/MiniBarChart';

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
  const [selectedInsights, setSelectedInsights] = useState<any>(null);
  const [showInsightsModal, setShowInsightsModal] = useState(false);

  const fetchTiles = async () => {
    try {
      // Note: This endpoint would need to be implemented in the backend
      const response = await api.get(`/dashboards/${dashboardId}/tiles`);
      const tilesWithCards: TileWithCard[] = [];

      for (const tile of response.data) {
        // Fetch card data for each tile
        const cardResponse = await api.get(`/cards/${tile.card_id}`);
        
        // Execute card to get current data
        try {
          const dataResponse = await api.post(`/cards/${tile.card_id}/run`, {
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
    const vizType = card.viz_spec.type;

    // Handle insights type tiles - data is in viz_spec.config.insights_data
    if (vizType === 'insights' && card.viz_spec.config?.insights_data) {
      const insightsData = card.viz_spec.config.insights_data;
      
      // Calculate total revenue and customers across all data
      const totalRevenue = insightsData.sales?.total_revenue || 
                          insightsData.customers?.total_revenue || 0;
      const totalCustomers = insightsData.customers?.total_customers || 0;
      const totalDepartments = insightsData.departments?.total_departments || 0;
      const totalEmployees = insightsData.departments?.total_employees || 0;
      
      // Prepare data for mini charts
      const donutData = insightsData.departments?.breakdown?.slice(0, 5).map(item => ({
        name: item.department || item.name || 'Unknown',
        value: item.employee_count || item.count || 1,
        percentage: item.employee_percentage || item.percentage || 0
      })) || [];
      
      const barData = insightsData.sales?.monthly_trends?.map(item => ({
        name: item.period || 'Period',
        value: item.revenue || item.orders || 0
      })) || insightsData.departments?.breakdown?.slice(0, 8).map(item => ({
        name: (item.department || item.name || '').substring(0, 10),
        value: item.employee_count || item.count || 0
      })) || [];
      
      return (
        <div className="h-full flex flex-col" style={{ maxHeight: '600px' }}>
          {/* Compact Summary */}
          <div className="px-4 pt-3 pb-2">
            <p className="text-xs text-gray-600 line-clamp-2">{insightsData.summary}</p>
          </div>
          
          {/* Key Metrics Row */}
          <div className="px-4 pb-3">
            <div className="grid grid-cols-4 gap-2">
              <div className="text-center">
                <div className="flex items-center justify-center w-8 h-8 mx-auto mb-1 bg-blue-100 rounded-full">
                  <Package className="w-4 h-4 text-blue-600" />
                </div>
                <p className="text-lg font-bold text-gray-900">{totalDepartments}</p>
                <p className="text-xs text-gray-500">Depts</p>
              </div>
              <div className="text-center">
                <div className="flex items-center justify-center w-8 h-8 mx-auto mb-1 bg-green-100 rounded-full">
                  <Users className="w-4 h-4 text-green-600" />
                </div>
                <p className="text-lg font-bold text-gray-900">{totalEmployees}</p>
                <p className="text-xs text-gray-500">Employees</p>
              </div>
              <div className="text-center">
                <div className="flex items-center justify-center w-8 h-8 mx-auto mb-1 bg-purple-100 rounded-full">
                  <Users className="w-4 h-4 text-purple-600" />
                </div>
                <p className="text-lg font-bold text-gray-900">{totalCustomers}</p>
                <p className="text-xs text-gray-500">Customers</p>
              </div>
              <div className="text-center">
                <div className="flex items-center justify-center w-8 h-8 mx-auto mb-1 bg-yellow-100 rounded-full">
                  <DollarSign className="w-4 h-4 text-yellow-600" />
                </div>
                <p className="text-lg font-bold text-gray-900">${(totalRevenue/1000).toFixed(0)}k</p>
                <p className="text-xs text-gray-500">Revenue</p>
              </div>
            </div>
          </div>
          
          {/* Charts Section */}
          <div className="flex-1 bg-gray-50 p-4">
            <div className="grid grid-cols-2 gap-4">
              {/* Donut Chart */}
              {donutData.length > 0 && (
                <div className="bg-white rounded-lg p-3 shadow-sm">
                  <p className="text-xs font-semibold text-gray-700 mb-2">Distribution</p>
                  <div className="flex justify-center">
                    <MiniDonutChart data={donutData} size={100} strokeWidth={12} />
                  </div>
                  <div className="mt-2 space-y-1">
                    {donutData.slice(0, 3).map((item, idx) => (
                      <div key={idx} className="flex items-center justify-between">
                        <div className="flex items-center">
                          <div 
                            className="w-2 h-2 rounded-full mr-1"
                            style={{ backgroundColor: ['#3B82F6', '#10B981', '#F59E0B'][idx] }}
                          />
                          <span className="text-xs text-gray-600 truncate max-w-[80px]">
                            {item.name.substring(0, 15)}
                          </span>
                        </div>
                        <span className="text-xs font-medium text-gray-700">
                          {item.percentage.toFixed(0)}%
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
              
              {/* Bar Chart */}
              {barData.length > 0 && (
                <div className="bg-white rounded-lg p-3 shadow-sm">
                  <p className="text-xs font-semibold text-gray-700 mb-2">Trend Analysis</p>
                  <MiniBarChart data={barData} height={100} color="#8B5CF6" />
                  <div className="mt-2">
                    <div className="flex items-center justify-between text-xs">
                      <span className="text-gray-500">Min</span>
                      <span className="font-medium text-gray-700">
                        {Math.max(...barData.map(d => d.value))}
                      </span>
                      <span className="text-gray-500">Max</span>
                    </div>
                  </div>
                </div>
              )}
            </div>
            
            {/* Insights List */}
            {(insightsData.departments?.insights || insightsData.recommendations) && (
              <div className="mt-4 bg-white rounded-lg p-3 shadow-sm">
                <p className="text-xs font-semibold text-gray-700 mb-2 flex items-center">
                  <TrendingUp className="w-3 h-3 mr-1 text-indigo-600" />
                  Key Insights
                </p>
                <ul className="space-y-1">
                  {(insightsData.departments?.insights || insightsData.recommendations || [])
                    .slice(0, 2)
                    .map((insight, idx) => (
                      <li key={idx} className="text-xs text-gray-600 flex items-start">
                        <span className="text-indigo-500 mr-1">→</span>
                        <span className="line-clamp-1">{insight}</span>
                      </li>
                    ))}
                </ul>
              </div>
            )}
          </div>
          
          {/* Footer Actions */}
          <div className="px-4 py-2 bg-gray-50 border-t border-gray-200">
            <button
              onClick={(e) => {
                e.stopPropagation();
                setSelectedInsights({
                  data: insightsData,
                  connectionId: null
                });
                setShowInsightsModal(true);
              }}
              className="w-full text-xs text-blue-600 hover:text-blue-700 font-medium py-1 rounded hover:bg-blue-50 transition-colors"
            >
              View Full Analysis →
            </button>
          </div>
        </div>
      );
    }

    if (!data) {
      return (
        <div className="p-4 text-center text-gray-500">
          <Settings className="w-8 h-8 mx-auto mb-2" />
          <p>Unable to load data</p>
        </div>
      );
    }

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
                      onClick={() => {
                        // For insights tiles, show full modal
                        if (tile.card.viz_spec.type === 'insights' && tile.card.viz_spec.config?.insights_data) {
                          setSelectedInsights({
                            data: tile.card.viz_spec.config.insights_data,
                            connectionId: null
                          });
                          setShowInsightsModal(true);
                        }
                      }}
                      className="p-1 text-gray-400 hover:text-blue-600 rounded"
                      title="View details"
                    >
                      <Eye className="w-4 h-4" />
                    </button>
                    <button
                      onClick={async () => {
                        if (confirm('Are you sure you want to remove this tile from the dashboard?')) {
                          try {
                            await api.delete(`/dashboards/${dashboardId}/tiles/${tile.id}`);
                            fetchTiles(); // Refresh the tiles
                          } catch (error) {
                            console.error('Failed to delete tile:', error);
                          }
                        }
                      }}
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
      
      {/* Insights Modal */}
      {showInsightsModal && selectedInsights && (
        <DynamicInsightsDashboard
          isOpen={showInsightsModal}
          onClose={() => {
            setShowInsightsModal(false);
            setSelectedInsights(null);
          }}
          insights={selectedInsights}
          connectionId={selectedInsights.connectionId}
        />
      )}
    </div>
  );
};

export default DashboardGrid;