import React, { useState, useEffect, useCallback } from 'react';
import { 
  ChartBarIcon, 
  PresentationChartLineIcon,
  UserGroupIcon,
  SparklesIcon,
  ExclamationTriangleIcon,
  BuildingOfficeIcon,
  CurrencyDollarIcon,
  LightBulbIcon,
  ChartPieIcon,
  XMarkIcon,
  ArrowPathIcon,
  PlusCircleIcon,
  DocumentTextIcon,
  CheckCircleIcon,
  InformationCircleIcon,
  ArrowTrendingUpIcon,
  BoltIcon,
  BeakerIcon,
  ClockIcon,
  ArrowDownTrayIcon
} from '@heroicons/react/24/outline';
import { insightsService, DynamicInsightsResponse } from '../services/insights';
import { aiIntelligenceService, AIAnalysisResponse } from '../services/aiIntelligence';
import { connectionService } from '../services/connections';
import { queryCache } from '../services/queryCache';
import CircularProgressChart from './charts/CircularProgressChart';
import DonutChart from './charts/DonutChart';
import BarChart from './charts/BarChart';
import MetricCard from './charts/MetricCard';
import SaveToDashboardModal from './SaveToDashboardModal';
import { IntelligentChartRenderer } from './charts/IntelligentChartRenderer';
import EnhancedAIButton from './EnhancedAIButton';
import { useTheme } from '@/contexts/ThemeContext';
import { useLanguage } from '@/contexts/LanguageContext';
import { cn } from '@/lib/utils';
import { toast } from 'sonner';

