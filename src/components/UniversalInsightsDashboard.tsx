import React, { useState, useEffect } from 'react';
import {
  SparklesIcon,
  ChartBarIcon,
  ChartPieIcon,
  ArrowTrendingUpIcon,
  UsersIcon,
  CubeIcon,
  BuildingOffice2Icon,
  CircleStackIcon
} from '@heroicons/react/24/outline';
import { universalInsightsService, DynamicTab } from '../services/universalInsights';
import { connectionService } from '../services/connections';

interface UniversalInsightsDashboardProps {
  isOpen: boolean;
  onClose: () => void;
  queryResult?: any[];
  connectionId?: string;
}

const UniversalInsightsDashboard: React.FC<UniversalInsightsDashboardProps> = ({
  isOpen,
  onClose,
  queryResult,
  connectionId
}) => {
  const [tabs, setTabs] = useState<DynamicTab[]>([]);
  const [activeTab, setActiveTab] = useState(0);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (isOpen) {
      loadInsights();
    }
  }, [isOpen, queryResult]);

  const loadInsights = async () => {
    try {
      setIsLoading(true);
      setError(null);

      // Get connection ID if not provided
      let connId = connectionId;
      if (!connId) {
        const connections = await connectionService.getConnections();
        const activeConn = connections.find(c => c.is_active);
        if (activeConn) {
          connId = activeConn.id;
        } else {
          throw new Error('No active database connection');
        }
      }

      // Generate insights dynamically
      const response = await universalInsightsService.generateInsights(connId, queryResult);
      
      if (response.insights && response.insights.tabs) {
        setTabs(response.insights.tabs);
      } else {
        // Fallback: create tabs from query result if no insights
        if (queryResult && queryResult.length > 0) {
          const dynamicTabs = createDynamicTabs(queryResult);
          setTabs(dynamicTabs);
        }
      }
    } catch (err: any) {
      console.error('Failed to load insights:', err);
      setError(err.message || 'Failed to generate insights');
      
      // Fallback to basic analysis
      if (queryResult) {
        const fallbackTabs = createDynamicTabs(queryResult);
        setTabs(fallbackTabs);
      }
    } finally {
      setIsLoading(false);
    }
  };

  const createDynamicTabs = (data: any[]): DynamicTab[] => {
    if (!data || data.length === 0) return [];

    // Analyze data structure
    const firstRow = data[0];
    const columns = Object.keys(firstRow);
    
    // Detect entity type
    const entityType = universalInsightsService.detectEntityType(columns);
    
    // Create overview tab
    const overviewTab: DynamicTab = {
      id: 'overview',
      name: 'Data Overview',
      type: 'overview',
      kpis: [
        { label: 'Total Records', value: data.length },
        { label: 'Total Fields', value: columns.length },
        { label: 'Data Type', value: entityType }
      ],
      charts: [],
      insights: [
        `Analyzed ${data.length} records with ${columns.length} fields`,
        `Detected entity type: ${entityType}`,
        `Fields: ${columns.slice(0, 5).join(', ')}${columns.length > 5 ? '...' : ''}`
      ]
    };

    // Create charts for different data types
    const charts = universalInsightsService.generateChartConfig(data, columns);
    
    // Add distribution charts
    charts.forEach((chartConfig: { type: 'bar' | 'pie' | 'donut' | 'line' | 'scatter' | 'heatmap'; title: string; dataKey: string; aggregation: string }) => {
      const chartData = universalInsightsService.formatDataForChart(
        data,
        chartConfig.type,
        chartConfig.dataKey,
        chartConfig.aggregation
      );

      overviewTab.charts.push({
        type: chartConfig.type,
        title: chartConfig.title,
        data: chartData
      });
    });

    // Create entity-specific tabs
    const tabs: DynamicTab[] = [overviewTab];

    // Add entity-specific analysis
    if (entityType === 'users' || entityType === 'customers') {
      tabs.push(createUserAnalysisTab(data, columns));
    } else if (entityType === 'products') {
      tabs.push(createProductAnalysisTab(data, columns));
    } else if (entityType === 'transactions') {
      tabs.push(createTransactionAnalysisTab(data, columns));
    }

    return tabs;
  };

  const createUserAnalysisTab = (data: any[], columns: string[]): DynamicTab => {
    const dateColumns = columns.filter(col => 
      col.toLowerCase().includes('date') || col.toLowerCase().includes('created')
    );
    
    const recentCount = dateColumns.length > 0 
      ? data.filter(row => {
          const date = new Date(row[dateColumns[0]]);
          const thirtyDaysAgo = new Date();
          thirtyDaysAgo.setDate(thirtyDaysAgo.getDate() - 30);
          return date > thirtyDaysAgo;
        }).length
      : 0;

    return {
      id: 'users',
      name: 'User Analysis',
      type: 'users',
      kpis: [
        { label: 'Total Users', value: data.length },
        { label: 'New (30 days)', value: recentCount },
        { label: 'Active Rate', value: `${((recentCount / data.length) * 100).toFixed(1)}%` }
      ],
      charts: [],
      insights: [
        `Total of ${data.length} users in the system`,
        recentCount > 0 ? `${recentCount} users joined in the last 30 days` : 'User growth data available',
        'User engagement metrics calculated from available data'
      ]
    };
  };

  const createProductAnalysisTab = (data: any[], columns: string[]): DynamicTab => {
    const priceColumns = columns.filter(col => 
      col.toLowerCase().includes('price') || col.toLowerCase().includes('cost')
    );

    let avgPrice = 0;
    let minPrice = 0;
    let maxPrice = 0;

    if (priceColumns.length > 0) {
      const prices = data.map(row => parseFloat(row[priceColumns[0]]) || 0);
      avgPrice = prices.reduce((a, b) => a + b, 0) / prices.length;
      minPrice = Math.min(...prices);
      maxPrice = Math.max(...prices);
    }

    return {
      id: 'products',
      name: 'Product Analysis',
      type: 'products',
      kpis: [
        { label: 'Total Products', value: data.length },
        { label: 'Avg Price', value: avgPrice > 0 ? `$${avgPrice.toFixed(2)}` : 'N/A' },
        { label: 'Price Range', value: `$${minPrice.toFixed(0)}-$${maxPrice.toFixed(0)}` }
      ],
      charts: [],
      insights: [
        `Catalog contains ${data.length} products`,
        avgPrice > 0 ? `Average price: $${avgPrice.toFixed(2)}` : 'Price data available',
        'Product distribution analyzed'
      ]
    };
  };

  const createTransactionAnalysisTab = (data: any[], columns: string[]): DynamicTab => {
    const amountColumns = columns.filter(col => 
      col.toLowerCase().includes('amount') || col.toLowerCase().includes('total')
    );

    let totalVolume = 0;
    let avgTransaction = 0;

    if (amountColumns.length > 0) {
      const amounts = data.map(row => parseFloat(row[amountColumns[0]]) || 0);
      totalVolume = amounts.reduce((a, b) => a + b, 0);
      avgTransaction = totalVolume / amounts.length;
    }

    return {
      id: 'transactions',
      name: 'Transaction Analysis',
      type: 'transactions',
      kpis: [
        { label: 'Total Transactions', value: data.length },
        { label: 'Total Volume', value: totalVolume > 0 ? `$${totalVolume.toFixed(2)}` : 'N/A' },
        { label: 'Avg Transaction', value: avgTransaction > 0 ? `$${avgTransaction.toFixed(2)}` : 'N/A' }
      ],
      charts: [],
      insights: [
        `Processed ${data.length} transactions`,
        totalVolume > 0 ? `Total volume: $${totalVolume.toFixed(2)}` : 'Transaction data available',
        'Transaction patterns analyzed'
      ]
    };
  };

  const getIconForTabType = (type: string) => {
    switch (type) {
      case 'users':
      case 'customers':
        return <UsersIcon className="w-5 h-5" />;
      case 'products':
        return <CubeIcon className="w-5 h-5" />;
      case 'transactions':
        return <ArrowTrendingUpIcon className="w-5 h-5" />;
      case 'categories':
        return <BuildingOffice2Icon className="w-5 h-5" />;
      case 'overview':
        return <ChartBarIcon className="w-5 h-5" />;
      default:
        return <CircleStackIcon className="w-5 h-5" />;
    }
  };

  const renderChart = (chart: any) => {
    if (!chart.data || chart.data.length === 0) {
      return <div className="text-gray-500 text-sm">No data available</div>;
    }

    switch (chart.type) {
      case 'bar':
        return (
          <div className="space-y-2">
            {chart.data.slice(0, 5).map((item: any, idx: number) => (
              <div key={idx}>
                <div className="flex justify-between text-sm mb-1">
                  <span className="text-gray-700">{item.label}</span>
                  <span className="font-medium">{item.value}</span>
                </div>
                <div className="w-full bg-gray-200 rounded-full h-2">
                  <div 
                    className="bg-blue-500 h-2 rounded-full"
                    style={{ width: `${(item.value / Math.max(...chart.data.map((d: any) => d.value))) * 100}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        );

      case 'pie':
        const total = chart.data.reduce((sum: number, item: any) => sum + item.value, 0);
        return (
          <div className="space-y-2">
            {chart.data.slice(0, 5).map((item: any, idx: number) => {
              const percentage = (item.value / total) * 100;
              return (
                <div key={idx} className="flex items-center justify-between">
                  <div className="flex items-center space-x-2">
                    <div className={`w-3 h-3 rounded-full bg-${['blue', 'green', 'purple', 'yellow', 'red'][idx % 5]}-500`} />
                    <span className="text-sm text-gray-700">{item.label}</span>
                  </div>
                  <span className="text-sm font-medium">{percentage.toFixed(1)}%</span>
                </div>
              );
            })}
          </div>
        );

      default:
        return <div className="text-gray-500 text-sm">Chart type not supported</div>;
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
      <div className="bg-white rounded-2xl shadow-2xl max-w-6xl w-full max-h-[90vh] overflow-hidden">
        {/* Header */}
        <div className="bg-gradient-to-r from-purple-600 to-indigo-600 p-6 text-white">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <SparklesIcon className="w-8 h-8" />
              <div>
                <h1 className="text-2xl font-bold">Universal Data Insights</h1>
                <p className="text-purple-100">Dynamic analysis for any database</p>
              </div>
            </div>
            <button
              onClick={onClose}
              className="p-2 hover:bg-white hover:bg-opacity-20 rounded-lg transition"
            >
              <span className="sr-only">Close</span>
              <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
        </div>

        {/* Content */}
        <div className="p-6">
          {isLoading && (
            <div className="text-center py-12">
              <div className="w-12 h-12 border-4 border-purple-600 border-t-transparent rounded-full animate-spin mx-auto mb-4" />
              <p className="text-gray-600">Analyzing your data...</p>
            </div>
          )}

          {error && (
            <div className="bg-red-50 border border-red-200 rounded-lg p-4 mb-4">
              <p className="text-red-600">{error}</p>
            </div>
          )}

          {!isLoading && tabs.length > 0 && (
            <>
              {/* Dynamic Tabs */}
              <div className="flex space-x-1 mb-6 border-b">
                {tabs.map((tab, index) => (
                  <button
                    key={tab.id}
                    onClick={() => setActiveTab(index)}
                    className={`flex items-center space-x-2 px-4 py-2 font-medium transition ${
                      activeTab === index
                        ? 'border-b-2 border-purple-600 text-purple-600'
                        : 'text-gray-600 hover:text-gray-900'
                    }`}
                  >
                    {getIconForTabType(tab.type)}
                    <span>{tab.name}</span>
                  </button>
                ))}
              </div>

              {/* Tab Content */}
              <div className="space-y-6">
                {/* KPIs */}
                {tabs[activeTab].kpis.length > 0 && (
                  <div className="grid grid-cols-3 gap-4">
                    {tabs[activeTab].kpis.map((kpi, index) => (
                      <div key={index} className="bg-gray-50 rounded-lg p-4">
                        <div className="text-sm text-gray-600 mb-1">{kpi.label}</div>
                        <div className="text-2xl font-bold text-gray-900">{kpi.value}</div>
                        {kpi.change && (
                          <div className={`text-sm ${kpi.trend === 'up' ? 'text-green-600' : 'text-red-600'}`}>
                            {kpi.change}
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                )}

                {/* Charts */}
                {tabs[activeTab].charts.length > 0 && (
                  <div className="grid grid-cols-2 gap-4">
                    {tabs[activeTab].charts.map((chart, index) => (
                      <div key={index} className="bg-white border rounded-lg p-4">
                        <h3 className="font-medium text-gray-900 mb-3 flex items-center">
                          <ChartBarIcon className="w-4 h-4 mr-2 text-purple-600" />
                          {chart.title}
                        </h3>
                        {renderChart(chart)}
                      </div>
                    ))}
                  </div>
                )}

                {/* Insights */}
                {tabs[activeTab].insights.length > 0 && (
                  <div className="bg-purple-50 rounded-lg p-4">
                    <h3 className="font-medium text-purple-900 mb-2">Key Insights</h3>
                    <ul className="space-y-1">
                      {tabs[activeTab].insights.map((insight, index) => (
                        <li key={index} className="text-sm text-purple-700 flex items-start">
                          <span className="mr-2">•</span>
                          <span>{insight}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            </>
          )}

          {!isLoading && tabs.length === 0 && (
            <div className="text-center py-12 text-gray-500">
              No data available for analysis
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default UniversalInsightsDashboard;