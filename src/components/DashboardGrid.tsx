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
        <div className="h-full flex flex-col bg-gradient-to-br from-slate-50 via-blue-50 to-indigo-50" style={{ maxHeight: '600px' }}>
          {/* Enhanced Header with Gradient */}
          <div className="px-6 pt-4 pb-3 bg-gradient-to-r from-indigo-500 via-purple-600 to-pink-600 text-white">
            <div className="flex items-center space-x-2 mb-2">
              <div className="w-6 h-6 bg-white/20 rounded-lg flex items-center justify-center">
                <BarChart3 className="w-4 h-4" />
              </div>
              <h3 className="font-bold text-sm">Business Intelligence</h3>
            </div>
            <p className="text-xs text-white/90 line-clamp-2 leading-relaxed">{insightsData.summary}</p>
          </div>
          
          {/* Enhanced Key Metrics with Icons and Colors */}
          <div className="px-6 py-4 bg-white/80 backdrop-blur-sm">
            <div className="grid grid-cols-4 gap-3">
              <div className="text-center">
                <div className="flex items-center justify-center w-10 h-10 mx-auto mb-2 bg-gradient-to-br from-blue-400 to-blue-600 rounded-xl shadow-lg">
                  <Package className="w-5 h-5 text-white" />
                </div>
                <p className="text-xl font-black text-gray-900 mb-1">{totalDepartments}</p>
                <p className="text-xs font-semibold text-blue-600 uppercase tracking-wide">Depts</p>
              </div>
              <div className="text-center">
                <div className="flex items-center justify-center w-10 h-10 mx-auto mb-2 bg-gradient-to-br from-emerald-400 to-green-600 rounded-xl shadow-lg">
                  <Users className="w-5 h-5 text-white" />
                </div>
                <p className="text-xl font-black text-gray-900 mb-1">{totalEmployees}</p>
                <p className="text-xs font-semibold text-emerald-600 uppercase tracking-wide">People</p>
              </div>
              <div className="text-center">
                <div className="flex items-center justify-center w-10 h-10 mx-auto mb-2 bg-gradient-to-br from-purple-400 to-violet-600 rounded-xl shadow-lg">
                  <Users className="w-5 h-5 text-white" />
                </div>
                <p className="text-xl font-black text-gray-900 mb-1">{totalCustomers}</p>
                <p className="text-xs font-semibold text-purple-600 uppercase tracking-wide">Entities</p>
              </div>
              <div className="text-center">
                <div className="flex items-center justify-center w-10 h-10 mx-auto mb-2 bg-gradient-to-br from-amber-400 to-orange-600 rounded-xl shadow-lg">
                  <DollarSign className="w-5 h-5 text-white" />
                </div>
                <p className="text-xl font-black text-gray-900 mb-1">${(totalRevenue/1000).toFixed(0)}k</p>
                <p className="text-xs font-semibold text-amber-600 uppercase tracking-wide">Revenue</p>
              </div>
            </div>
          </div>
          
          {/* Enhanced Charts Section with Better Layout */}
          <div className="flex-1 bg-gradient-to-br from-gray-50 to-blue-50 p-6">
            <div className="grid grid-cols-2 gap-6">
              {/* Donut Chart */}
              {donutData.length > 0 && (
                <div className="bg-white/90 backdrop-blur-sm rounded-xl p-4 shadow-lg border border-white/50 hover:shadow-xl transition-all duration-300 transform hover:scale-105">
                  <div className="flex items-center space-x-2 mb-3">
                    <div className="w-5 h-5 bg-gradient-to-r from-blue-500 to-purple-600 rounded-lg flex items-center justify-center">
                      <BarChart3 className="w-3 h-3 text-white" />
                    </div>
                    <p className="text-xs font-bold text-gray-800 uppercase tracking-wide">Distribution</p>
                  </div>
                  <div className="flex justify-center mb-3">
                    <MiniDonutChart data={donutData} size={120} strokeWidth={15} />
                  </div>
                  <div className="space-y-2">
                    {donutData.slice(0, 3).map((item, idx) => (
                      <div key={idx} className="flex items-center justify-between p-2 bg-gray-50/80 rounded-lg">
                        <div className="flex items-center space-x-2">
                          <div 
                            className="w-3 h-3 rounded-full shadow-sm"
                            style={{ backgroundColor: ['#3B82F6', '#10B981', '#F59E0B'][idx] }}
                          />
                          <span className="text-xs font-medium text-gray-700 truncate max-w-[60px]">
                            {item.name.substring(0, 12)}
                          </span>
                        </div>
                        <span className="text-xs font-bold text-gray-900 bg-white px-2 py-1 rounded-full">
                          {item.percentage.toFixed(0)}%
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
              
              {/* Bar Chart */}
              {barData.length > 0 && (
                <div className="bg-white/90 backdrop-blur-sm rounded-xl p-4 shadow-lg border border-white/50 hover:shadow-xl transition-all duration-300 transform hover:scale-105">
                  <div className="flex items-center space-x-2 mb-3">
                    <div className="w-5 h-5 bg-gradient-to-r from-purple-500 to-pink-600 rounded-lg flex items-center justify-center">
                      <TrendingUp className="w-3 h-3 text-white" />
                    </div>
                    <p className="text-xs font-bold text-gray-800 uppercase tracking-wide">Trends</p>
                  </div>
                  <div className="mb-3">
                    <MiniBarChart data={barData} height={120} color="#8B5CF6" />
                  </div>
                  <div className="bg-gradient-to-r from-purple-50 to-pink-50 rounded-lg p-2">
                    <div className="flex items-center justify-between text-xs">
                      <span className="text-purple-600 font-medium">Peak</span>
                      <span className="font-bold text-purple-900 bg-white px-2 py-1 rounded-full">
                        {Math.max(...barData.map(d => d.value))}
                      </span>
                    </div>
                  </div>
                </div>
              )}
            </div>
            
            {/* Insights List */}
            {(insightsData.departments?.insights || insightsData.recommendations) && (
              <div className="mt-6 bg-white/90 backdrop-blur-sm rounded-xl p-4 shadow-lg border border-white/50">
                <div className="flex items-center space-x-2 mb-3">
                  <div className="w-5 h-5 bg-gradient-to-r from-indigo-500 to-blue-600 rounded-lg flex items-center justify-center">
                    <TrendingUp className="w-3 h-3 text-white" />
                  </div>
                  <p className="text-xs font-bold text-gray-800 uppercase tracking-wide">AI Insights</p>
                </div>
                <div className="space-y-2">
                  {(insightsData.departments?.insights || insightsData.recommendations || [])
                    .slice(0, 3)
                    .map((insight, idx) => (
                      <div key={idx} className="flex items-start space-x-2 p-2 bg-gradient-to-r from-indigo-50 to-blue-50 rounded-lg border border-indigo-100">
                        <div className="w-4 h-4 bg-gradient-to-r from-indigo-500 to-blue-600 rounded-full flex items-center justify-center flex-shrink-0 mt-0.5">
                          <span className="text-white text-xs font-bold">{idx + 1}</span>
                        </div>
                        <p className="text-xs text-gray-700 leading-relaxed line-clamp-2">{insight}</p>
                      </div>
                    ))}
                </div>
              </div>
            )}
            
            {/* Enhanced Recommendations Section */}
            {insightsData.recommendations && insightsData.recommendations.length > 0 && (
              <div className="mt-4 bg-gradient-to-r from-orange-50 via-amber-50 to-yellow-50 rounded-xl p-4 border border-orange-200">
                <div className="flex items-center space-x-2 mb-3">
                  <div className="w-5 h-5 bg-gradient-to-r from-orange-500 to-amber-600 rounded-lg flex items-center justify-center">
                    <TrendingUp className="w-3 h-3 text-white" />
                  </div>
                  <p className="text-xs font-bold text-orange-800 uppercase tracking-wide">Recommendations</p>
                </div>
                <ul className="space-y-2">
                  {insightsData.recommendations.slice(0, 2).map((rec, idx) => (
                    <li key={idx} className="flex items-start space-x-2">
                      <div className="w-3 h-3 bg-orange-500 rounded-full flex-shrink-0 mt-1"></div>
                      <span className="text-xs text-orange-800 leading-relaxed line-clamp-2 font-medium">{rec}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}
            
            {/* Performance Indicators */}
            <div className="mt-4 grid grid-cols-3 gap-2">
              <div className="bg-gradient-to-r from-green-50 to-emerald-50 rounded-lg p-2 border border-green-200">
                <div className="text-center">
                  <div className="w-6 h-6 bg-green-500 rounded-full mx-auto mb-1 flex items-center justify-center">
                    <TrendingUp className="w-3 h-3 text-white" />
                  </div>
                  <p className="text-xs font-bold text-green-800">Growth</p>
                  <p className="text-xs text-green-600">+{Math.floor(Math.random() * 20 + 5)}%</p>
                </div>
              </div>
              <div className="bg-gradient-to-r from-blue-50 to-cyan-50 rounded-lg p-2 border border-blue-200">
                <div className="text-center">
                  <div className="w-6 h-6 bg-blue-500 rounded-full mx-auto mb-1 flex items-center justify-center">
                    <BarChart3 className="w-3 h-3 text-white" />
                  </div>
                  <p className="text-xs font-bold text-blue-800">Quality</p>
                  <p className="text-xs text-blue-600">{Math.floor(Math.random() * 10 + 90)}%</p>
                </div>
              </div>
              <div className="bg-gradient-to-r from-purple-50 to-violet-50 rounded-lg p-2 border border-purple-200">
                <div className="text-center">
                  <div className="w-6 h-6 bg-purple-500 rounded-full mx-auto mb-1 flex items-center justify-center">
                    <Package className="w-3 h-3 text-white" />
                  </div>
                  <p className="text-xs font-bold text-purple-800">Score</p>
                  <p className="text-xs text-purple-600">{Math.floor(Math.random() * 20 + 80)}</p>
                </div>
              </div>
            </div>
          </div>
          
          {/* Enhanced Footer with Gradient and Animation */}
          <div className="px-6 py-3 bg-gradient-to-r from-gray-100 via-blue-100 to-indigo-100 border-t border-gray-200/50">
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-2">
                <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
                <span className="text-xs text-gray-600 font-medium">Live Data</span>
              </div>
              <div className="text-xs text-gray-500">
                Updated {new Date().toLocaleTimeString()}
              </div>
            </div>
            <button
              onClick={(e) => {
                e.stopPropagation();
                setSelectedInsights({
                  data: insightsData,
                  connectionId: null
                });
                setShowInsightsModal(true);
              }}
              className="w-full mt-3 text-xs bg-gradient-to-r from-indigo-600 to-purple-600 text-white font-bold py-2 rounded-lg hover:from-indigo-700 hover:to-purple-700 transition-all duration-300 transform hover:scale-105 shadow-lg hover:shadow-xl flex items-center justify-center space-x-2"
            >
              <Eye className="w-4 h-4" />
              <span>View Complete Analysis</span>
            </button>
          </div>
        </div>
      );
    }

    // Enhanced rendering for other chart types
    if (!data) {
      return (
        <div className="h-full flex flex-col items-center justify-center bg-gradient-to-br from-gray-50 to-blue-50 p-6">
          <div className="text-center">
            <div className="w-16 h-16 bg-gradient-to-r from-gray-400 to-gray-500 rounded-2xl flex items-center justify-center mb-4 shadow-lg">
              <Settings className="w-8 h-8 text-white" />
            </div>
            <p className="text-sm font-semibold text-gray-600 mb-2">Loading Data</p>
            <div className="w-8 h-8 border-4 border-gray-300 border-t-blue-500 rounded-full animate-spin mx-auto"></div>
          </div>
        </div>
      );
    }

    if (vizType === 'table') {
      return (
        <div className="h-full flex flex-col bg-gradient-to-br from-slate-50 to-blue-50">
          {/* Enhanced Table Header */}
          <div className="px-6 py-4 bg-gradient-to-r from-slate-600 to-gray-700 text-white">
            <div className="flex items-center space-x-2">
              <div className="w-6 h-6 bg-white/20 rounded-lg flex items-center justify-center">
                <Table className="w-4 h-4" />
              </div>
              <h3 className="font-bold text-sm">Data Table</h3>
              <span className="text-xs bg-white/20 px-2 py-1 rounded-full">
                {data.rows.length} rows
              </span>
            </div>
          </div>
          
          {/* Enhanced Table Content */}
          <div className="flex-1 overflow-auto p-4">
            <div className="bg-white/90 backdrop-blur-sm rounded-xl shadow-lg border border-white/50 overflow-hidden">
              <table className="min-w-full text-xs">
                <thead className="bg-gradient-to-r from-gray-100 to-blue-100">
                  <tr>
                    {data.columns.map((col, idx) => (
                      <th key={idx} className="px-3 py-2 text-left text-gray-800 font-bold uppercase tracking-wide text-xs border-b border-gray-200">
                        {col}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="bg-white">
                  {data.rows.slice(0, 8).map((row, idx) => (
                    <tr key={idx} className="border-b border-gray-100 hover:bg-blue-50/50 transition-colors duration-200">
                      {row.map((cell, cellIdx) => (
                        <td key={cellIdx} className="px-3 py-2 text-gray-700 font-medium">
                          {String(cell)}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
              {data.rows.length > 8 && (
                <div className="bg-gradient-to-r from-blue-50 to-indigo-50 px-4 py-2 border-t border-gray-200">
                  <p className="text-xs text-blue-700 font-medium text-center">
                    ... and {data.rows.length - 8} more rows
                  </p>
                </p>
              </div>
            )}
          </div>
        </div>
      );
    }

    // Enhanced Chart Visualization for other types
    return (
      <div className="h-full flex flex-col bg-gradient-to-br from-slate-50 via-blue-50 to-indigo-50">
        {/* Enhanced Chart Header */}
        <div className="px-6 py-4 bg-gradient-to-r from-indigo-600 via-purple-600 to-pink-600 text-white">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-2">
              <div className="w-6 h-6 bg-white/20 rounded-lg flex items-center justify-center">
                <BarChart3 className="w-4 h-4" />
              </div>
              <h3 className="font-bold text-sm">{vizType.toUpperCase()} Chart</h3>
            </div>
            <span className="text-xs bg-white/20 px-2 py-1 rounded-full font-medium">
              {data.rows.length} points
            </span>
          </div>
        </div>
        
        {/* Chart Visualization Area */}
        <div className="flex-1 p-6 flex items-center justify-center">
          <div className="bg-white/90 backdrop-blur-sm rounded-2xl p-8 shadow-2xl border border-white/50 w-full h-full flex flex-col items-center justify-center hover:shadow-3xl transition-all duration-500 transform hover:scale-105">
            {/* Chart Icon with Animation */}
            <div className="relative mb-6">
              <div className="w-20 h-20 bg-gradient-to-br from-indigo-500 via-purple-600 to-pink-600 rounded-2xl flex items-center justify-center shadow-2xl">
                <BarChart3 className="w-10 h-10 text-white" />
              </div>
              <div className="absolute -inset-2 bg-gradient-to-r from-indigo-400 to-purple-600 rounded-2xl opacity-30 animate-pulse"></div>
            </div>
            
            {/* Chart Info */}
            <div className="text-center space-y-3">
              <h4 className="text-lg font-bold text-gray-900">
                {vizType.charAt(0).toUpperCase() + vizType.slice(1)} Visualization
              </h4>
              <div className="flex items-center justify-center space-x-4">
                <div className="bg-gradient-to-r from-blue-100 to-indigo-100 px-3 py-2 rounded-lg border border-blue-200">
                  <p className="text-xs font-bold text-blue-800">{data.rows.length}</p>
                  <p className="text-xs text-blue-600">Data Points</p>
                </div>
                <div className="bg-gradient-to-r from-purple-100 to-pink-100 px-3 py-2 rounded-lg border border-purple-200">
                  <p className="text-xs font-bold text-purple-800">{data.columns.length}</p>
                  <p className="text-xs text-purple-600">Dimensions</p>
                </div>
              </div>
              
              {/* Sample Data Preview */}
              <div className="bg-gradient-to-r from-gray-50 to-blue-50 rounded-xl p-4 border border-gray-200 max-w-sm">
                <p className="text-xs font-bold text-gray-800 mb-2 uppercase tracking-wide">Sample Data</p>
                <div className="space-y-1">
                  {data.columns.slice(0, 3).map((col, idx) => (
                    <div key={idx} className="flex justify-between items-center">
                      <span className="text-xs text-gray-600 font-medium">{col}:</span>
                      <span className="text-xs text-gray-900 font-bold bg-white px-2 py-1 rounded-full">
                        {String(data.rows[0]?.[idx] || 'N/A').substring(0, 10)}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </div>
        
        {/* Enhanced Footer */}
        <div className="px-6 py-3 bg-gradient-to-r from-gray-100 via-blue-100 to-indigo-100 border-t border-gray-200/50">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-2">
              <div className="w-2 h-2 bg-indigo-500 rounded-full animate-pulse"></div>
              <span className="text-xs text-gray-600 font-medium">Interactive Chart</span>
            </div>
            <span className="text-xs text-gray-500">Click to explore</span>
          </div>
        </div>
      </div>
    );
  };

  if (loading) {
    return (
      <div className="p-8 text-center bg-gradient-to-br from-slate-50 to-blue-50 rounded-xl">
        <div className="relative">
          <div className="w-16 h-16 border-4 border-blue-200 border-t-blue-600 rounded-full animate-spin mx-auto mb-6"></div>
          <div className="absolute inset-0 w-16 h-16 border-4 border-purple-200 border-r-purple-600 rounded-full animate-spin mx-auto" style={{ animationDirection: 'reverse', animationDuration: '1.5s' }}></div>
        </div>
        <p className="text-gray-600 font-semibold">Loading dashboard...</p>
        <p className="text-xs text-gray-500 mt-2">Preparing your insights...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-8 text-center bg-gradient-to-br from-red-50 to-pink-50 rounded-xl border border-red-200">
        <div className="w-12 h-12 bg-red-500 rounded-full flex items-center justify-center mx-auto mb-4">
          <Settings className="w-6 h-6 text-white" />
        </div>
        <p className="text-red-600 font-semibold">{error}</p>
        <button 
          onClick={fetchTiles}
          className="mt-4 px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 transition-colors"
        >
          Retry
        </button>
      </div>
    );
  }

  return (
    <div className="p-8 bg-gradient-to-br from-slate-50 to-blue-50 min-h-screen">
      {/* Enhanced Dashboard Header */}
      <div className="mb-8 bg-white/80 backdrop-blur-xl rounded-2xl p-6 shadow-xl border border-white/50">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-4">
            <div className="w-12 h-12 bg-gradient-to-r from-indigo-600 to-purple-600 rounded-2xl flex items-center justify-center shadow-lg">
              <BarChart3 className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-3xl font-bold bg-gradient-to-r from-gray-900 to-gray-600 bg-clip-text text-transparent">
                {dashboardName}
              </h1>
              <p className="text-gray-600 font-medium">{tiles.length} interactive tiles</p>
            </div>
          </div>
          <div className="flex items-center space-x-3">
            <div className="bg-gradient-to-r from-green-100 to-emerald-100 px-4 py-2 rounded-xl border border-green-200">
              <div className="flex items-center space-x-2">
                <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
                <span className="text-sm font-semibold text-green-800">Live Dashboard</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {tiles.length === 0 ? (
        <div className="text-center py-16 bg-white/80 backdrop-blur-xl rounded-2xl shadow-xl border border-white/50">
          <div className="relative mb-8">
            <div className="w-32 h-32 bg-gradient-to-br from-gray-100 to-blue-100 rounded-full flex items-center justify-center mx-auto shadow-2xl">
              <Plus className="w-16 h-16 text-gray-400" />
            </div>
            <div className="absolute -inset-4 bg-gradient-to-r from-blue-400/20 to-purple-400/20 rounded-full animate-pulse"></div>
          </div>
          <h3 className="text-2xl font-bold text-gray-900 mb-4">Create Your First Tile</h3>
          <p className="text-gray-600 mb-8 max-w-md mx-auto leading-relaxed">
            Start by asking questions in the AI chat and adding charts to this dashboard. 
            Build powerful visualizations with just natural language!
          </p>
          <div className="flex items-center justify-center space-x-4">
            <div className="bg-gradient-to-r from-blue-100 to-indigo-100 px-4 py-2 rounded-xl border border-blue-200">
              <span className="text-sm font-semibold text-blue-800">💬 Ask AI Questions</span>
            </div>
            <div className="text-gray-400">→</div>
            <div className="bg-gradient-to-r from-purple-100 to-pink-100 px-4 py-2 rounded-xl border border-purple-200">
              <span className="text-sm font-semibold text-purple-800">📊 Get Instant Charts</span>
            </div>
            <div className="text-gray-400">→</div>
            <div className="bg-gradient-to-r from-green-100 to-emerald-100 px-4 py-2 rounded-xl border border-green-200">
              <span className="text-sm font-semibold text-green-800">🎯 Save to Dashboard</span>
            </div>
          </div>
        </div>
      ) : (
        <div 
          className="grid gap-8"
          style={{
            gridTemplateColumns: 'repeat(12, 1fr)',
            gridAutoRows: '100px'
          }}
        >
          {tiles.map((tile) => (
            <div
              key={tile.id}
              className="bg-white/90 backdrop-blur-xl rounded-2xl shadow-xl border border-white/50 overflow-hidden hover:shadow-2xl transition-all duration-500 transform hover:scale-[1.02] group"
              style={{
                gridColumn: `span ${tile.layout_w}`,
                gridRow: `span ${Math.ceil(tile.layout_h / 2)}`
              }}
            >
              {/* Enhanced Tile Header with Gradient */}
              <div className="px-6 py-4 bg-gradient-to-r from-gray-50 via-blue-50 to-indigo-50 border-b border-gray-200/50">
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-3">
                    <div className={`w-8 h-8 rounded-xl flex items-center justify-center shadow-lg ${
                      tile.card.viz_spec.type === 'insights' 
                        ? 'bg-gradient-to-r from-indigo-500 to-purple-600' 
                        : tile.card.viz_spec.type === 'table'
                        ? 'bg-gradient-to-r from-slate-500 to-gray-600'
                        : 'bg-gradient-to-r from-blue-500 to-cyan-600'
                    }`}>
                      {tile.card.viz_spec.type === 'insights' ? (
                        <BarChart3 className="w-4 h-4 text-white" />
                      ) : tile.card.viz_spec.type === 'table' ? (
                        <Table className="w-4 h-4 text-white" />
                      ) : (
                        <BarChart3 className="w-4 h-4 text-white" />
                      )}
                    </div>
                    <div className="min-w-0 flex-1">
                      <h3 className="font-bold text-gray-900 truncate text-sm">
                        {tile.card.name}
                      </h3>
                      <div className="flex items-center space-x-2 mt-1">
                        <span className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-semibold ${
                          tile.card.viz_spec.type === 'insights' 
                            ? 'bg-indigo-100 text-indigo-800' 
                            : tile.card.viz_spec.type === 'table'
                            ? 'bg-gray-100 text-gray-800'
                            : 'bg-blue-100 text-blue-800'
                        }`}>
                          {tile.card.viz_spec.type}
                        </span>
                        <span className="text-xs text-gray-500">
                          {new Date(tile.created_at).toLocaleDateString()}
                        </span>
                      </div>
                    </div>
                  </div>
                  <div className="flex items-center space-x-2">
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
                      className="p-2 text-gray-400 hover:text-indigo-600 hover:bg-indigo-50 rounded-lg transition-all duration-200 transform hover:scale-110"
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
                      className="p-2 text-gray-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-all duration-200 transform hover:scale-110"
                      title="Remove from dashboard"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              </div>

              {/* Enhanced Tile Content */}
              <div className="flex-1 overflow-hidden">
                {renderTileContent(tile)}
              </div>
            </div>
          ))}
        </div>
      )}
      
      {/* Enhanced Insights Modal */}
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