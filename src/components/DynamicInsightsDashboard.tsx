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
import CircularProgressChart from './charts/CircularProgressChart';
import DonutChart from './charts/DonutChart';
import BarChart from './charts/BarChart';
import MetricCard from './charts/MetricCard';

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
  gradient: string;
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
  const [animationPhase, setAnimationPhase] = useState(0);

  const tabs: TabData[] = [
    {
      id: 'departments',
      name: 'Departments',
      icon: <BuildingOfficeIcon className="w-5 h-5" />,
      color: 'from-blue-500 to-indigo-600',
      gradient: 'from-blue-50 via-indigo-50 to-purple-50'
    },
    {
      id: 'customers',
      name: 'People & Customers',
      icon: <UserGroupIcon className="w-5 h-5" />,
      color: 'from-green-500 to-emerald-600',
      gradient: 'from-green-50 via-emerald-50 to-teal-50'
    },
    {
      id: 'sales',
      name: 'Products & Sales',
      icon: <CurrencyDollarIcon className="w-5 h-5" />,
      color: 'from-purple-500 to-pink-600',
      gradient: 'from-purple-50 via-pink-50 to-rose-50'
    },
    {
      id: 'insights',
      name: 'AI Insights',
      icon: <LightBulbIcon className="w-5 h-5" />,
      color: 'from-orange-500 to-red-600',
      gradient: 'from-orange-50 via-red-50 to-pink-50'
    }
  ];

  // Load dynamic insights when modal opens
  useEffect(() => {
    if (isOpen) {
      loadDynamicInsights();
    }
  }, [isOpen, userQuery]);

  // Animation phases for loading
  useEffect(() => {
    if (isLoading) {
      const interval = setInterval(() => {
        setAnimationPhase(prev => (prev + 1) % 4);
      }, 800);
      return () => clearInterval(interval);
    }
  }, [isLoading]);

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

  const renderDepartmentsTab = () => {
    if (!insights?.data.departments) return null;
    
    const deptData = insights.data.departments;
    const topDepartments = deptData.breakdown.slice(0, 8);
    
    return (
      <div className="space-y-8">
        {/* Department KPIs with enhanced animations */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <MetricCard
            title="Total Departments"
            value={deptData.total_departments}
            icon={<BuildingOfficeIcon className="w-6 h-6" />}
            color="from-blue-500 to-indigo-600"
            description="Active departments in your organization"
            animated={true}
          />
          <MetricCard
            title="Total Employees"
            value={deptData.total_employees}
            icon={<UserGroupIcon className="w-6 h-6" />}
            color="from-green-500 to-emerald-600"
            description="Active employees across all departments"
            animated={true}
          />
          <MetricCard
            title="Largest Department"
            value={deptData.breakdown[0]?.department || "N/A"}
            subValue={`${deptData.breakdown[0]?.employee_percentage || 0}%`}
            icon={<ChartBarIcon className="w-6 h-6" />}
            color="from-purple-500 to-pink-600"
            description={`${deptData.breakdown[0]?.employee_count || 0} employees`}
            animated={true}
          />
        </div>
        
        {/* Enhanced Department Distribution with Donut Chart */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          <div className="bg-white/90 backdrop-blur-xl rounded-2xl p-8 border border-gray-200/50 shadow-xl">
            <h4 className="text-xl font-bold text-gray-900 mb-6 flex items-center">
              <ChartPieIcon className="w-6 h-6 mr-3 text-blue-500" />
              Department Distribution
            </h4>
            <DonutChart
              data={topDepartments.map(dept => ({
                name: dept.department,
                value: dept.employee_count,
                percentage: dept.employee_percentage
              }))}
              centerText="Departments"
              centerValue={deptData.total_departments.toString()}
            />
          </div>
          
          {/* Department Performance Bars */}
          <div className="bg-white/90 backdrop-blur-xl rounded-2xl p-8 border border-gray-200/50 shadow-xl">
            <h4 className="text-xl font-bold text-gray-900 mb-6 flex items-center">
              <ChartBarIcon className="w-6 h-6 mr-3 text-purple-500" />
              Employee Distribution
            </h4>
            <BarChart
              data={topDepartments.map(dept => ({
                name: dept.department,
                value: dept.employee_count,
                percentage: dept.employee_percentage
              }))}
              maxValue={Math.max(...topDepartments.map(d => d.employee_count))}
              color="from-purple-500 to-pink-600"
            />
          </div>
        </div>
        
        {/* Department Insights */}
        <div className="bg-gradient-to-br from-blue-50 via-indigo-50 to-purple-50 rounded-2xl p-8 border border-blue-200/50 shadow-xl">
          <h4 className="text-xl font-bold text-gray-900 mb-6 flex items-center">
            <SparklesIcon className="w-6 h-6 mr-3 text-blue-500" />
            Department Insights
          </h4>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {deptData.insights.map((insight, index) => (
              <div key={index} className="bg-white/70 backdrop-blur-sm rounded-xl p-4 border border-blue-200/30">
                <p className="text-gray-800 text-sm leading-relaxed">{insight}</p>
              </div>
            ))}
          </div>
        </div>
      </div>
    );
  };

  const renderCustomersTab = () => {
    if (!insights?.data.customers) return null;
    
    const customerData = insights.data.customers;
    const personTypes = customerData.top_customers || [];
    
    return (
      <div className="space-y-8">
        {/* Customer KPIs */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <MetricCard
            title="Total People"
            value={customerData.total_customers}
            icon={<UserGroupIcon className="w-6 h-6" />}
            color="from-green-500 to-emerald-600"
            description="People in your database"
            animated={true}
          />
          <MetricCard
            title="Person Types"
            value={customerData.metrics?.person_types || 0}
            icon={<ChartPieIcon className="w-6 h-6" />}
            color="from-blue-500 to-cyan-600"
            description="Different person categories"
            animated={true}
          />
          <CircularProgressChart
            title="Largest Group"
            percentage={customerData.metrics?.largest_group_percentage || 0}
            label={personTypes[0]?.name || "N/A"}
            color="from-purple-500 to-pink-600"
            size={120}
          />
        </div>
        
        {/* Person Types Visualization */}
        {insights.data.charts.find(chart => chart.id === 'person-types') && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
            <div className="bg-white/90 backdrop-blur-xl rounded-2xl p-8 border border-gray-200/50 shadow-xl">
              <h4 className="text-xl font-bold text-gray-900 mb-6 flex items-center">
                <UserGroupIcon className="w-6 h-6 mr-3 text-green-500" />
                Person Types Distribution
              </h4>
              <DonutChart
                data={personTypes.map(type => ({
                  name: type.name,
                  value: type.count || 0,
                  percentage: type.percentage || 0
                }))}
                centerText="People"
                centerValue={customerData.total_customers.toString()}
              />
            </div>
            
            {/* Customer Metrics Grid */}
            <div className="space-y-4">
              {personTypes.slice(0, 6).map((type, index) => (
                <div key={index} className="bg-white/90 backdrop-blur-xl rounded-xl p-4 border border-gray-200/50 shadow-lg hover:shadow-xl transition-all duration-300 transform hover:scale-105">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center space-x-3">
                      <div className={`w-10 h-10 rounded-full bg-gradient-to-r ${
                        ['from-blue-400 to-blue-600', 'from-green-400 to-green-600', 'from-purple-400 to-purple-600', 
                         'from-orange-400 to-orange-600', 'from-pink-400 to-pink-600', 'from-indigo-400 to-indigo-600'][index % 6]
                      } flex items-center justify-center text-white font-bold text-sm shadow-lg`}>
                        {type.name.charAt(0)}
                      </div>
                      <div>
                        <p className="font-semibold text-gray-900">{type.name}</p>
                        <p className="text-sm text-gray-600">{type.count || 0} people</p>
                      </div>
                    </div>
                    <div className="text-right">
                      <div className="text-2xl font-bold text-gray-900">{type.percentage || 0}%</div>
                      <div className="w-16 h-2 bg-gray-200 rounded-full overflow-hidden">
                        <div 
                          className={`h-full bg-gradient-to-r ${
                            ['from-blue-400 to-blue-600', 'from-green-400 to-green-600', 'from-purple-400 to-purple-600', 
                             'from-orange-400 to-orange-600', 'from-pink-400 to-pink-600', 'from-indigo-400 to-indigo-600'][index % 6]
                          } transition-all duration-1000 ease-out`}
                          style={{ width: `${type.percentage || 0}%` }}
                        />
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    );
  };

  const renderSalesTab = () => {
    if (!insights?.data.sales) return null;
    
    const salesData = insights.data.sales;
    const productChart = insights.data.charts.find(chart => chart.id === 'product-pricing');
    
    return (
      <div className="space-y-8">
        {/* Sales KPIs with enhanced visuals */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <MetricCard
            title="Total Products"
            value={salesData.metrics.total_products}
            icon={<ChartBarIcon className="w-6 h-6" />}
            color="from-blue-500 to-indigo-600"
            description="Products in catalog"
            animated={true}
          />
          <MetricCard
            title="Avg List Price"
            value={`$${salesData.metrics.avg_list_price.toLocaleString()}`}
            icon={<CurrencyDollarIcon className="w-6 h-6" />}
            color="from-green-500 to-emerald-600"
            description="Average product price"
            animated={true}
          />
          <CircularProgressChart
            title="Profit Margin"
            percentage={salesData.metrics.profit_margin}
            label="Margin"
            color="from-purple-500 to-pink-600"
            size={100}
            showPercentage={true}
          />
          <MetricCard
            title="Total Value"
            value={`$${salesData.total_revenue.toLocaleString()}`}
            icon={<PresentationChartLineIcon className="w-6 h-6" />}
            color="from-orange-500 to-red-600"
            description="Total catalog value"
            animated={true}
          />
        </div>
        
        {/* Product Analysis Charts */}
        {productChart && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
            {/* Product Pricing Bar Chart */}
            <div className="bg-white/90 backdrop-blur-xl rounded-2xl p-8 border border-gray-200/50 shadow-xl">
              <h4 className="text-xl font-bold text-gray-900 mb-6 flex items-center">
                <ChartBarIcon className="w-6 h-6 mr-3 text-purple-500" />
                {productChart.title}
              </h4>
              <BarChart
                data={productChart.data.map(item => ({
                  name: item.name,
                  value: item.list_price || 0,
                  percentage: ((item.list_price || 0) / Math.max(...productChart.data.map(d => d.list_price || 0))) * 100
                }))}
                maxValue={Math.max(...productChart.data.map(d => d.list_price || 0))}
                color="from-purple-500 to-pink-600"
                formatValue={(value) => `$${value.toLocaleString()}`}
              />
            </div>
            
            {/* Product Categories Donut */}
            <div className="bg-white/90 backdrop-blur-xl rounded-2xl p-8 border border-gray-200/50 shadow-xl">
              <h4 className="text-xl font-bold text-gray-900 mb-6 flex items-center">
                <ChartPieIcon className="w-6 h-6 mr-3 text-indigo-500" />
                Product Value Distribution
              </h4>
              <DonutChart
                data={productChart.data.slice(0, 6).map((item, index) => ({
                  name: item.name,
                  value: item.list_price || 0,
                  percentage: ((item.list_price || 0) / productChart.data.reduce((sum, d) => sum + (d.list_price || 0), 0)) * 100
                }))}
                centerText="Products"
                centerValue={salesData.metrics.total_products.toString()}
              />
            </div>
          </div>
        )}
        
        {/* Sales Insights */}
        <div className="bg-gradient-to-br from-purple-50 via-pink-50 to-rose-50 rounded-2xl p-8 border border-purple-200/50 shadow-xl">
          <h4 className="text-xl font-bold text-gray-900 mb-6 flex items-center">
            <SparklesIcon className="w-6 h-6 mr-3 text-purple-500" />
            Sales Intelligence
          </h4>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {salesData.insights.map((insight, index) => (
              <div key={index} className="bg-white/70 backdrop-blur-sm rounded-xl p-6 border border-purple-200/30 hover:shadow-lg transition-all duration-300">
                <div className="flex items-start space-x-3">
                  <div className={`w-8 h-8 rounded-full bg-gradient-to-r ${
                    ['from-blue-400 to-blue-600', 'from-green-400 to-green-600', 'from-purple-400 to-purple-600', 'from-orange-400 to-orange-600'][index % 4]
                  } flex items-center justify-center text-white font-bold text-xs flex-shrink-0`}>
                    {index + 1}
                  </div>
                  <p className="text-gray-800 text-sm leading-relaxed">{insight}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    );
  };

  const renderInsightsTab = () => {
    if (!insights?.data.recommendations) return null;
    
    return (
      <div className="space-y-8">
        {/* Key Metrics Grid */}
        {insights.data.key_metrics.length > 0 && (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {insights.data.key_metrics.slice(0, 6).map((metric, index) => (
              <MetricCard
                key={index}
                title={metric.name}
                value={metric.value}
                change={metric.percentage_change}
                trend={metric.trend}
                description={metric.description}
                color={`from-${['blue', 'green', 'purple', 'orange', 'pink', 'indigo'][index % 6]}-500 to-${['blue', 'green', 'purple', 'orange', 'pink', 'indigo'][index % 6]}-600`}
                animated={true}
              />
            ))}
          </div>
        )}
        
        {/* AI Recommendations with enhanced styling */}
        <div className="bg-gradient-to-br from-orange-50 via-red-50 to-pink-50 rounded-2xl p-8 border border-orange-200/50 shadow-xl">
          <h4 className="text-2xl font-bold text-gray-900 mb-6 flex items-center">
            <SparklesIcon className="w-8 h-8 mr-4 text-orange-500" />
            AI-Powered Business Recommendations
          </h4>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {insights.data.recommendations.map((recommendation, index) => (
              <div key={index} className="group bg-white/80 backdrop-blur-sm rounded-xl p-6 border border-orange-200/50 hover:shadow-xl transition-all duration-500 transform hover:scale-105">
                <div className="flex items-start space-x-4">
                  <div className={`w-12 h-12 rounded-xl bg-gradient-to-r ${
                    ['from-orange-400 to-red-500', 'from-red-400 to-pink-500', 'from-pink-400 to-rose-500', 
                     'from-purple-400 to-indigo-500', 'from-blue-400 to-cyan-500', 'from-green-400 to-emerald-500'][index % 6]
                  } flex items-center justify-center text-white font-bold text-lg shadow-lg group-hover:scale-110 transition-transform duration-300`}>
                    {index + 1}
                  </div>
                  <div className="flex-1">
                    <p className="text-gray-800 leading-relaxed font-medium">{recommendation}</p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
        
        {/* Executive Summary */}
        <div className="bg-gradient-to-br from-blue-50 via-indigo-50 to-purple-50 rounded-2xl p-8 border border-blue-200/50 shadow-xl">
          <h4 className="text-xl font-bold text-gray-900 mb-4 flex items-center">
            <PresentationChartLineIcon className="w-6 h-6 mr-3 text-blue-500" />
            Executive Summary
          </h4>
          <div className="bg-white/70 backdrop-blur-sm rounded-xl p-6 border border-blue-200/30">
            <p className="text-gray-800 leading-relaxed text-lg">{insights.data.summary}</p>
          </div>
        </div>
      </div>
    );
  };

  return (
    <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4 z-50">
      <div className="bg-white/95 backdrop-blur-xl rounded-3xl shadow-2xl max-w-7xl w-full max-h-[95vh] overflow-hidden border border-white/20">
        {/* Enhanced Header with Gradient */}
        <div className="bg-gradient-to-r from-indigo-600 via-purple-600 to-pink-600 p-8 text-white relative overflow-hidden">
          <div className="absolute inset-0 bg-white/10 transform -skew-y-1"></div>
          <div className="absolute inset-0 bg-gradient-to-r from-blue-400/20 via-purple-400/20 to-pink-400/20 animate-pulse"></div>
          <div className="relative z-10 flex items-center justify-between">
            <div className="flex items-center space-x-6">
              <div className="w-16 h-16 bg-white/20 rounded-2xl flex items-center justify-center backdrop-blur-sm shadow-xl">
                <SparklesIcon className="w-8 h-8 text-white" />
              </div>
              <div>
                <h1 className="text-3xl font-bold mb-2">Dynamic Business Intelligence</h1>
                <p className="text-purple-100 opacity-90 text-lg">
                  {isLoading ? 'Generating real-time insights...' : 'AI-powered analysis with real data'}
                </p>
              </div>
            </div>
            
            <div className="flex items-center space-x-4">
              <button
                onClick={loadDynamicInsights}
                className="p-3 bg-white/20 text-white rounded-xl hover:bg-white/30 transition-all duration-200 shadow-lg hover:shadow-xl transform hover:scale-110"
                title="Refresh insights"
              >
                <ArrowPathIcon className="w-6 h-6" />
              </button>
              
              <button
                onClick={onClose}
                className="p-3 bg-white/20 text-white rounded-xl hover:bg-white/30 transition-all duration-200 shadow-lg hover:shadow-xl transform hover:scale-110"
              >
                <XMarkIcon className="w-6 h-6" />
              </button>
            </div>
          </div>
        </div>

        {/* Enhanced Loading State */}
        {isLoading && (
          <div className="p-16 text-center">
            <div className="relative w-24 h-24 mx-auto mb-8">
              {/* Animated rings */}
              <div className="absolute inset-0 rounded-full border-4 border-purple-200"></div>
              <div className="absolute inset-0 rounded-full border-4 border-purple-500 border-t-transparent animate-spin"></div>
              <div className="absolute inset-2 rounded-full border-4 border-pink-300 border-r-transparent animate-spin animation-delay-150"></div>
              <div className="absolute inset-4 rounded-full border-4 border-indigo-400 border-b-transparent animate-spin animation-delay-300"></div>
              
              {/* Center icon */}
              <div className="absolute inset-6 rounded-full bg-gradient-to-r from-purple-500 to-pink-600 flex items-center justify-center">
                <SparklesIcon className="w-6 h-6 text-white animate-pulse" />
              </div>
            </div>
            
            <h3 className="text-2xl font-bold text-gray-800 mb-4">Analyzing Real Data</h3>
            <p className="text-gray-600 text-lg mb-6">Connecting to your database and generating AI-powered insights...</p>
            
            {/* Loading phases */}
            <div className="space-y-3 max-w-md mx-auto">
              {[
                'Connecting to database...',
                'Analyzing data patterns...',
                'Generating insights...',
                'Creating visualizations...'
              ].map((phase, index) => (
                <div key={index} className={`flex items-center space-x-3 p-3 rounded-lg transition-all duration-500 ${
                  animationPhase >= index ? 'bg-purple-100 text-purple-800' : 'bg-gray-100 text-gray-500'
                }`}>
                  <div className={`w-4 h-4 rounded-full ${
                    animationPhase >= index ? 'bg-purple-500 animate-pulse' : 'bg-gray-300'
                  }`}></div>
                  <span className="text-sm font-medium">{phase}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Error State */}
        {error && !isLoading && (
          <div className="p-16 text-center">
            <ExclamationTriangleIcon className="w-20 h-20 text-amber-500 mx-auto mb-6" />
            <h3 className="text-2xl font-bold text-gray-800 mb-4">Connection Issue</h3>
            <p className="text-gray-600 mb-8 text-lg">{error}</p>
            <button
              onClick={loadDynamicInsights}
              className="bg-gradient-to-r from-purple-600 to-pink-600 text-white px-8 py-4 rounded-xl font-semibold hover:from-purple-700 hover:to-pink-700 transition-all duration-200 shadow-lg hover:shadow-xl transform hover:scale-105"
            >
              Try Again
            </button>
          </div>
        )}

        {/* Dashboard Content */}
        {!isLoading && !error && insights && (
          <>
            {/* Enhanced Tab Navigation */}
            <div className="bg-gradient-to-r from-gray-50 via-blue-50 to-purple-50 border-b px-8 py-6">
              <div className="flex space-x-2 overflow-x-auto">
                {tabs.map((tab, index) => (
                  <button
                    key={tab.id}
                    onClick={() => setCurrentTab(index)}
                    className={`flex items-center space-x-3 px-6 py-4 rounded-xl text-sm font-semibold transition-all duration-300 whitespace-nowrap transform hover:scale-105 ${
                      currentTab === index
                        ? `bg-gradient-to-r ${tab.color} text-white shadow-xl border-2 border-white/20`
                        : 'text-gray-600 hover:text-gray-900 hover:bg-white/60 border-2 border-transparent'
                    }`}
                  >
                    <div className={`w-6 h-6 ${currentTab === index ? 'text-white' : 'text-gray-500'}`}>
                      {tab.icon}
                    </div>
                    <span>{tab.name}</span>
                  </button>
                ))}
              </div>
            </div>

            {/* Tab Content with Enhanced Backgrounds */}
            <div className={`p-8 max-h-[70vh] overflow-y-auto bg-gradient-to-br ${tabs[currentTab]?.gradient || 'from-gray-50 to-blue-50'}`}>
              <div className="mb-6 text-center">
                <div className="inline-flex items-center space-x-2 bg-white/70 backdrop-blur-sm rounded-full px-4 py-2 border border-gray-200/50">
                  <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
                  <span className="text-xs text-gray-600 font-medium">
                    Generated: {new Date(insights.data.generated_at).toLocaleString()}
                  </span>
                </div>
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