interface DynamicInsightsDashboardProps {
  isOpen: boolean;
  onClose: () => void;
  userQuery?: string;
  cachedData?: any[];
  queryId?: string;
  insightsData?: any;  // For when called from DashboardGrid
  visualizationData?: any;  // Visualization data from intelligent chart system
  isFromDashboard?: boolean;  // Hide save button when opened from dashboard
  connectionId?: string;  // Connection ID for data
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
  userQuery,
  cachedData,
  queryId,
  insightsData,
  visualizationData,
  isFromDashboard = false,
  connectionId
}) => {
  const { theme: resolvedTheme } = useTheme();
  const { t } = useLanguage();
  const [currentTab, setCurrentTab] = useState(0);
  const [isLoading, setIsLoading] = useState(true);
  const [insights, setInsights] = useState<DynamicInsightsResponse | null>(null);
  const [aiAnalysis, setAiAnalysis] = useState<AIAnalysisResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [animationPhase, setAnimationPhase] = useState(0);
  const [showSaveModal, setShowSaveModal] = useState(false);
  const [analysisDepth, setAnalysisDepth] = useState<'quick' | 'standard' | 'deep'>('standard');
  const [loadingProgress, setLoadingProgress] = useState(0);
  const [showAIAnalysis, setShowAIAnalysis] = useState(false);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);

  // Dynamically generate tabs based on available data
  const generateDynamicTabs = (): TabData[] => {
    const dynamicTabs: TabData[] = [];
    
    // If we have visualization data, show simplified tabs
    if (visualizationData && cachedData) {
      return [
        {
          id: 'visualization',
          name: t('dynamicInsights.intelligentAnalysis'),
          icon: <SparklesIcon className="w-5 h-5" />,
          color: 'from-purple-500 to-pink-600',
          gradient: 'from-purple-50 via-pink-50 to-rose-50'
        }
      ];
    }
    
    if (insights?.data) {
      // Dynamically detect and create tabs based on actual data
      const dataKeys = Object.keys(insights.data);
      
      dataKeys.forEach((key) => {
        // TypeScript fix: use type assertion to index insights.data
        if (!(insights.data as Record<string, unknown>)[key] || typeof (insights.data as Record<string, unknown>)[key] !== 'object' || Array.isArray((insights.data as Record<string, unknown>)[key])) return;

        // Map data types to user-friendly names and icons
        let tabConfig = null;
        
        if (key.toLowerCase().includes('department') || key.toLowerCase().includes('org')) {
          tabConfig = {
            id: key,
            name: t('dynamicInsights.organizations'),
            icon: <BuildingOfficeIcon className="w-5 h-5" />,
            color: 'from-blue-500 to-indigo-600',
            gradient: 'from-blue-50 via-indigo-50 to-purple-50'
          };
        } else if (key.toLowerCase().includes('customer') || key.toLowerCase().includes('person') || key.toLowerCase().includes('user')) {
          tabConfig = {
            id: key,
            name: t('dynamicInsights.entities'),
            icon: <UserGroupIcon className="w-5 h-5" />,
            color: 'from-green-500 to-emerald-600',
            gradient: 'from-green-50 via-emerald-50 to-teal-50'
          };
        } else if (key.toLowerCase().includes('sale') || key.toLowerCase().includes('product') || key.toLowerCase().includes('transaction')) {
          tabConfig = {
            id: key,
            name: t('dynamicInsights.transactions'),
            icon: <CurrencyDollarIcon className="w-5 h-5" />,
            color: 'from-purple-500 to-pink-600',
            gradient: 'from-purple-50 via-pink-50 to-rose-50'
          };
        } else if (key === 'key_metrics' || key === 'recommendations' || key === 'summary') {
          // Skip these as they'll be in AI Insights
        } else if (key === 'charts') {
          // Skip charts as they're embedded in other tabs
        } else {
          // Generic tab for unknown data types
          tabConfig = {
            id: key,
            name: key.charAt(0).toUpperCase() + key.slice(1),
            icon: <ChartBarIcon className="w-5 h-5" />,
            color: 'from-gray-500 to-gray-600',
            gradient: 'from-gray-50 via-gray-100 to-gray-50'
          };
        }
        
        if (tabConfig && !dynamicTabs.find(t => t.id === tabConfig.id)) {
          dynamicTabs.push(tabConfig);
        }
      });
      
      // Always add AI Insights if we have recommendations or metrics
      if (insights.data.key_metrics || insights.data.recommendations) {
        dynamicTabs.push({
          id: 'insights',
          name: 'AI Analysis',
          icon: <LightBulbIcon className="w-5 h-5" />,
          color: 'from-orange-500 to-red-600',
          gradient: 'from-orange-50 via-red-50 to-pink-50'
        });
      }
    }
    
    // Fallback if no tabs were created
    if (dynamicTabs.length === 0) {
      dynamicTabs.push({
        id: 'overview',
        name: 'Data Overview',
        icon: <ChartBarIcon className="w-5 h-5" />,
        color: 'from-indigo-500 to-purple-600',
        gradient: 'from-indigo-50 via-purple-50 to-pink-50'
      });
    }
    
    return dynamicTabs;
  };
  
  const tabs = generateDynamicTabs();

  // Keyboard accessibility
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (isOpen) {
        if (e.key === 'Escape') {
          onClose();
        }
        // Ctrl+I for intelligent analysis
        if (e.ctrlKey && e.key === 'i') {
          e.preventDefault();
          handleAIAnalysis();
        }
        // Tab navigation
        if (e.key === 'Tab' && !e.shiftKey && currentTab < tabs.length - 1) {
          setCurrentTab(currentTab + 1);
        }
        if (e.key === 'Tab' && e.shiftKey && currentTab > 0) {
          setCurrentTab(currentTab - 1);
        }
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isOpen, currentTab, tabs.length]);

  // Load dynamic insights when modal opens
  useEffect(() => {
    if (isOpen) {
      console.log('DynamicInsightsDashboard opened with:', {
        visualizationData,
        cachedData,
        insightsData,
        queryId,
        userQuery
      });
      
      // Skip loading if we already have visualization data
      if (visualizationData && cachedData) {
        console.log('Using existing visualization data');
        setIsLoading(false);
        setError(null);
      } else if (insightsData) {
        console.log('Using provided insights data');
        // Format the insights data if needed
        const formattedInsights: DynamicInsightsResponse = {
          success: true,
          message: 'Insights loaded successfully',
          data: {
            title: insightsData.title || 'Data Analysis',
            summary: insightsData.summary || '',
            key_metrics: insightsData.key_metrics || insightsData.keyMetrics || [],
            departments: insightsData.departments || {} as any,
            customers: insightsData.customers || {} as any,
            sales: insightsData.sales || {} as any,
            charts: insightsData.charts || [],
            recommendations: insightsData.recommendations || [],
            generated_at: insightsData.generated_at || new Date().toISOString()
          }
        };
        setInsights(formattedInsights);
        setIsLoading(false);
        setError(null);
      } else {
        console.log('Loading dynamic insights from scratch');
        loadDynamicInsights();
      }
    }
  }, [isOpen, userQuery, visualizationData, insightsData]);

  // Animation phases for loading
  useEffect(() => {
    if (isLoading) {
      const interval = setInterval(() => {
        setAnimationPhase(prev => (prev + 1) % 4);
      }, 800);
      return () => clearInterval(interval);
    }
  }, [isLoading]);

  // AI Intelligence Analysis Handler
  const handleAIAnalysis = useCallback(async () => {
    try {
      setShowAIAnalysis(true);
      setIsLoading(true);
      setError(null);
      setLoadingProgress(0);
      
      // Simulate progress updates
      const progressInterval = setInterval(() => {
        setLoadingProgress(prev => {
          if (prev >= 90) {
            clearInterval(progressInterval);
            return prev;
          }
          return prev + Math.random() * 20;
        });
      }, 500);
      
      // Get data for analysis
      const analysisData = cachedData || insights?.data || [];
      
      if (!analysisData || (Array.isArray(analysisData) && analysisData.length === 0)) {
        throw new Error('No data available for AI analysis');
      }
      
      // Perform AI analysis
      const analysis = await aiIntelligenceService.performIntelligentAnalysis({
        data: Array.isArray(analysisData) ? analysisData : [analysisData],
        query: userQuery,
        connectionId: connectionId,
        analysisType: 'prescriptive',
        depth: analysisDepth
      });
      
      clearInterval(progressInterval);
      setLoadingProgress(100);
      setAiAnalysis(analysis);
      setIsLoading(false);
      
      // Show success message
      setSuccessMessage(t('dynamicInsights.analysisComplete'));
      toast.success(t('dynamicInsights.aiAnalysisSuccess'), {
        duration: 4000,
        description: 'AI analysis completed with insights and recommendations'
      });
      
      // Clear success message after delay
      setTimeout(() => setSuccessMessage(null), 5000);
      
    } catch (error: any) {
      console.error('AI analysis failed:', error);
      setError(error.message || 'AI analysis failed');
      setIsLoading(false);
      setLoadingProgress(0);
      
      toast.error(t('dynamicInsights.aiAnalysisFailed'), {
        duration: 4000
      });
    }
  }, [cachedData, insights, userQuery, connectionId, analysisDepth, t]);

  const loadDynamicInsights = async () => {
    try {
      setIsLoading(true);
      setError(null);
      setLoadingProgress(0);
      
      // Progress tracking
      const progressInterval = setInterval(() => {
        setLoadingProgress(prev => {
          if (prev >= 80) {
            clearInterval(progressInterval);
            return prev;
          }
          return prev + 10;
        });
      }, 300);
      
      // If insights data is already provided (from DashboardGrid), use it directly
      if (insightsData) {
        console.log('📊 Using provided insights data directly');
        
        // Format the insights data if needed
        const formattedInsights: DynamicInsightsResponse = {
          success: true,
          message: 'Insights loaded successfully',
          data: {
            title: insightsData.title || 'Data Analysis',
            summary: insightsData.summary || '',
            key_metrics: insightsData.key_metrics || insightsData.keyMetrics || [],
            departments: insightsData.departments || {} as any,
            customers: insightsData.customers || {} as any,
            sales: insightsData.sales || {} as any,
            charts: insightsData.charts || [],
            recommendations: insightsData.recommendations || [],
            generated_at: insightsData.generated_at || new Date().toISOString()
          }
        };
        
        setInsights(formattedInsights);
        setIsLoading(false);
        return;
      }
      
      // First, try to use cached data if available
      if (cachedData && cachedData.length > 0) {
        console.log('🚀 Using cached data for dashboard instead of re-querying!');
        
        // Generate insights directly from cached data
        const connections = await connectionService.getConnections();
        const activeConnection = connections.find(conn => conn.is_active);
        
        if (activeConnection) {
          // Pass cached data as base_data to avoid re-querying
          const fetchedInsights = await insightsService.getDynamicInsights(activeConnection.id, {
            query: userQuery || 'Analyze this data',
            data: cachedData
          });
          
          setInsights(fetchedInsights);
          setIsLoading(false);
          return;
        }
      }
      
      // Try to get cached data by queryId
      if (queryId) {
        const cached = queryCache.getCachedDataForInsights(queryId);
        if (cached) {
          console.log('🗄️ Using cached data by queryId for dashboard');
          
          const connections = await connectionService.getConnections();
          const activeConnection = connections.find(conn => conn.is_active);
          
          if (activeConnection) {
            const fetchedInsights = await insightsService.getDynamicInsights(activeConnection.id, {
              query: cached.query,
              data: cached.data
            });
            
            setInsights(fetchedInsights);
            setIsLoading(false);
            return;
          }
        }
      }
      
      // Fallback: Get first active connection and fetch fresh data
      console.log('🔄 No cached data available, fetching fresh insights from database');
      
      const connections = await connectionService.getConnections();
      const activeConnection = connections.find(conn => conn.is_active);
      
      if (!activeConnection) {
        throw new Error('No active database connection found. Please connect a database first.');
      }
      
      // Fetch dynamic insights (this will query the database)
      const fetchedInsights = await insightsService.getDynamicInsightsFromQuery(
        activeConnection.id, 
        userQuery || 'Analyze the data and provide insights'
      );
      
      setInsights(fetchedInsights);
      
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
          <div className={cn(
            "backdrop-blur-xl rounded-2xl p-8 shadow-xl",
            resolvedTheme === 'cosmic' 
              ? "bg-gray-900/70 border border-cyan-500/20" 
              : resolvedTheme === 'dark' 
              ? "bg-gray-800 border border-gray-700" 
              : "bg-white/90 border border-gray-200/50"
          )}>
            <h4 className={cn(
              "text-xl font-bold mb-6 flex items-center",
              resolvedTheme === 'cosmic' ? "cosmic-text" : resolvedTheme === 'dark' ? "text-white" : "text-gray-900"
            )}>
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
          <div className={cn(
            "backdrop-blur-xl rounded-2xl p-8 shadow-xl",
            resolvedTheme === 'cosmic' 
              ? "bg-gray-900/70 border border-cyan-500/20" 
              : resolvedTheme === 'dark' 
              ? "bg-gray-800 border border-gray-700" 
              : "bg-white/90 border border-gray-200/50"
          )}>
            <h4 className={cn(
              "text-xl font-bold mb-6 flex items-center",
              resolvedTheme === 'cosmic' ? "cosmic-text" : resolvedTheme === 'dark' ? "text-white" : "text-gray-900"
            )}>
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
              <div key={index} className={cn(
                "backdrop-blur-sm rounded-xl p-4",
                resolvedTheme === 'cosmic' 
                  ? "bg-gray-800/50 border border-cyan-500/20" 
                  : resolvedTheme === 'dark' 
                  ? "bg-gray-700 border border-gray-600" 
                  : "bg-white/70 border border-blue-200/30"
              )}>
                <p className={cn(
                  "text-sm leading-relaxed",
                  resolvedTheme === 'cosmic' ? "text-cyan-100" : resolvedTheme === 'dark' ? "text-gray-200" : "text-gray-800"
                )}>{insight}</p>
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
                data={personTypes.map((type: any) => ({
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
              {personTypes.slice(0, 6).map((type: any, index: number) => (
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
    // Ensure metrics object exists with default values
    if (!salesData.metrics) {
      salesData.metrics = {
        total_products: 0,
        avg_list_price: 0,
        avg_cost: 0,
        profit_margin: 0
      };
    }
    const productChart = insights.data.charts.find(chart => chart.id === 'product-pricing');
    
    return (
      <div className="space-y-8">
        {/* Sales KPIs with enhanced visuals */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <MetricCard
            title="Total Products"
            value={salesData.metrics?.total_products || 0}
            icon={<ChartBarIcon className="w-6 h-6" />}
            color="from-blue-500 to-indigo-600"
            description="Products in catalog"
            animated={true}
          />
          <MetricCard
            title="Avg List Price"
            value={`$${(salesData.metrics?.avg_list_price || 0).toLocaleString()}`}
            icon={<CurrencyDollarIcon className="w-6 h-6" />}
            color="from-green-500 to-emerald-600"
            description="Average product price"
            animated={true}
          />
          <CircularProgressChart
            title="Profit Margin"
            percentage={salesData.metrics?.profit_margin || 0}
            label="Margin"
            color="from-purple-500 to-pink-600"
            size={100}
            showPercentage={true}
          />
          <MetricCard
            title="Total Value"
            value={`$${(salesData.total_revenue || 0).toLocaleString()}`}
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
                centerValue={(salesData.metrics?.total_products || 0).toString()}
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

  // Dynamic tab renderer that works with any data structure
  const renderDynamicTab = () => {
    // Show AI analysis results if available
    if (showAIAnalysis && aiAnalysis) {
      return renderAIAnalysisResults();
    }
    
    // If we have visualization data, use the intelligent visualization renderer
    if (visualizationData && cachedData) {
      return renderIntelligentVisualization();
    }
    
    // Otherwise fall back to the old rendering logic
    if (!insights?.data || !tabs[currentTab]) {
      // Show a message if no data is available
      return (
        <div className="flex flex-col items-center justify-center py-16">
          <InformationCircleIcon className="w-16 h-16 text-gray-400 mb-4" />
          <p className={cn(
            "text-lg font-medium mb-2",
            resolvedTheme === 'cosmic' ? "text-cyan-200" : resolvedTheme === 'dark' ? "text-gray-300" : "text-gray-600"
          )}>
            {t('dynamicInsights.noDataAvailable')}
          </p>
          <p className={cn(
            "text-sm",
            resolvedTheme === 'cosmic' ? "text-cyan-300" : resolvedTheme === 'dark' ? "text-gray-400" : "text-gray-500"
          )}>
            {t('dynamicInsights.tryRefreshing')}
          </p>
        </div>
      );
    }
    
    const currentTabId = tabs[currentTab].id;
    
    // Handle special tabs
    if (currentTabId === 'insights') {
      return renderInsightsTab();
    }
    
    // For data tabs, render dynamically based on the data structure
    const tabData = (insights.data as any)[currentTabId];
    if (!tabData) return <div>No data available for this section</div>;
    
    return (
      <div className="space-y-8">
        {/* Dynamic KPIs */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          {renderDynamicKPIs(tabData)}
        </div>
        
        {/* Dynamic Charts */}
        {renderDynamicCharts(tabData, currentTabId)}
        
        {/* Dynamic Insights */}
        {renderDynamicInsights(tabData)}
      </div>
    );
  };
  
  // Render dynamic KPIs based on data structure
  const renderDynamicKPIs = (data: any) => {
    const kpis = [];
    
    // Extract numeric values for KPIs
    if (data.total_departments !== undefined) {
      kpis.push({
        title: 'Total Units',
        value: data.total_departments,
        icon: <BuildingOfficeIcon className="w-6 h-6" />,
        color: 'from-blue-500 to-indigo-600'
      });
    }
    
    if (data.total_employees !== undefined) {
      kpis.push({
        title: 'Total Count',
        value: data.total_employees,
        icon: <UserGroupIcon className="w-6 h-6" />,
        color: 'from-green-500 to-emerald-600'
      });
    }
    
    if (data.total_customers !== undefined) {
      kpis.push({
        title: 'Total Entities',
        value: data.total_customers,
        icon: <UserGroupIcon className="w-6 h-6" />,
        color: 'from-purple-500 to-pink-600'
      });
    }
    
    if (data.total_revenue !== undefined) {
      kpis.push({
        title: 'Total Value',
        value: `$${data.total_revenue.toLocaleString()}`,
        icon: <CurrencyDollarIcon className="w-6 h-6" />,
        color: 'from-orange-500 to-red-600'
      });
    }
    
    // Add metrics if available
    if (data.metrics) {
      Object.entries(data.metrics).slice(0, 4).forEach(([key, value]: [string, any]) => {
        if (typeof value === 'number') {
          kpis.push({
            title: key.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase()),
            value: typeof value === 'number' && key.includes('price') ? `$${value.toLocaleString()}` : value.toLocaleString(),
            icon: <ChartBarIcon className="w-6 h-6" />,
            color: 'from-indigo-500 to-purple-600'
          });
        }
      });
    }
    
    return kpis.slice(0, 4).map((kpi, index) => (
      <MetricCard
        key={index}
        title={kpi.title}
        value={kpi.value}
        icon={kpi.icon}
        color={kpi.color}
        description=""
        animated={true}
      />
    ));
  };
  
  // Render dynamic charts based on data
  const renderDynamicCharts = (data: any, tabId: string) => {
    const charts = [];
    
    // Look for breakdown data for pie/donut charts
    if (data.breakdown && Array.isArray(data.breakdown)) {
      charts.push(
        <div key="breakdown" className="bg-white rounded-xl p-6 shadow-lg">
          <h3 className="text-lg font-semibold mb-4">Distribution Analysis</h3>
          <div className="h-80">
            <DonutChart
              data={data.breakdown.map((item: any) => ({
                name: item.department || item.name || item.category || 'Unknown',
                value: item.employee_count || item.count || item.value || 0,
                percentage: item.employee_percentage || item.percentage || 0
              }))}
              centerText="Distribution"
              centerValue={data.breakdown.length.toString()}
            />
          </div>
        </div>
      );
    }
    
    // Look for top customers/entities
    if (data.top_customers && Array.isArray(data.top_customers)) {
      charts.push(
        <div key="top" className="bg-white rounded-xl p-6 shadow-lg">
          <h3 className="text-lg font-semibold mb-4">Top Entities</h3>
          <div className="space-y-2">
            {data.top_customers.slice(0, 5).map((item: any, index: number) => (
              <div key={index} className="flex justify-between items-center p-2 bg-gray-50 rounded">
                <span>{item.name || 'Unknown'}</span>
                <span className="font-semibold">{item.count || item.value || 0}</span>
              </div>
            ))}
          </div>
        </div>
      );
    }
    
    // Look for trends data
    if (data.monthly_trends && Array.isArray(data.monthly_trends)) {
      charts.push(
        <div key="trends" className="bg-white rounded-xl p-6 shadow-lg">
          <h3 className="text-lg font-semibold mb-4">Trends Analysis</h3>
          <BarChart
            data={data.monthly_trends.map((item: any) => ({
              name: item.period || 'Period',
              value: item.revenue || item.value || 0
            }))}
            maxValue={Math.max(...data.monthly_trends.map((item: any) => item.revenue || item.value || 0))}
            color="from-blue-500 to-cyan-600"
          />
        </div>
      );
    }
    
    // Use any charts from the main charts array that match this tab
    if (insights?.data.charts) {
      const relevantCharts = insights.data.charts.filter((chart: any) => 
        chart.id?.includes(tabId.toLowerCase()) || 
        chart.title?.toLowerCase().includes(tabId.toLowerCase())
      );
      
      relevantCharts.forEach((chart: any) => {
        if (chart.type === 'doughnut' || chart.type === 'pie') {
          charts.push(
            <div key={chart.id} className="bg-white rounded-xl p-6 shadow-lg lg:col-span-2">
              <h3 className="text-lg font-semibold mb-4">{chart.title}</h3>
              <div className="flex justify-center">
                <DonutChart
                  data={chart.data}
                  centerText="DISTRIBUTION"
                  centerValue={chart.data.length.toString()}
                />
              </div>
            </div>
          );
        } else if (chart.type === 'bar') {
          charts.push(
            <div key={chart.id} className="bg-white rounded-xl p-6 shadow-lg">
              <h3 className="text-lg font-semibold mb-4">{chart.title}</h3>
              <BarChart
                data={chart.data}
                maxValue={Math.max(...chart.data.map((item: any) => item.value || 0))}
                color="from-purple-500 to-pink-600"
              />
            </div>
          );
        }
      });
    }
    
    return charts.length > 0 ? (
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {charts}
      </div>
    ) : null;
  };
  
  // Render dynamic insights
  const renderDynamicInsights = (data: any) => {
    if (!data.insights || !Array.isArray(data.insights)) return null;
    
    return (
      <div className="bg-gradient-to-br from-purple-50 to-indigo-50 rounded-xl p-6 shadow-lg border border-purple-200/50">
        <h3 className="text-lg font-semibold mb-4 flex items-center">
          <SparklesIcon className="w-5 h-5 mr-2 text-purple-600" />
          Key Insights
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {data.insights.map((insight: string, index: number) => (
            <div key={index} className="flex items-start bg-white/70 rounded-lg p-3">
              <div className="w-2 h-2 bg-purple-600 rounded-full mt-2 mr-3 flex-shrink-0" />
              <p className="text-gray-700 text-sm">{insight}</p>
            </div>
          ))}
        </div>
      </div>
    );
  };
  
  /**
   * Enhanced intelligent visualization with comprehensive business analysis
   * Features:
   * - Multiple visualization types (bar, pie, line, scatter)
   * - Detailed data table with export to CSV
   * - Business intelligence insights
   * - Summary statistics for numeric columns
   * - Interactive charts with alternatives
   */
  const renderIntelligentVisualization = () => {
    if (!visualizationData || !cachedData) {
      return renderDepartmentsTab(); // Fallback to old rendering
    }

    // Extract column names from data
    const columns = cachedData.length > 0 ? Object.keys(cachedData[0]) : [];
    const numericColumns = columns.filter(col => 
      cachedData.some(row => typeof row[col] === 'number')
    );

    // Calculate business insights
    const calculateBusinessInsights = () => {
      const insights = [];
      
      if (numericColumns.length > 0) {
        numericColumns.forEach(col => {
          const values = cachedData.map(row => parseFloat(row[col]) || 0);
          const sum = values.reduce((a, b) => a + b, 0);
          const avg = sum / values.length;
          const max = Math.max(...values);
          const min = Math.min(...values);
          
          if (max - min > avg * 0.5) {
            insights.push(`High variance detected in ${col.replace(/_/g, ' ')}: ranges from ${min.toFixed(2)} to ${max.toFixed(2)}`);
          }
          
          if (col.toLowerCase().includes('count') || col.toLowerCase().includes('total')) {
            insights.push(`Total ${col.replace(/_/g, ' ')}: ${sum.toLocaleString()}, averaging ${avg.toFixed(1)} per record`);
          }
        });
      }
      
      // Check for categorical patterns
      const categoricalColumns = columns.filter(col => 
        cachedData.some(row => typeof row[col] === 'string')
      );
      
      categoricalColumns.forEach(col => {
        const uniqueValues = [...new Set(cachedData.map(row => row[col]))];
        if (uniqueValues.length < cachedData.length * 0.5) {
          const distribution = {};
          cachedData.forEach(row => {
            distribution[row[col]] = (distribution[row[col]] || 0) + 1;
          });
          const topValue = Object.entries(distribution).sort((a, b) => b[1] - a[1])[0];
          insights.push(`Most common ${col.replace(/_/g, ' ')}: ${topValue[0]} (${((topValue[1] / cachedData.length) * 100).toFixed(1)}% of records)`);
        }
      });
      
      return insights.slice(0, 6);
    };

    const businessInsights = calculateBusinessInsights();

    return (
      <div className="space-y-6">
        {/* Enhanced Header with Stats */}
        <div className={cn(
          "backdrop-blur-xl rounded-2xl p-6 shadow-xl",
          resolvedTheme === 'cosmic' 
            ? "bg-gradient-to-r from-purple-900/70 to-pink-900/70 border border-cyan-500/20" 
            : resolvedTheme === 'dark' 
            ? "bg-gradient-to-r from-gray-800 to-gray-900 border border-gray-700" 
            : "bg-gradient-to-r from-blue-50 to-indigo-50 border border-gray-200/50"
        )}>
          <div className="flex justify-between items-center mb-4">
            <h3 className={cn(
              "text-2xl font-bold flex items-center",
              resolvedTheme === 'cosmic' ? "text-cyan-100" : resolvedTheme === 'dark' ? "text-white" : "text-gray-900"
            )}>
              <SparklesIcon className="w-8 h-8 mr-3 text-purple-500" />
              {t('dynamicInsights.comprehensiveBusinessAnalysis')}
            </h3>
            <div className="flex items-center space-x-4">
              <span className={cn(
                "px-4 py-2 rounded-full text-sm font-medium",
                resolvedTheme === 'cosmic' 
                  ? "bg-cyan-900/50 text-cyan-200 border border-cyan-500/30" 
                  : resolvedTheme === 'dark' 
                  ? "bg-gray-700 text-gray-200" 
                  : "bg-blue-100 text-blue-800"
              )}>
                {cachedData.length} {t('dynamicInsights.recordsAnalyzed')}
              </span>
              <span className={cn(
                "px-4 py-2 rounded-full text-sm font-medium",
                resolvedTheme === 'cosmic' 
                  ? "bg-green-900/50 text-green-200 border border-green-500/30" 
                  : resolvedTheme === 'dark' 
                  ? "bg-green-900/30 text-green-300" 
                  : "bg-green-100 text-green-800"
              )}>
                {columns.length} {t('dynamicInsights.dataDimensions')}
              </span>
            </div>
          </div>
        </div>

        {/* Multiple Visualization Types in Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Primary Visualization */}
          <div className={cn(
            "backdrop-blur-xl rounded-2xl p-6 shadow-xl lg:col-span-2",
            resolvedTheme === 'cosmic' 
              ? "bg-gray-900/70 border border-cyan-500/20" 
              : resolvedTheme === 'dark' 
              ? "bg-gray-800 border border-gray-700" 
              : "bg-white/90 border border-gray-200/50"
          )}>
            <h4 className={cn(
              "text-lg font-semibold mb-4",
              resolvedTheme === 'cosmic' ? "text-cyan-100" : resolvedTheme === 'dark' ? "text-white" : "text-gray-900"
            )}>{t('dynamicInsights.primaryAnalysisView')}</h4>
            <IntelligentChartRenderer
              visualization={visualizationData}
              data={cachedData}
              title={userQuery || t('dashboardTile.dataAnalysis')}
              description={cachedData && cachedData.length > 0 
                ? t('dynamicInsights.interactiveVisualization', { count: cachedData.length })
                : ''
              }
              height={400}
              onChartTypeChange={(newType) => {
                console.log('Chart type changed to:', newType);
              }}
            />
          </div>

          {/* Alternative Visualizations */}
          {visualizationData?.alternatives && visualizationData.alternatives.length > 0 && (
            <>
              {visualizationData.alternatives.slice(0, 2).map((altViz: any, index: number) => (
                <div key={index} className={cn(
                  "backdrop-blur-xl rounded-2xl p-6 shadow-xl",
                  resolvedTheme === 'cosmic' 
                    ? "bg-gray-900/70 border border-cyan-500/20" 
                    : resolvedTheme === 'dark' 
                    ? "bg-gray-800 border border-gray-700" 
                    : "bg-white/90 border border-gray-200/50"
                )}>
                  <h4 className={cn(
                    "text-lg font-semibold mb-4",
                    resolvedTheme === 'cosmic' ? "text-cyan-100" : resolvedTheme === 'dark' ? "text-white" : "text-gray-900"
                  )}>
                    {altViz.type === 'pie' ? t('dynamicInsights.distributionAnalysis') : 
                     altViz.type === 'line' ? t('dynamicInsights.trendAnalysis') :
                     altViz.type === 'scatter' ? t('dynamicInsights.correlationAnalysis') : 
                     t('dynamicInsights.alternativeView')}
                  </h4>
                  <div className="h-64">
                    <IntelligentChartRenderer
                      visualization={{primary: altViz, alternatives: []}}
                      data={cachedData}
                      title=""
                      height={240}
                    />
                  </div>
                </div>
              ))}
            </>
          )}
        </div>

        {/* Detailed Data Table */}
        <div className={cn(
          "backdrop-blur-xl rounded-2xl p-6 shadow-xl",
          resolvedTheme === 'cosmic' 
            ? "bg-gray-900/70 border border-cyan-500/20" 
            : resolvedTheme === 'dark' 
            ? "bg-gray-800 border border-gray-700" 
            : "bg-white/90 border border-gray-200/50"
        )}>
          <div className="flex justify-between items-center mb-4">
            <h4 className={cn(
              "text-xl font-bold flex items-center",
              resolvedTheme === 'cosmic' ? "cosmic-text" : resolvedTheme === 'dark' ? "text-white" : "text-gray-900"
            )}>
              <DocumentTextIcon className="w-6 h-6 mr-3 text-blue-500" />
              {t('dynamicInsights.detailedDataRecords')}
            </h4>
            <button
              onClick={() => {
                const csv = [columns.join(','), ...cachedData.map(row => 
                  columns.map(col => JSON.stringify(row[col] || '')).join(',')
                )].join('\n');
                const blob = new Blob([csv], { type: 'text/csv' });
                const url = URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = 'data-export.csv';
                a.click();
              }}
              className={cn(
                "px-4 py-2 rounded-lg flex items-center space-x-2 transition-all hover:scale-105",
                resolvedTheme === 'cosmic' 
                  ? "bg-cyan-900/50 text-cyan-200 hover:bg-cyan-800/50 border border-cyan-500/30" 
                  : resolvedTheme === 'dark' 
                  ? "bg-gray-700 text-gray-200 hover:bg-gray-600" 
                  : "bg-blue-100 text-blue-800 hover:bg-blue-200"
              )}
            >
              <ArrowPathIcon className="w-4 h-4" />
              <span>{t('dynamicInsights.exportCSV')}</span>
            </button>
          </div>
          
          <div className="overflow-x-auto">
            <table className={cn(
              "w-full text-sm",
              resolvedTheme === 'cosmic' ? "text-cyan-100" : resolvedTheme === 'dark' ? "text-gray-200" : "text-gray-700"
            )}>
              <thead>
                <tr className={cn(
                  "border-b",
                  resolvedTheme === 'cosmic' ? "border-cyan-500/20" : resolvedTheme === 'dark' ? "border-gray-600" : "border-gray-200"
                )}>
                  {columns.map((col, index) => (
                    <th key={index} className="px-4 py-3 text-left font-semibold">
                      {col.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {cachedData.slice(0, 10).map((row, rowIndex) => (
                  <tr key={rowIndex} className={cn(
                    "border-b transition-colors hover:bg-opacity-50",
                    resolvedTheme === 'cosmic' 
                      ? "border-cyan-500/10 hover:bg-cyan-900/20" 
                      : resolvedTheme === 'dark' 
                      ? "border-gray-700 hover:bg-gray-700/50" 
                      : "border-gray-100 hover:bg-blue-50/50"
                  )}>
                    {columns.map((col, colIndex) => (
                      <td key={colIndex} className="px-4 py-3">
                        {typeof row[col] === 'number' 
                          ? row[col].toLocaleString() 
                          : row[col] || '-'}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
            {cachedData && cachedData.length > 10 && (
              <div className={cn(
                "text-center py-4 text-sm",
                resolvedTheme === 'cosmic' ? "text-cyan-300" : resolvedTheme === 'dark' ? "text-gray-400" : "text-gray-600"
              )}>
                {t('dynamicInsights.showingRecords', { shown: 10, total: cachedData.length })}
              </div>
            )}
          </div>
        </div>

        {/* Enhanced Business Insights */}
        <div className={cn(
          "backdrop-blur-xl rounded-2xl p-6 shadow-xl",
          resolvedTheme === 'cosmic' 
            ? "bg-gradient-to-r from-purple-900/70 to-pink-900/70 border border-cyan-500/20" 
            : resolvedTheme === 'dark' 
            ? "bg-gradient-to-r from-gray-800 to-gray-900 border border-gray-700" 
            : "bg-gradient-to-r from-purple-50 to-pink-50 border border-purple-200/50"
        )}>
          <h4 className={cn(
            "text-xl font-bold mb-6 flex items-center",
            resolvedTheme === 'cosmic' ? "cosmic-text" : resolvedTheme === 'dark' ? "text-white" : "text-gray-900"
          )}>
            <LightBulbIcon className="w-6 h-6 mr-3 text-yellow-500" />
            {t('dynamicInsights.businessIntelligenceInsights')}
          </h4>
          
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-6">
            {businessInsights.map((insight, index) => (
              <div key={index} className={cn(
                "backdrop-blur-sm rounded-xl p-4 flex items-start space-x-3",
                resolvedTheme === 'cosmic' 
                  ? "bg-gray-800/50 border border-cyan-500/20" 
                  : resolvedTheme === 'dark' 
                  ? "bg-gray-700/50 border border-gray-600" 
                  : "bg-white/70 border border-purple-200/30"
              )}>
                <div className={`w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 bg-gradient-to-r ${
                  ['from-blue-500 to-blue-600', 'from-green-500 to-green-600', 
                   'from-purple-500 to-purple-600', 'from-orange-500 to-orange-600',
                   'from-pink-500 to-pink-600', 'from-indigo-500 to-indigo-600'][index % 6]
                }`}>
                  <span className="text-white text-xs font-bold">{index + 1}</span>
                </div>
                <p className={cn(
                  "text-sm leading-relaxed",
                  resolvedTheme === 'cosmic' ? "text-cyan-100" : resolvedTheme === 'dark' ? "text-gray-200" : "text-gray-800"
                )}>{insight}</p>
              </div>
            ))}
          </div>

          {/* AI-Generated Insights if available */}
          {visualizationData?.insights && visualizationData.insights.length > 0 && (
            <>
              <h5 className={cn(
                "text-lg font-semibold mb-4 flex items-center",
                resolvedTheme === 'cosmic' ? "text-cyan-200" : resolvedTheme === 'dark' ? "text-gray-200" : "text-gray-800"
              )}>
                <SparklesIcon className="w-5 h-5 mr-2 text-purple-500" />
                {t('dynamicInsights.aiPoweredAnalysisTitle')}
              </h5>
              <div className="grid grid-cols-1 gap-3">
                {visualizationData.insights.slice(0, 4).map((insight: string, index: number) => (
                  <div key={index} className={cn(
                    "backdrop-blur-sm rounded-lg p-3 border-l-4",
                    resolvedTheme === 'cosmic' 
                      ? "bg-gray-800/30 border-cyan-500" 
                      : resolvedTheme === 'dark' 
                      ? "bg-gray-700/30 border-purple-500" 
                      : "bg-white/50 border-purple-500"
                  )}>
                    <p className={cn(
                      "text-sm",
                      resolvedTheme === 'cosmic' ? "text-cyan-100" : resolvedTheme === 'dark' ? "text-gray-200" : "text-gray-700"
                    )}>{insight}</p>
                  </div>
                ))}
              </div>
            </>
          )}
        </div>

        {/* Summary Statistics Grid */}
        {numericColumns.length > 0 && (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {numericColumns.slice(0, 4).map((col, index) => {
              const values = cachedData.map(row => parseFloat(row[col]) || 0);
              const sum = values.reduce((a, b) => a + b, 0);
              const avg = sum / values.length;
              const max = Math.max(...values);
              const min = Math.min(...values);
              
              return (
                <MetricCard
                  key={index}
                  title={col.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}
                  value={avg.toFixed(1)}
                  description={`Min: ${min.toFixed(1)} | Max: ${max.toFixed(1)}`}
                  icon={<ChartBarIcon className="w-6 h-6" />}
                  color={`from-${['blue', 'green', 'purple', 'orange'][index % 4]}-500 to-${['blue', 'green', 'purple', 'orange'][index % 4]}-600`}
                  animated={true}
                />
              );
            })}
          </div>
        )}
      </div>
    );
  };

  // Render AI Analysis Results
  const renderAIAnalysisResults = () => {
    if (!aiAnalysis) return null;
    
    return (
      <div className="space-y-6">
        {/* Summary Card */}
        <div className={cn(
          "backdrop-blur-xl rounded-2xl p-6 shadow-xl",
          resolvedTheme === 'cosmic' 
            ? "bg-gradient-to-r from-purple-900/70 to-pink-900/70 border border-cyan-500/20" 
            : resolvedTheme === 'dark' 
            ? "bg-gradient-to-r from-gray-800 to-gray-900 border border-gray-700" 
            : "bg-gradient-to-r from-blue-50 to-indigo-50 border border-gray-200/50"
        )}>
          <div className="flex items-start space-x-4">
            <BeakerIcon className="w-8 h-8 text-purple-500 flex-shrink-0" />
            <div>
              <h3 className={cn(
                "text-xl font-bold mb-2",
                resolvedTheme === 'cosmic' ? "text-cyan-100" : resolvedTheme === 'dark' ? "text-white" : "text-gray-900"
              )}>
                {t('dynamicInsights.comprehensiveAnalysisTitle')}
              </h3>
              <p className={cn(
                "text-sm mb-4",
                resolvedTheme === 'cosmic' ? "text-cyan-200" : resolvedTheme === 'dark' ? "text-gray-300" : "text-gray-700"
              )}>
                {(() => {
                  // Parse the overview to extract numbers for translation
                  const match = aiAnalysis.summary.overview.match(/Analyzed (\d+) records across (\d+) dimensions with (\d+) quantitative metrics/);
                  if (match) {
                    return t('dynamicInsights.analysisOverview', {
                      records: match[1],
                      dimensions: match[2],
                      metrics: match[3]
                    });
                  }
                  return aiAnalysis.summary.overview;
                })()}
              </p>
              <div className="flex items-center space-x-4">
                <div className="flex items-center space-x-2">
                  <CheckCircleIcon className="w-5 h-5 text-green-500" />
                  <span className={cn(
                    "text-sm",
                    resolvedTheme === 'cosmic' ? "text-cyan-200" : resolvedTheme === 'dark' ? "text-gray-300" : "text-gray-600"
                  )}>
                    {t('dynamicInsights.dataQuality')}: {aiAnalysis.summary.dataQuality}%
                  </span>
                </div>
                <div className="flex items-center space-x-2">
                  <BoltIcon className="w-5 h-5 text-yellow-500" />
                  <span className={cn(
                    "text-sm",
                    resolvedTheme === 'cosmic' ? "text-cyan-200" : resolvedTheme === 'dark' ? "text-gray-300" : "text-gray-600"
                  )}>
                    {t('dynamicInsights.confidence')}: {aiAnalysis.summary.confidence}%
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
        
        {/* Key Findings */}
        {aiAnalysis.summary.keyFindings.length > 0 && (
          <div className={cn(
            "backdrop-blur-xl rounded-2xl p-6 shadow-xl",
            resolvedTheme === 'cosmic' 
              ? "bg-gray-900/70 border border-cyan-500/20" 
              : resolvedTheme === 'dark' 
              ? "bg-gray-800 border border-gray-700" 
              : "bg-white/90 border border-gray-200/50"
          )}>
            <h4 className={cn(
              "text-lg font-bold mb-4 flex items-center",
              resolvedTheme === 'cosmic' ? "text-cyan-100" : resolvedTheme === 'dark' ? "text-white" : "text-gray-900"
            )}>
              <LightBulbIcon className="w-6 h-6 mr-2 text-yellow-500" />
              {t('dynamicInsights.keyFindings')}
            </h4>
            <div className="space-y-2">
              {aiAnalysis.summary.keyFindings.map((finding, index) => (
                <div key={index} className={cn(
                  "flex items-start space-x-3 p-3 rounded-lg",
                  resolvedTheme === 'cosmic' 
                    ? "bg-cyan-900/30 border border-cyan-500/20" 
                    : resolvedTheme === 'dark' 
                    ? "bg-gray-700/50" 
                    : "bg-blue-50 border border-blue-200"
                )}>
                  <span className="text-purple-500 font-bold">{index + 1}.</span>
                  <p className={cn(
                    "text-sm",
                    resolvedTheme === 'cosmic' ? "text-cyan-100" : resolvedTheme === 'dark' ? "text-gray-200" : "text-gray-700"
                  )}>
                    {finding}
                  </p>
                </div>
              ))}
            </div>
          </div>
        )}
        
        {/* AI Insights */}
        {aiAnalysis.insights.length > 0 && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {aiAnalysis.insights.slice(0, 6).map((insight, index) => (
              <div key={index} className={cn(
                "backdrop-blur-xl rounded-xl p-4 shadow-lg",
                resolvedTheme === 'cosmic' 
                  ? "bg-gray-900/70 border border-cyan-500/20" 
                  : resolvedTheme === 'dark' 
                  ? "bg-gray-800 border border-gray-700" 
                  : "bg-white border border-gray-200"
              )}>
                <div className="flex items-start justify-between mb-2">
                  <h5 className={cn(
                    "font-semibold text-sm",
                    resolvedTheme === 'cosmic' ? "text-cyan-100" : resolvedTheme === 'dark' ? "text-white" : "text-gray-900"
                  )}>
                    {insight.title}
                  </h5>
                  <span className={cn(
                    "px-2 py-1 rounded-full text-xs font-medium",
                    insight.impact === 'high' 
                      ? "bg-red-100 text-red-700" 
                      : insight.impact === 'medium' 
                      ? "bg-yellow-100 text-yellow-700" 
                      : "bg-green-100 text-green-700"
                  )}>
                    {insight.impact}
                  </span>
                </div>
                <p className={cn(
                  "text-xs mb-3",
                  resolvedTheme === 'cosmic' ? "text-cyan-200" : resolvedTheme === 'dark' ? "text-gray-300" : "text-gray-600"
                )}>
                  {insight.description}
                </p>
                {insight.suggestedAction && (
                  <div className={cn(
                    "pt-3 border-t",
                    resolvedTheme === 'cosmic' ? "border-cyan-500/20" : resolvedTheme === 'dark' ? "border-gray-700" : "border-gray-200"
                  )}>
                    <p className={cn(
                      "text-xs font-medium",
                      resolvedTheme === 'cosmic' ? "text-purple-300" : resolvedTheme === 'dark' ? "text-purple-400" : "text-purple-600"
                    )}>
                      💡 {insight.suggestedAction}
                    </p>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
        
        {/* Recommendations */}
        {aiAnalysis.recommendations.length > 0 && (
          <div className={cn(
            "backdrop-blur-xl rounded-2xl p-6 shadow-xl",
            resolvedTheme === 'cosmic' 
              ? "bg-gradient-to-r from-purple-900/70 to-pink-900/70 border border-cyan-500/20" 
              : resolvedTheme === 'dark' 
              ? "bg-gradient-to-r from-gray-800 to-gray-900 border border-gray-700" 
              : "bg-gradient-to-r from-orange-50 to-red-50 border border-orange-200"
          )}>
            <h4 className={cn(
              "text-xl font-bold mb-6 flex items-center",
              resolvedTheme === 'cosmic' ? "text-cyan-100" : resolvedTheme === 'dark' ? "text-white" : "text-gray-900"
            )}>
              <SparklesIcon className="w-6 h-6 mr-3 text-orange-500" />
              {t('dynamicInsights.aiRecommendations')}
            </h4>
            <div className="space-y-4">
              {aiAnalysis.recommendations.slice(0, 3).map((rec, index) => (
                <div key={rec.id} className={cn(
                  "backdrop-blur-sm rounded-xl p-4",
                  resolvedTheme === 'cosmic' 
                    ? "bg-gray-800/50 border border-cyan-500/20" 
                    : resolvedTheme === 'dark' 
                    ? "bg-gray-700/50 border border-gray-600" 
                    : "bg-white/70 border border-orange-200"
                )}>
                  <div className="flex items-start space-x-3">
                    <div className={cn(
                      "w-8 h-8 rounded-full flex items-center justify-center text-white font-bold flex-shrink-0",
                      rec.priority === 'critical' ? "bg-red-500" :
                      rec.priority === 'high' ? "bg-orange-500" :
                      rec.priority === 'medium' ? "bg-yellow-500" : "bg-green-500"
                    )}>
                      {index + 1}
                    </div>
                    <div className="flex-1">
                      <h5 className={cn(
                        "font-semibold mb-1",
                        resolvedTheme === 'cosmic' ? "text-cyan-100" : resolvedTheme === 'dark' ? "text-white" : "text-gray-900"
                      )}>
                        {rec.title}
                      </h5>
                      <p className={cn(
                        "text-sm mb-2",
                        resolvedTheme === 'cosmic' ? "text-cyan-200" : resolvedTheme === 'dark' ? "text-gray-300" : "text-gray-700"
                      )}>
                        {rec.description}
                      </p>
                      <div className="flex items-center space-x-4 text-xs">
                        <span className={cn(
                          "flex items-center",
                          resolvedTheme === 'cosmic' ? "text-cyan-300" : resolvedTheme === 'dark' ? "text-gray-400" : "text-gray-600"
                        )}>
                          <ArrowTrendingUpIcon className="w-4 h-4 mr-1" />
                          {rec.expectedImpact}
                        </span>
                        <span className={cn(
                          "flex items-center",
                          resolvedTheme === 'cosmic' ? "text-cyan-300" : resolvedTheme === 'dark' ? "text-gray-400" : "text-gray-600"
                        )}>
                          <ClockIcon className="w-4 h-4 mr-1" />
                          {rec.timeline}
                        </span>
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
        
        {/* Export Button */}
        <div className="flex justify-center pt-4">
          <button
            onClick={() => {
              const dataStr = JSON.stringify(aiAnalysis, null, 2);
              const blob = new Blob([dataStr], { type: 'application/json' });
              const url = URL.createObjectURL(blob);
              const a = document.createElement('a');
              a.href = url;
              a.download = 'ai-analysis-results.json';
              a.click();
            }}
            className={cn(
              "flex items-center space-x-2 px-6 py-3 rounded-xl font-medium transition-all",
              "shadow-lg hover:shadow-xl transform hover:scale-105",
              resolvedTheme === 'cosmic'
                ? "bg-cyan-600 text-white hover:bg-cyan-500"
                : resolvedTheme === 'dark'
                ? "bg-gray-700 text-white hover:bg-gray-600"
                : "bg-blue-600 text-white hover:bg-blue-700"
            )}
          >
            <ArrowDownTrayIcon className="w-5 h-5" />
            <span>{t('dynamicInsights.exportAnalysis')}</span>
          </button>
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
    <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center p-2 sm:p-4 z-50">
      {/* Success Notification */}
      {successMessage && (
        <div className={cn(
          "fixed top-4 right-4 z-60 flex items-center space-x-3 px-6 py-4 rounded-xl shadow-2xl animate-slideInRight",
          resolvedTheme === 'cosmic'
            ? "bg-gradient-to-r from-green-900/90 to-emerald-900/90 border border-green-500/30"
            : resolvedTheme === 'dark'
            ? "bg-green-900/90 border border-green-700"
            : "bg-green-50 border border-green-200"
        )}>
          <CheckCircleIcon className={cn(
            "w-6 h-6",
            resolvedTheme === 'cosmic' ? "text-green-300" : resolvedTheme === 'dark' ? "text-green-400" : "text-green-600"
          )} />
          <span className={cn(
            "font-medium",
            resolvedTheme === 'cosmic' ? "text-green-100" : resolvedTheme === 'dark' ? "text-green-200" : "text-green-800"
          )}>
            {successMessage}
          </span>
        </div>
      )}
      
      <div className={cn(
        "backdrop-blur-xl rounded-xl sm:rounded-3xl shadow-2xl w-full max-w-full sm:max-w-[90vw] xl:max-w-[85vw] 2xl:max-w-[80vw] max-h-[100vh] sm:max-h-[90vh] overflow-hidden",
        resolvedTheme === 'cosmic' 
          ? "bg-gray-900/95 border border-cyan-500/30" 
          : resolvedTheme === 'dark' 
          ? "bg-gray-900/95 border border-gray-700" 
          : "bg-white/95 border border-white/20",
        "transition-all duration-300 ease-out transform",
        isOpen ? "scale-100 opacity-100" : "scale-95 opacity-0"
      )}>
        {/* Enhanced Header with Gradient */}
        <div className={cn(
          "p-8 text-white relative overflow-hidden",
          resolvedTheme === 'cosmic' 
            ? "bg-gradient-to-r from-cyan-900 via-purple-900 to-pink-900" 
            : resolvedTheme === 'dark'
            ? "bg-gradient-to-r from-gray-800 via-gray-900 to-black"
            : "bg-gradient-to-r from-indigo-600 via-purple-600 to-pink-600"
        )}>
          <div className={cn(
            "absolute inset-0 transform -skew-y-1",
            resolvedTheme === 'cosmic' ? "bg-cyan-500/10" : "bg-white/10"
          )}></div>
          <div className={cn(
            "absolute inset-0 animate-pulse",
            resolvedTheme === 'cosmic' 
              ? "bg-gradient-to-r from-cyan-400/20 via-purple-400/20 to-pink-400/20"
              : "bg-gradient-to-r from-blue-400/20 via-purple-400/20 to-pink-400/20"
          )}></div>
          <div className="relative z-10 flex items-center justify-between">
            <div className="flex items-center space-x-6">
              <div className="w-16 h-16 bg-white/20 rounded-2xl flex items-center justify-center backdrop-blur-sm shadow-xl">
                <SparklesIcon className="w-8 h-8 text-white" />
              </div>
              <div>
                <h1 className="text-3xl font-bold mb-2">{t('dynamicInsights.title')}</h1>
                <p className="text-purple-100 opacity-90 text-lg">
                  {isLoading ? t('dynamicInsights.generatingInsights') : 
                   visualizationData ? t('dynamicInsights.subtitle') :
                   t('dynamicInsights.aiPoweredAnalysis')}
                </p>
              </div>
            </div>
            
            <div className="flex items-center space-x-4">
              {/* Enhanced AI Analysis Button - Only show when we have data */}
              {(cachedData || insights || insightsData || visualizationData) && (
                <EnhancedAIButton
                  onClick={handleAIAnalysis}
                  loading={isLoading && showAIAnalysis}
                  disabled={!cachedData && !insights && !insightsData && !visualizationData}
                  dataAvailable={!!(cachedData || insights || insightsData || visualizationData)}
                  analysisReady={!!aiAnalysis}
                />
              )}
              
              {/* Analysis Depth Selector - Only show when AI analysis is active */}
              {showAIAnalysis && aiAnalysis && !isLoading && (
                <div className="flex items-center space-x-2">
                  <label className="text-sm text-white/80">Depth:</label>
                  <select
                    value={analysisDepth}
                    onChange={(e) => {
                      setAnalysisDepth(e.target.value as 'quick' | 'standard' | 'deep');
                      // Re-run analysis with new depth
                      handleAIAnalysis();
                    }}
                    className={cn(
                      "px-3 py-1 rounded-lg text-sm font-medium transition-all",
                      resolvedTheme === 'cosmic'
                        ? "bg-cyan-900/50 text-cyan-200 border border-cyan-500/30"
                        : resolvedTheme === 'dark'
                        ? "bg-gray-700 text-gray-200"
                        : "bg-white/90 text-purple-700"
                    )}
                  >
                    <option value="quick">Quick</option>
                    <option value="standard">Standard</option>
                    <option value="deep">Deep</option>
                  </select>
                </div>
              )}
              
              {!isFromDashboard && (
                <button
                  onClick={() => setShowSaveModal(true)}
                  className={cn(
                    "flex items-center px-4 py-2 rounded-xl transition-all duration-200 shadow-lg hover:shadow-xl font-semibold",
                    resolvedTheme === 'cosmic'
                      ? "bg-cyan-500 text-black hover:bg-cyan-400"
                      : resolvedTheme === 'dark'
                      ? "bg-gray-700 text-white hover:bg-gray-600"
                      : "bg-white text-purple-600 hover:bg-purple-50"
                  )}
                  title={t('dynamicInsights.saveToDashboard')}
                >
                  <PlusCircleIcon className="w-5 h-5 mr-2" />
                  {t('dynamicInsights.saveToDashboard')}
                </button>
              )}
              
              <button
                onClick={loadDynamicInsights}
                className="p-3 bg-white/20 text-white rounded-xl hover:bg-white/30 transition-all duration-200 shadow-lg hover:shadow-xl transform hover:scale-110"
                title={t('dynamicInsights.refreshInsights')}
              >
                <ArrowPathIcon className="w-6 h-6" />
              </button>
              
              <button
                onClick={onClose}
                className="p-3 bg-white/20 text-white rounded-xl hover:bg-white/30 transition-all duration-200 shadow-lg hover:shadow-xl transform hover:scale-110"
                aria-label={t('dynamicInsights.close')}
              >
                <XMarkIcon className="w-6 h-6" />
              </button>
            </div>
          </div>
        </div>

        {/* Enhanced Loading State with Progress */}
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
                {showAIAnalysis ? (
                  <BeakerIcon className="w-6 h-6 text-white animate-pulse" />
                ) : (
                  <SparklesIcon className="w-6 h-6 text-white animate-pulse" />
                )}
              </div>
            </div>
            
            {/* Progress Bar */}
            {loadingProgress > 0 && (
              <div className="max-w-md mx-auto mb-6">
                <div className="h-3 bg-gray-200 rounded-full overflow-hidden">
                  <div 
                    className="h-full bg-gradient-to-r from-purple-500 to-pink-600 transition-all duration-500 ease-out"
                    style={{ width: `${loadingProgress}%` }}
                  />
                </div>
                <p className={cn(
                  "text-sm mt-2",
                  resolvedTheme === 'cosmic' ? "text-cyan-200" : resolvedTheme === 'dark' ? "text-gray-300" : "text-gray-600"
                )}>
                  {loadingProgress.toFixed(0)}% {t('dynamicInsights.complete')}
                </p>
              </div>
            )}
            
            <h3 className={cn(
              "text-2xl font-bold mb-4",
              resolvedTheme === 'cosmic' ? "text-cyan-100" : resolvedTheme === 'dark' ? "text-white" : "text-gray-800"
            )}>{t('dynamicInsights.analyzingRealData')}</h3>
            <p className={cn(
              "text-lg mb-6",
              resolvedTheme === 'cosmic' ? "text-cyan-200" : resolvedTheme === 'dark' ? "text-gray-300" : "text-gray-600"
            )}>{t('dynamicInsights.connectingToDatabase')}</p>
            
            {/* Loading phases */}
            <div className="space-y-3 max-w-md mx-auto">
              {[
                t('dynamicInsights.connectingPhase'),
                t('dynamicInsights.analyzingPhase'),
                t('dynamicInsights.generatingPhase'),
                t('dynamicInsights.creatingPhase')
              ].map((phase, index) => (
                <div key={index} className={cn(
                  "flex items-center space-x-3 p-3 rounded-lg transition-all duration-500",
                  animationPhase >= index 
                    ? resolvedTheme === 'cosmic'
                      ? "bg-cyan-900/50 text-cyan-200"
                      : resolvedTheme === 'dark'
                      ? "bg-purple-900/50 text-purple-200"
                      : "bg-purple-100 text-purple-800"
                    : resolvedTheme === 'cosmic'
                    ? "bg-gray-800/30 text-gray-500"
                    : resolvedTheme === 'dark'
                    ? "bg-gray-800/50 text-gray-500"
                    : "bg-gray-100 text-gray-500"
                )}>
                  <div className={cn(
                    "w-4 h-4 rounded-full",
                    animationPhase >= index 
                      ? resolvedTheme === 'cosmic'
                        ? "bg-cyan-500 animate-pulse"
                        : "bg-purple-500 animate-pulse"
                      : resolvedTheme === 'cosmic' || resolvedTheme === 'dark'
                      ? "bg-gray-600"
                      : "bg-gray-300"
                  )}></div>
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
            <h3 className={cn(
              "text-2xl font-bold mb-4",
              resolvedTheme === 'cosmic' ? "text-cyan-100" : resolvedTheme === 'dark' ? "text-white" : "text-gray-800"
            )}>{t('dynamicInsights.connectionIssue')}</h3>
            <p className={cn(
              "mb-8 text-lg",
              resolvedTheme === 'cosmic' ? "text-cyan-200" : resolvedTheme === 'dark' ? "text-gray-300" : "text-gray-600"
            )}>{error}</p>
            <button
              onClick={loadDynamicInsights}
              className="bg-gradient-to-r from-purple-600 to-pink-600 text-white px-8 py-4 rounded-xl font-semibold hover:from-purple-700 hover:to-pink-700 transition-all duration-200 shadow-lg hover:shadow-xl transform hover:scale-105"
            >
              {t('dynamicInsights.tryAgain')}
            </button>
          </div>
        )}

        {/* No Data State */}
        {!isLoading && !error && !insights && !visualizationData && !cachedData && !insightsData && (
          <div className="p-16 text-center">
            <InformationCircleIcon className="w-20 h-20 text-gray-400 mx-auto mb-6" />
            <h3 className={cn(
              "text-2xl font-bold mb-4",
              resolvedTheme === 'cosmic' ? "text-cyan-100" : resolvedTheme === 'dark' ? "text-white" : "text-gray-800"
            )}>{t('dynamicInsights.noDataAvailable')}</h3>
            <p className={cn(
              "mb-8 text-lg",
              resolvedTheme === 'cosmic' ? "text-cyan-200" : resolvedTheme === 'dark' ? "text-gray-300" : "text-gray-600"
            )}>{t('dynamicInsights.tryRefreshing')}</p>
            <button
              onClick={loadDynamicInsights}
              className="bg-gradient-to-r from-purple-600 to-pink-600 text-white px-8 py-4 rounded-xl font-semibold hover:from-purple-700 hover:to-pink-700 transition-all duration-200 shadow-lg hover:shadow-xl transform hover:scale-105"
            >
              {t('dynamicInsights.tryAgain')}
            </button>
          </div>
        )}
        
        {/* Dashboard Content */}
        {!isLoading && !error && (insights || (visualizationData && cachedData) || insightsData) && (
          <>
            {/* Enhanced Tab Navigation - Only show if more than one tab */}
            {tabs.length > 1 && (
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
            )}

            {/* Tab Content with Enhanced Backgrounds */}
            <div className={cn(
              "p-8 min-h-[60vh] max-h-[75vh] overflow-y-auto",
              resolvedTheme === 'cosmic' 
                ? "bg-gradient-to-br from-gray-900 via-purple-900/20 to-cyan-900/20"
                : resolvedTheme === 'dark'
                ? "bg-gradient-to-br from-gray-900 to-gray-800"
                : `bg-gradient-to-br ${tabs[currentTab]?.gradient || 'from-gray-50 to-blue-50'}`
            )}>
              <div className="mb-6 text-center">
                <div className={cn(
                  "inline-flex items-center space-x-2 backdrop-blur-sm rounded-full px-4 py-2 border",
                  resolvedTheme === 'cosmic' 
                    ? "bg-cyan-900/50 border-cyan-500/30" 
                    : resolvedTheme === 'dark'
                    ? "bg-gray-800/70 border-gray-600"
                    : "bg-white/70 border-gray-200/50"
                )}>
                  <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
                  <span className={cn(
                    "text-xs font-medium",
                    resolvedTheme === 'cosmic' ? "text-cyan-200" : resolvedTheme === 'dark' ? "text-gray-300" : "text-gray-600"
                  )}>
                    {t('dynamicInsights.generated')}: {new Date(insights?.data?.generated_at || visualizationData?.timestamp || Date.now()).toLocaleString()}
                  </span>
                </div>
              </div>
              
              {renderDynamicTab()}
            </div>
          </>
        )}
      </div>
      
      {/* Save to Dashboard Modal */}
      <SaveToDashboardModal
        isOpen={showSaveModal}
        onClose={() => setShowSaveModal(false)}
        insightsData={{
          // Use visualization data if available, otherwise fall back to insights data
          ...(insights?.data || {}),
          visualizationData: visualizationData,
          cachedData: cachedData,
          userQuery: userQuery,
          connectionId: insights?.data?.connectionId
        }}
        queryId={queryId}
        chartType="insights"
      />
    </div>
  );
};

export default DynamicInsightsDashboard;