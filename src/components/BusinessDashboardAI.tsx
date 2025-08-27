import React, { useState, useEffect } from 'react';
import { 
  ChartBarIcon, 
  PresentationChartLineIcon,
  UserGroupIcon,
  ArrowTrendingUpIcon,
  ArrowPathIcon,
  SparklesIcon,
  ExclamationTriangleIcon
} from '@heroicons/react/24/outline';
import { dashboardService, BusinessDashboard, AllDashboardsResponse } from '../services/dashboard';
import { connectionService } from '../services/connections';

interface DashboardVariant {
  id: string;
  name: string;
  icon: React.ReactNode;
  description: string;
  insights: string[];
  charts: ChartConfig[];
}

interface ChartConfig {
  type: 'bar' | 'line' | 'pie' | 'metric';
  title: string;
  data: any[];
  insight: string;
  color: string;
}

interface BusinessDashboardAIProps {
  isOpen: boolean;
  onClose: () => void;
}

const BusinessDashboardAI: React.FC<BusinessDashboardAIProps> = ({ isOpen, onClose }) => {
  const [currentDashboard, setCurrentDashboard] = useState(0);
  const [isLoading, setIsLoading] = useState(true);
  const [autoRotate, setAutoRotate] = useState(true);
  const [dashboards, setDashboards] = useState<DashboardVariant[]>([]);
  const [error, setError] = useState<string | null>(null);

  // Load real dashboard data on component mount
  useEffect(() => {
    if (isOpen) {
      loadDashboardData();
    }
  }, [isOpen]);

  const loadDashboardData = async () => {
    try {
      setIsLoading(true);
      setError(null);
      
      // Get first active connection for dashboard data
      const connections = await connectionService.getConnections();
      const activeConnection = connections.find(conn => conn.is_active);
      
      if (!activeConnection) {
        throw new Error('No active database connection found. Please connect a database first.');
      }
      
      // Fetch all dashboards from API
      const dashboardData: AllDashboardsResponse = await dashboardService.getAllDashboards(activeConnection.id);
      
      // Convert API response to component format
      const dashboardVariants: DashboardVariant[] = [
        {
          id: dashboardData.sales.id,
          name: dashboardData.sales.name,
          icon: <ArrowTrendingUpIcon className="w-6 h-6" />,
          description: dashboardData.sales.description,
          insights: dashboardData.sales.insights,
          charts: dashboardData.sales.charts.map(chart => ({
            type: chart.type as 'bar' | 'line' | 'pie' | 'metric',
            title: chart.title,
            data: chart.data,
            insight: chart.insight,
            color: chart.color
          }))
        },
        {
          id: dashboardData.customer.id,
          name: dashboardData.customer.name,
          icon: <UserGroupIcon className="w-6 h-6" />,
          description: dashboardData.customer.description,
          insights: dashboardData.customer.insights,
          charts: dashboardData.customer.charts.map(chart => ({
            type: chart.type as 'bar' | 'line' | 'pie' | 'metric',
            title: chart.title,
            data: chart.data,
            insight: chart.insight,
            color: chart.color
          }))
        },
        {
          id: dashboardData.operations.id,
          name: dashboardData.operations.name,
          icon: <ChartBarIcon className="w-6 h-6" />,
          description: dashboardData.operations.description,
          insights: dashboardData.operations.insights,
          charts: dashboardData.operations.charts.map(chart => ({
            type: chart.type as 'bar' | 'line' | 'pie' | 'metric',
            title: chart.title,
            data: chart.data,
            insight: chart.insight,
            color: chart.color
          }))
        }
      ];
      
      setDashboards(dashboardVariants);
      
    } catch (error: any) {
      console.error('Failed to load dashboard data:', error);
      setError(error.message || 'Failed to load dashboard data');
      // Fallback to sample data on error
      setDashboards(getSampleDashboards());
    } finally {
      setIsLoading(false);
    }
  };

  const getSampleDashboards = (): DashboardVariant[] => [
    {
      id: 'sales-performance',
      name: 'Sales Performance (Sample)',
      icon: <ArrowTrendingUpIcon className="w-6 h-6" />,
      description: 'Sample sales metrics - connect database for real data',
      insights: [
        "This is sample data. Connect your database to see real sales insights.",
        "Revenue trends will be calculated from your actual transaction data.",
        "Customer metrics will reflect your real customer base."
      ],
      charts: [
        {
          type: 'metric',
          title: 'Sample Key Performance Indicators',
          data: [
            { title: 'Total Revenue', value: '$5.3M', change: '+23%', trend: 'up', color: 'text-green-600' },
            { title: 'Active Customers', value: '12,450', change: '+18%', trend: 'up', color: 'text-green-600' },
            { title: 'Average Order Value', value: '$2,180', change: '+5%', trend: 'up', color: 'text-green-600' },
            { title: 'Customer Satisfaction', value: '94%', change: '+15%', trend: 'up', color: 'text-green-600' }
          ],
          insight: 'Sample metrics - connect to database for real data',
          color: 'bg-purple-500'
        }
      ]
    },
    {
      id: 'customer-analytics',
      name: 'Customer Analytics (Sample)',
      icon: <UserGroupIcon className="w-6 h-6" />,
      description: 'Sample customer data - connect to see real analytics',
      insights: [
        "Sample customer insights. Connect your database to see real customer analytics.",
        "Customer behavior patterns will be analyzed from your actual data.",
        "Segmentation will be based on your customer transactions."
      ],
      charts: [
        {
          type: 'metric',
          title: 'Sample Customer Metrics',
          data: [
            { title: 'Total Customers', value: '8,750', change: '+12%', trend: 'up', color: 'text-blue-600' },
            { title: 'New Customers', value: '1,234', change: '+28%', trend: 'up', color: 'text-green-600' },
            { title: 'Retention Rate', value: '87%', change: '+3%', trend: 'up', color: 'text-green-600' },
            { title: 'Lifetime Value', value: '$4,280', change: '+8%', trend: 'up', color: 'text-blue-600' }
          ],
          insight: 'Sample customer metrics - connect to database for real data',
          color: 'bg-indigo-500'
        }
      ]
    },
    {
      id: 'operations-dashboard',
      name: 'Operations Dashboard (Sample)',
      icon: <ChartBarIcon className="w-6 h-6" />,
      description: 'Sample operations data - connect to see real metrics',
      insights: [
        "Sample operations insights. Connect your database to see real operational metrics.",
        "Process efficiency will be calculated from your actual operational data.",
        "KPIs will reflect your real business performance."
      ],
      charts: [
        {
          type: 'metric',
          title: 'Sample Operations KPIs',
          data: [
            { title: 'Efficiency Score', value: '92%', change: '+8%', trend: 'up', color: 'text-green-600' },
            { title: 'Process Time', value: '4.2hrs', change: '-15%', trend: 'up', color: 'text-green-600' },
            { title: 'Quality Rate', value: '98.5%', change: '+2%', trend: 'up', color: 'text-blue-600' },
            { title: 'Cost per Unit', value: '$45', change: '-12%', trend: 'up', color: 'text-green-600' }
          ],
          insight: 'Sample operational metrics - connect to database for real data',
          color: 'bg-teal-500'
        }
      ]
    }
  ];

  // Auto-rotate dashboards every 10 seconds
  useEffect(() => {
    if (autoRotate && isOpen && dashboards.length > 0) {
      const interval = setInterval(() => {
        setCurrentDashboard((prev) => (prev + 1) % dashboards.length);
      }, 10000);
      return () => clearInterval(interval);
    }
  }, [autoRotate, isOpen, dashboards.length]);

  if (!isOpen) return null;

  const currentDashboardData = dashboards[currentDashboard];

  const renderChart = (chart: ChartConfig) => {
    switch (chart.type) {
      case 'metric':
        return (
          <div className="grid grid-cols-2 gap-4">
            {chart.data.map((metric: any, index: number) => (
              <div key={index} className="bg-white rounded-xl p-4 border border-gray-200 shadow-sm hover:shadow-md transition-shadow duration-200">
                <div className="flex items-center justify-between mb-2">
                  <h4 className="text-sm font-medium text-gray-600">{metric.title}</h4>
                  <div className={`flex items-center space-x-1 px-2 py-1 rounded-full text-xs font-medium ${
                    metric.trend === 'up' ? 'bg-green-100 text-green-700' : 
                    metric.trend === 'down' ? 'bg-blue-100 text-blue-700' : 'bg-gray-100 text-gray-700'
                  }`}>
                    <span>{metric.change}</span>
                    <ArrowTrendingUpIcon className={`w-3 h-3 ${metric.trend === 'down' ? 'transform rotate-180' : ''}`} />
                  </div>
                </div>
                <div className="text-2xl font-bold text-gray-900 mb-1">{metric.value}</div>
              </div>
            ))}
          </div>
        );
        
      case 'bar':
        return (
          <div className="space-y-4">
            {chart.data.slice(0, 4).map((item: any, index: number) => {
              const maxValue = Math.max(...chart.data.map((d: any) => d.revenue || d.sales || d.value || 0));
              const percentage = ((item.revenue || item.sales || item.value || 0) / maxValue) * 100;
              const colors = ['bg-blue-500', 'bg-green-500', 'bg-yellow-500', 'bg-purple-500'];
              
              return (
                <div key={index} className="space-y-2">
                  <div className="flex justify-between items-center">
                    <span className="text-sm font-medium text-gray-700">
                      {item.month || item.category || item.name || `Item ${index + 1}`}
                    </span>
                    <span className="text-sm font-semibold text-gray-900">
                      {item.revenue ? `$${(item.revenue / 1000).toFixed(0)}K` : 
                       item.sales ? `$${(item.sales / 1000).toFixed(0)}K` :
                       item.value || '0'}
                    </span>
                  </div>
                  <div className="w-full bg-gray-200 rounded-full h-2">
                    <div 
                      className={`h-2 rounded-full ${colors[index % colors.length]} transition-all duration-500`}
                      style={{ width: `${percentage}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        );
        
      case 'pie':
        return (
          <div className="space-y-3">
            {chart.data.slice(0, 3).map((item: any, index: number) => {
              const colors = ['bg-blue-500', 'bg-red-500', 'bg-green-500'];
              return (
                <div key={index} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                  <div className="flex items-center space-x-3">
                    <div className={`w-3 h-3 rounded-full ${colors[index]}`} />
                    <span className="text-sm font-medium text-gray-700">
                      {item.category || item.segment || item.name || `Category ${index + 1}`}
                    </span>
                  </div>
                  <div className="text-right">
                    <div className="text-sm font-semibold text-gray-900">
                      {item.value || item.percentage || '0'}%
                    </div>
                    {item.sales && (
                      <div className="text-xs text-gray-500">
                        ${(item.sales / 1000).toFixed(0)}K
                      </div>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        );
        
      default:
        return <div className="text-gray-500 text-sm">Chart type not supported: {chart.type}</div>;
    }
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
      <div className="bg-white rounded-2xl shadow-2xl max-w-6xl w-full max-h-[95vh] overflow-hidden">
        {/* Header */}
        <div className="bg-gradient-to-r from-indigo-500 via-purple-500 to-blue-600 p-6 text-white relative overflow-hidden">
          <div className="absolute inset-0 bg-white opacity-10 transform -skew-y-1"></div>
          <div className="relative z-10 flex items-center justify-between">
            <div className="flex items-center space-x-4">
              <div className="w-12 h-12 bg-white bg-opacity-20 rounded-xl flex items-center justify-center backdrop-blur-sm">
                <SparklesIcon className="w-7 h-7 text-white" />
              </div>
              <div>
                <h1 className="text-2xl font-bold">Business Intelligence Dashboard</h1>
                <p className="text-indigo-100 opacity-90">
                  {isLoading ? 'Loading real-time insights...' : 'AI-powered insights and analytics'}
                </p>
              </div>
            </div>
            
            <div className="flex items-center space-x-3">
              <button
                onClick={() => setAutoRotate(!autoRotate)}
                className={`p-2 rounded-lg transition-all duration-200 ${
                  autoRotate ? 'bg-white bg-opacity-20 text-white' : 'bg-white bg-opacity-10 text-indigo-200'
                }`}
                title={autoRotate ? 'Disable auto-rotation' : 'Enable auto-rotation'}
              >
                <ArrowPathIcon className={`w-5 h-5 ${autoRotate ? 'animate-spin' : ''}`} />
              </button>
              
              <button
                onClick={onClose}
                className="p-2 bg-white bg-opacity-20 text-white rounded-lg hover:bg-opacity-30 transition-all duration-200"
              >
                <span className="sr-only">Close</span>
                <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>
          </div>
        </div>

        {/* Loading State */}
        {isLoading && (
          <div className="p-8 text-center">
            <div className="w-16 h-16 mx-auto mb-4 border-4 border-indigo-200 border-t-indigo-600 rounded-full animate-spin"></div>
            <h3 className="text-lg font-semibold text-gray-800 mb-2">Loading Real Data</h3>
            <p className="text-gray-600">Connecting to your database and generating insights...</p>
          </div>
        )}

        {/* Error State */}
        {error && !isLoading && (
          <div className="p-8 text-center">
            <ExclamationTriangleIcon className="w-16 h-16 text-amber-500 mx-auto mb-4" />
            <h3 className="text-lg font-semibold text-gray-800 mb-2">Connection Issue</h3>
            <p className="text-gray-600 mb-4">{error}</p>
            <p className="text-sm text-gray-500">Showing sample data instead. Fix your database connection to see real insights.</p>
          </div>
        )}

        {/* Dashboard Content */}
        {!isLoading && dashboards.length > 0 && currentDashboardData && (
          <>
            {/* Dashboard Tabs */}
            <div className="bg-gray-50 border-b px-6 py-4">
              <div className="flex space-x-1">
                {dashboards.map((dashboard, index) => (
                  <button
                    key={dashboard.id}
                    onClick={() => setCurrentDashboard(index)}
                    className={`flex items-center space-x-2 px-4 py-2 rounded-lg text-sm font-medium transition-all duration-200 ${
                      currentDashboard === index
                        ? 'bg-white text-indigo-600 shadow-sm border border-indigo-200'
                        : 'text-gray-600 hover:text-gray-900 hover:bg-white hover:bg-opacity-50'
                    }`}
                  >
                    {dashboard.icon}
                    <span>{dashboard.name}</span>
                  </button>
                ))}
              </div>
            </div>

            {/* Dashboard Content */}
            <div className="p-6 max-h-[70vh] overflow-y-auto">
              {/* Dashboard Header */}
              <div className="mb-6">
                <h2 className="text-2xl font-bold text-gray-900 mb-2">{currentDashboardData.name}</h2>
                <p className="text-gray-600">{currentDashboardData.description}</p>
              </div>

              {/* Key Insights */}
              <div className="mb-8">
                <h3 className="text-lg font-semibold text-gray-800 mb-4">🔍 Key Insights</h3>
                <div className="space-y-3">
                  {currentDashboardData.insights.map((insight, index) => (
                    <div key={index} className="flex items-start space-x-3 p-4 bg-blue-50 rounded-lg border border-blue-100">
                      <div className="w-2 h-2 bg-blue-500 rounded-full mt-2 flex-shrink-0"></div>
                      <p className="text-gray-700 text-sm leading-relaxed">{insight}</p>
                    </div>
                  ))}
                </div>
              </div>

              {/* Charts Grid */}
              <div className="space-y-8">
                {currentDashboardData.charts.map((chart, index) => (
                  <div key={index} className="bg-gray-50 rounded-xl p-6 border border-gray-200">
                    <div className="flex items-center justify-between mb-4">
                      <h4 className="text-lg font-semibold text-gray-900">{chart.title}</h4>
                      <div className={`w-3 h-3 rounded-full ${chart.color.replace('bg-', 'bg-').replace('-500', '-400')}`}></div>
                    </div>
                    
                    {renderChart(chart)}
                    
                    <div className="mt-4 pt-4 border-t border-gray-200">
                      <p className="text-sm text-gray-600 flex items-center">
                        <SparklesIcon className="w-4 h-4 mr-2 text-indigo-500" />
                        {chart.insight}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
};

export default BusinessDashboardAI;