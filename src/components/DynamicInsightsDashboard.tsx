import React, { useState, useEffect } from 'react';
import { 
  ChartBarIcon, 
  PresentationChartLineIcon,
  UserGroupIcon,
  ArrowTrendingUpIcon,
  ArrowTrendingDownIcon,
  SparklesIcon,
  ExclamationTriangleIcon,
  BuildingOfficeIcon,
  CurrencyDollarIcon,
  LightBulbIcon,
  ChartPieIcon,
  XMarkIcon,
  ArrowPathIcon
} from '@heroicons/react/24/outline';
import { insightsService, DynamicInsightsResponse } from '../services/insights';
import { connectionService } from '../services/connections';
import AnimatedKPICard from './AnimatedKPICard';

interface DynamicInsightsDashboardProps {
  isOpen: boolean;
  onClose: () => void;
  userQuery?: string;
  queryResult?: any;
}

interface TabData {
  id: string;
  name: string;
  icon: React.ReactNode;
  color: string;
}

const DynamicInsightsDashboard: React.FC<DynamicInsightsDashboardProps> = ({ 
  isOpen, 
  onClose, 
  userQuery = "Give me full information about departments customers and sales please",
  queryResult
}) => {
  const [currentTab, setCurrentTab] = useState(0);
  const [isLoading, setIsLoading] = useState(true);
  const [insights, setInsights] = useState<DynamicInsightsResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const tabs: TabData[] = [
    {
      id: 'departments',
      name: 'Departments',
      icon: <BuildingOfficeIcon className="w-5 h-5" />,
      color: 'from-blue-500 to-indigo-600'
    },
    {
      id: 'customers',
      name: 'People & Customers',
      icon: <UserGroupIcon className="w-5 h-5" />,
      color: 'from-green-500 to-emerald-600'
    },
    {
      id: 'sales',
      name: 'Products & Sales',
      icon: <CurrencyDollarIcon className="w-5 h-5" />,
      color: 'from-purple-500 to-pink-600'
    },
    {
      id: 'insights',
      name: 'AI Insights',
      icon: <LightBulbIcon className="w-5 h-5" />,
      color: 'from-orange-500 to-red-600'
    }
  ];

  // Load dynamic insights when modal opens
  useEffect(() => {
    if (isOpen) {
      loadDynamicInsights();
    }
  }, [isOpen, userQuery]);

  const loadDynamicInsights = async () => {
    try {
      setIsLoading(true);
      setError(null);
      
      // Get first active connection
      const connections = await connectionService.getConnections();
      const activeConnection = connections.find(conn => conn.is_active);
      
      if (!activeConnection) {
        throw new Error('No active database connection found. Please connect a database first.');
      }
      
      // Fetch dynamic insights
      const insightsData = await insightsService.getDynamicInsightsFromQuery(
        activeConnection.id, 
        userQuery
      );
      
      setInsights(insightsData);
      
    } catch (error: any) {
      console.error('Failed to load dynamic insights:', error);
      setError(error.message || 'Failed to load insights');
    } finally {
      setIsLoading(false);
    }
  };

  if (!isOpen) return null;

  const renderKPICard = (title: string, value: string | number, change?: number, trend?: string, description?: string, icon?: React.ReactNode, color?: string) => (
    <AnimatedKPICard
      title={title}
      value={value}
      change={change}
      trend={trend}
      description={description}
      icon={icon}
      color={color}
      animated={true}
    />
  );

  const renderChart = (chart: any) => {
    const colors = ['bg-blue-500', 'bg-green-500', 'bg-yellow-500', 'bg-purple-500', 'bg-pink-500', 'bg-indigo-500'];
    
    if (chart.type === 'doughnut') {
      return (
        <div className="space-y-3">
          {chart.data.slice(0, 6).map((item: any, index: number) => (
            <div key={index} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
              <div className="flex items-center space-x-3">
                <div className={`w-3 h-3 rounded-full ${colors[index % colors.length]}`} />
                <span className="text-sm font-medium text-gray-700">{item.name}</span>
              </div>
              <div className="text-right">
                <div className="text-sm font-semibold text-gray-900">{item.value}</div>
                {item.percentage && (
                  <div className="text-xs text-gray-500">{item.percentage}%</div>
                )}
              </div>
            </div>
          ))}
        </div>
      );
    }
    
    if (chart.type === 'bar') {
      const maxValue = Math.max(...chart.data.map((d: any) => d.list_price || d.value || 0));
      return (
        <div className="space-y-4">
          {chart.data.slice(0, 8).map((item: any, index: number) => {
            const value = item.list_price || item.value || 0;
            const percentage = maxValue > 0 ? (value / maxValue) * 100 : 0;
            
            return (
              <div key={index} className="space-y-2">
                <div className="flex justify-between items-center">
                  <span className="text-sm font-medium text-gray-700 truncate pr-2">
                    {item.name}
                  </span>
                  <div className="text-right">
                    <span className="text-sm font-semibold text-gray-900">
                      ${typeof value === 'number' ? value.toLocaleString() : value}
                    </span>
                    {item.margin && (
                      <div className="text-xs text-gray-500">{item.margin}% margin</div>
                    )}
                  </div>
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
    }
    
    return <div className="text-gray-500 text-sm">Chart visualization coming soon...</div>;
  };

  const renderDepartmentsTab = () => {
    if (!insights?.data.departments) return null;
    
    return (
      <div className="space-y-6">
        {/* Department KPIs */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {renderKPICard(
            "Total Departments", 
            insights.data.departments.total_departments,
            undefined,
            undefined,
            "Active departments in your organization",
            <BuildingOfficeIcon />,
            "from-blue-500 to-indigo-600"
          )}
          {renderKPICard(
            "Total Employees", 
            insights.data.departments.total_employees,
            undefined,
            undefined,
            "Active employees across all departments",
            <UserGroupIcon />,
            "from-green-500 to-emerald-600"
          )}
          {renderKPICard(
            "Largest Department", 
            insights.data.departments.breakdown[0]?.department || "N/A",
            insights.data.departments.breakdown[0]?.employee_percentage,
            undefined,
            `${insights.data.departments.breakdown[0]?.employee_count || 0} employees`,
            <ChartBarIcon />,
            "from-purple-500 to-pink-600"
          )}
        </div>
        
        {/* Department Breakdown */}
        <div className="bg-white rounded-xl p-6 border border-gray-200">
          <h4 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
            <ChartPieIcon className="w-5 h-5 mr-2 text-blue-500" />
            Department Distribution
          </h4>
          <div className="space-y-3">
            {insights.data.departments.breakdown.slice(0, 10).map((dept, index) => (
              <div key={index} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                <span className="text-sm font-medium text-gray-700">{dept.department}</span>
                <div className="text-right">
                  <div className="text-sm font-semibold text-gray-900">{dept.employee_count} employees</div>
                  <div className="text-xs text-gray-500">{dept.employee_percentage}% of total</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    );
  };

  const renderCustomersTab = () => {
    if (!insights?.data.customers) return null;
    
    return (
      <div className="space-y-6">
        {/* Customer KPIs */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {renderKPICard(
            "Total People", 
            insights.data.customers.total_customers,
            undefined,
            undefined,
            "People in your database",
            <UserGroupIcon />,
            "from-green-500 to-emerald-600"
          )}
          {renderKPICard(
            "Person Types", 
            insights.data.customers.metrics?.person_types || 0,
            undefined,
            undefined,
            "Different person categories",
            <ChartPieIcon />,
            "from-blue-500 to-cyan-600"
          )}
          {renderKPICard(
            "Largest Group", 
            `${insights.data.customers.metrics?.largest_group_percentage || 0}%`,
            undefined,
            undefined,
            insights.data.customers.top_customers[0]?.name || "N/A",
            <ArrowTrendingUpIcon />,
            "from-purple-500 to-pink-600"
          )}
        </div>
        
        {/* Person Types Chart */}
        {insights.data.charts.find(chart => chart.id === 'person-types') && (
          <div className="bg-white rounded-xl p-6 border border-gray-200">
            <h4 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
              <UserGroupIcon className="w-5 h-5 mr-2 text-green-500" />
              {insights.data.charts.find(chart => chart.id === 'person-types')?.title}
            </h4>
            {renderChart(insights.data.charts.find(chart => chart.id === 'person-types'))}
          </div>
        )}
      </div>
    );
  };

  const renderSalesTab = () => {
    if (!insights?.data.sales) return null;
    
    return (
      <div className="space-y-6">
        {/* Sales KPIs */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
          {renderKPICard(
            "Total Products", 
            insights.data.sales.metrics.total_products,
            undefined,
            undefined,
            "Products in catalog",
            <ChartBarIcon />,
            "from-blue-500 to-indigo-600"
          )}
          {renderKPICard(
            "Avg List Price", 
            `$${insights.data.sales.metrics.avg_list_price.toLocaleString()}`,
            undefined,
            undefined,
            "Average product price",
            <CurrencyDollarIcon />,
            "from-green-500 to-emerald-600"
          )}
          {renderKPICard(
            "Profit Margin", 
            `${insights.data.sales.metrics.profit_margin}%`,
            insights.data.sales.growth_rate,
            undefined,
            "Average profit margin",
            <ArrowTrendingUpIcon />,
            "from-purple-500 to-pink-600"
          )}
          {renderKPICard(
            "Total Value", 
            `$${insights.data.sales.total_revenue.toLocaleString()}`,
            undefined,
            undefined,
            "Total catalog value",
            <PresentationChartLineIcon />,
            "from-orange-500 to-red-600"
          )}
        </div>
        
        {/* Product Pricing Chart */}
        {insights.data.charts.find(chart => chart.id === 'product-pricing') && (
          <div className="bg-white rounded-xl p-6 border border-gray-200">
            <h4 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
              <ChartBarIcon className="w-5 h-5 mr-2 text-purple-500" />
              {insights.data.charts.find(chart => chart.id === 'product-pricing')?.title}
            </h4>
            {renderChart(insights.data.charts.find(chart => chart.id === 'product-pricing'))}
          </div>
        )}
      </div>
    );
  };

  const renderInsightsTab = () => {
    if (!insights?.data.recommendations) return null;
    
    return (
      <div className="space-y-6">
        {/* Key Metrics */}
        {insights.data.key_metrics.length > 0 && (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {insights.data.key_metrics.slice(0, 6).map((metric, index) => (
              <div key={index}>
                {renderKPICard(
                  metric.name,
                  metric.value,
                  metric.percentage_change,
                  metric.trend,
                  metric.description
                )}
              </div>
            ))}
          </div>
        )}
        
        {/* AI Recommendations */}
        <div className="bg-gradient-to-br from-orange-50 to-red-50 rounded-xl p-6 border border-orange-200">
          <h4 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
            <SparklesIcon className="w-5 h-5 mr-2 text-orange-500" />
            AI-Powered Business Recommendations
          </h4>
          <div className="space-y-4">
            {insights.data.recommendations.map((recommendation, index) => (
              <div key={index} className="bg-white/70 rounded-lg p-4 border border-orange-100">
                <p className="text-gray-800 text-sm leading-relaxed">{recommendation}</p>
              </div>
            ))}
          </div>
        </div>
        
        {/* Data Summary */}
        <div className="bg-blue-50 rounded-xl p-6 border border-blue-200">
          <h4 className="text-lg font-semibold text-gray-900 mb-4">Executive Summary</h4>
          <p className="text-gray-800 leading-relaxed">{insights.data.summary}</p>
        </div>
      </div>
    );
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
      <div className="bg-white rounded-2xl shadow-2xl max-w-7xl w-full max-h-[95vh] overflow-hidden">
        {/* Header */}
        <div className="bg-gradient-to-r from-indigo-600 via-purple-600 to-pink-600 p-6 text-white relative overflow-hidden">
          <div className="absolute inset-0 bg-white opacity-10 transform -skew-y-1"></div>
          <div className="relative z-10 flex items-center justify-between">
            <div className="flex items-center space-x-4">
              <div className="w-12 h-12 bg-white bg-opacity-20 rounded-xl flex items-center justify-center backdrop-blur-sm">
                <SparklesIcon className="w-7 h-7 text-white" />
              </div>
              <div>
                <h1 className="text-2xl font-bold">Dynamic Business Intelligence</h1>
                <p className="text-purple-100 opacity-90">
                  {isLoading ? 'Generating real-time insights...' : 'AI-powered analysis with real data'}
                </p>
              </div>
            </div>
            
            <div className="flex items-center space-x-3">
              <button
                onClick={loadDynamicInsights}
                className="p-2 bg-white bg-opacity-20 text-white rounded-lg hover:bg-opacity-30 transition-all duration-200"
                title="Refresh insights"
              >
                <ArrowPathIcon className="w-5 h-5" />
              </button>
              
              <button
                onClick={onClose}
                className="p-2 bg-white bg-opacity-20 text-white rounded-lg hover:bg-opacity-30 transition-all duration-200"
              >
                <XMarkIcon className="w-5 h-5" />
              </button>
            </div>
          </div>
        </div>

        {/* Loading State */}
        {isLoading && (
          <div className="p-12 text-center">
            <div className="w-16 h-16 mx-auto mb-6 border-4 border-purple-200 border-t-purple-600 rounded-full animate-spin"></div>
            <h3 className="text-xl font-semibold text-gray-800 mb-3">Analyzing Real Data</h3>
            <p className="text-gray-600">Connecting to your database and generating AI-powered insights...</p>
            <div className="mt-4 text-sm text-purple-600">Processing: {userQuery}</div>
          </div>
        )}

        {/* Error State */}
        {error && !isLoading && (
          <div className="p-12 text-center">
            <ExclamationTriangleIcon className="w-16 h-16 text-amber-500 mx-auto mb-4" />
            <h3 className="text-xl font-semibold text-gray-800 mb-3">Connection Issue</h3>
            <p className="text-gray-600 mb-6">{error}</p>
            <button
              onClick={loadDynamicInsights}
              className="bg-purple-600 text-white px-6 py-3 rounded-lg font-medium hover:bg-purple-700 transition-colors"
            >
              Try Again
            </button>
          </div>
        )}

        {/* Dashboard Content */}
        {!isLoading && !error && insights && (
          <>
            {/* Tab Navigation */}
            <div className="bg-gray-50 border-b px-6 py-4">
              <div className="flex space-x-1 overflow-x-auto">
                {tabs.map((tab, index) => (
                  <button
                    key={tab.id}
                    onClick={() => setCurrentTab(index)}
                    className={`flex items-center space-x-2 px-6 py-3 rounded-lg text-sm font-medium transition-all duration-200 whitespace-nowrap ${
                      currentTab === index
                        ? 'bg-white text-purple-600 shadow-sm border border-purple-200'
                        : 'text-gray-600 hover:text-gray-900 hover:bg-white hover:bg-opacity-50'
                    }`}
                  >
                    {tab.icon}
                    <span>{tab.name}</span>
                  </button>
                ))}
              </div>
            </div>

            {/* Tab Content */}
            <div className="p-6 max-h-[70vh] overflow-y-auto">
              <div className="mb-4 text-xs text-gray-500">
                Generated: {new Date(insights.data.generated_at).toLocaleString()}
              </div>
              
              {currentTab === 0 && renderDepartmentsTab()}
              {currentTab === 1 && renderCustomersTab()}
              {currentTab === 2 && renderSalesTab()}
              {currentTab === 3 && renderInsightsTab()}
            </div>
          </>
        )}
      </div>
    </div>
  );
};

export default DynamicInsightsDashboard;