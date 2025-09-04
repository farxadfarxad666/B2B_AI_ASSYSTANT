import React, { useState, useEffect } from 'react';
import { 
  ChartBarIcon, 
  PresentationChartLineIcon,
  UserGroupIcon,
  ArrowTrendingUpIcon,
  ArrowPathIcon,
  SparklesIcon
} from '@heroicons/react/24/outline';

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
  const [isLoading, setIsLoading] = useState(false);
  const [autoRotate, setAutoRotate] = useState(true);

  // Sample dashboard variants
  const dashboards: DashboardVariant[] = [
    {
      id: 'sales-performance',
      name: 'Sales Performance',
      icon: <ArrowTrendingUpIcon className="w-6 h-6" />,
      description: 'Key sales metrics and revenue trends',
      insights: [
        "Sales revenue is up 23% compared to last quarter, with a strong uptick in customer acquisition.",
        "The top-performing product category is Mountain Bikes, generating $2.4M in revenue.",
        "Customer satisfaction scores have improved by 15% following recent product updates."
      ],
      charts: [
        {
          type: 'bar',
          title: 'Monthly Revenue',
          data: [
            { month: 'Jan', revenue: 450000, orders: 156 },
            { month: 'Feb', revenue: 520000, orders: 178 },
            { month: 'Mar', revenue: 680000, orders: 203 },
            { month: 'Apr', revenue: 750000, orders: 245 }
          ],
          insight: 'Revenue shows consistent 15% month-over-month growth',
          color: 'bg-green-500'
        },
        {
          type: 'pie',
          title: 'Product Category Sales',
          data: [
            { category: 'Mountain Bikes', value: 45, amount: 2400000 },
            { category: 'Road Bikes', value: 30, amount: 1600000 },
            { category: 'Accessories', value: 25, amount: 1300000 }
          ],
          insight: 'Mountain bikes dominate with 45% market share',
          color: 'bg-blue-500'
        },
        {
          type: 'metric',
          title: 'Key Performance Indicators',
          data: [
            { label: 'Total Revenue', value: '$5.3M', change: '+23%', trend: 'up' },
            { label: 'Active Customers', value: '12,450', change: '+18%', trend: 'up' },
            { label: 'Average Order Value', value: '$2,180', change: '+5%', trend: 'up' },
            { label: 'Customer Satisfaction', value: '94%', change: '+15%', trend: 'up' }
          ],
          insight: 'All key metrics showing positive growth',
          color: 'bg-purple-500'
        }
      ]
    },
    {
      id: 'customer-insights',
      name: 'Customer Analytics',
      icon: <UserGroupIcon className="w-6 h-6" />,
      description: 'Customer behavior and engagement metrics',
      insights: [
        "Customer retention rate has improved to 89%, indicating strong product satisfaction.",
        "New customer acquisition cost decreased by 12% due to improved marketing efficiency.",
        "Premium customers (>$5K annual spend) represent 35% of total revenue despite being 8% of customer base."
      ],
      charts: [
        {
          type: 'line',
          title: 'Customer Growth Trend',
          data: [
            { month: 'Jan', new: 450, retained: 2100, churned: 85 },
            { month: 'Feb', new: 520, retained: 2200, churned: 92 },
            { month: 'Mar', new: 680, retained: 2350, churned: 78 },
            { month: 'Apr', new: 750, retained: 2480, churned: 65 }
          ],
          insight: 'New customer acquisition accelerating while churn decreases',
          color: 'bg-indigo-500'
        },
        {
          type: 'bar',
          title: 'Customer Segmentation',
          data: [
            { segment: 'Premium', customers: 980, revenue: 1850000, avgSpend: 1888 },
            { segment: 'Standard', customers: 4200, revenue: 2100000, avgSpend: 500 },
            { segment: 'Basic', customers: 7270, revenue: 1350000, avgSpend: 186 }
          ],
          insight: 'Premium segment delivers highest value per customer',
          color: 'bg-amber-500'
        },
        {
          type: 'metric',
          title: 'Customer Health Metrics',
          data: [
            { label: 'Retention Rate', value: '89%', change: '+4%', trend: 'up' },
            { label: 'Lifetime Value', value: '$3,240', change: '+12%', trend: 'up' },
            { label: 'Acquisition Cost', value: '$180', change: '-12%', trend: 'down' },
            { label: 'Net Promoter Score', value: '8.4/10', change: '+0.6', trend: 'up' }
          ],
          insight: 'Strong customer health indicators across all metrics',
          color: 'bg-emerald-500'
        }
      ]
    },
    {
      id: 'operational-efficiency',
      name: 'Operations Dashboard',
      icon: <ChartBarIcon className="w-6 h-6" />,
      description: 'Operational efficiency and performance metrics',
      insights: [
        "Inventory turnover has improved by 28%, reducing carrying costs and improving cash flow.",
        "Average order processing time decreased from 2.1 days to 1.3 days through workflow optimization.",
        "Supply chain efficiency is at an all-time high with 99.2% on-time delivery rate."
      ],
      charts: [
        {
          type: 'line',
          title: 'Order Processing Efficiency',
          data: [
            { month: 'Jan', avgTime: 2.5, onTime: 94, orders: 156 },
            { month: 'Feb', avgTime: 2.1, onTime: 96, orders: 178 },
            { month: 'Mar', avgTime: 1.8, onTime: 98, orders: 203 },
            { month: 'Apr', avgTime: 1.3, onTime: 99, orders: 245 }
          ],
          insight: 'Processing time cut by 48% while maintaining quality',
          color: 'bg-cyan-500'
        },
        {
          type: 'bar',
          title: 'Department Performance',
          data: [
            { dept: 'Sales', efficiency: 95, target: 90 },
            { dept: 'Marketing', efficiency: 88, target: 85 },
            { dept: 'Operations', efficiency: 92, target: 88 },
            { dept: 'Support', efficiency: 96, target: 90 }
          ],
          insight: 'All departments exceeding performance targets',
          color: 'bg-rose-500'
        },
        {
          type: 'metric',
          title: 'Operational KPIs',
          data: [
            { label: 'Order Accuracy', value: '99.8%', change: '+0.3%', trend: 'up' },
            { label: 'Inventory Turnover', value: '8.2x', change: '+28%', trend: 'up' },
            { label: 'On-Time Delivery', value: '99.2%', change: '+2.1%', trend: 'up' },
            { label: 'Cost per Order', value: '$24.50', change: '-15%', trend: 'down' }
          ],
          insight: 'Operational excellence with industry-leading metrics',
          color: 'bg-teal-500'
        }
      ]
    }
  ];

  // Auto-rotate dashboards every 10 seconds
  useEffect(() => {
    if (autoRotate && isOpen) {
      const interval = setInterval(() => {
        setCurrentDashboard((prev) => (prev + 1) % dashboards.length);
      }, 10000);
      return () => clearInterval(interval);
    }
  }, [autoRotate, isOpen, dashboards.length]);

  const handleRefresh = async () => {
    setIsLoading(true);
    // Simulate AI analysis
    await new Promise(resolve => setTimeout(resolve, 2000));
    setIsLoading(false);
  };

  const renderChart = (chart: ChartConfig) => {
    switch (chart.type) {
      case 'bar':
        return (
          <div className="space-y-3">
            {chart.data.map((item, index) => {
              const values = Object.values(item) as [string, number | string];
              const label = values[0];
              const value = values[1];
              const numValue = Number(value) || 0;
              const maxValue = Math.max(...chart.data.map(d => {
                const vals = Object.values(d) as [string, number | string];
                return Number(vals[1]) || 0;
              }));
              
              return (
                <div key={index} className="flex items-center space-x-3">
                  <div className="w-20 text-sm text-gray-600 font-medium">
                    {label}
                  </div>
                  <div className="flex-1">
                    <div className="bg-gray-200 rounded-full h-3 relative overflow-hidden">
                      <div 
                        className={`h-full ${chart.color} transition-all duration-1000 ease-out`}
                        style={{ width: `${Math.min((numValue / maxValue) * 100, 100)}%` }}
                      />
                    </div>
                  </div>
                  <div className="w-24 text-sm font-semibold text-gray-800 text-right">
                    {typeof value === 'number' ? 
                      value.toLocaleString() : 
                      value
                    }
                  </div>
                </div>
              );
            })}
          </div>
        );
      
      case 'pie':
        const total = chart.data.reduce((sum, item) => sum + item.value, 0);
        let currentAngle = 0;
        return (
          <div className="flex items-center space-x-6">
            <div className="relative">
              <svg width="120" height="120" viewBox="0 0 120 120" className="transform -rotate-90">
                {chart.data.map((item, index) => {
                  const angle = (item.value / total) * 360;
                  const startAngle = currentAngle;
                  currentAngle += angle;
                  const colors = ['#3B82F6', '#EF4444', '#10B981', '#F59E0B'];
                  
                  return (
                    <circle
                      key={index}
                      cx="60"
                      cy="60"
                      r="30"
                      fill="none"
                      stroke={colors[index % colors.length]}
                      strokeWidth="20"
                      strokeDasharray={`${(angle / 360) * 188.5} 188.5`}
                      strokeDashoffset={`${-((startAngle / 360) * 188.5)}`}
                      className="transition-all duration-1000 ease-out"
                    />
                  );
                })}
              </svg>
            </div>
            <div className="space-y-2">
              {chart.data.map((item, index) => {
                const colors = ['bg-blue-500', 'bg-red-500', 'bg-green-500', 'bg-yellow-500'];
                return (
                  <div key={index} className="flex items-center space-x-2">
                    <div className={`w-3 h-3 rounded-full ${colors[index % colors.length]}`} />
                    <span className="text-sm text-gray-700">{item.category}</span>
                    <span className="text-sm font-semibold text-gray-900">{item.value}%</span>
                  </div>
                );
              })}
            </div>
          </div>
        );
      
      case 'metric':
        return (
          <div className="grid grid-cols-2 gap-4">
            {chart.data.map((metric, index) => (
              <div key={index} className="bg-gradient-to-r from-gray-50 to-white p-4 rounded-xl border">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-gray-600">{metric.label}</p>
                    <p className="text-2xl font-bold text-gray-900">{metric.value}</p>
                  </div>
                  <div className={`flex items-center space-x-1 px-2 py-1 rounded-full text-xs font-medium ${
                    metric.trend === 'up' ? 'bg-green-100 text-green-700' : 
                    metric.trend === 'down' ? 'bg-blue-100 text-blue-700' : 'bg-gray-100 text-gray-700'
                  }`}>
                    <span>{metric.change}</span>
                    <ArrowTrendingUpIcon className={`w-3 h-3 ${metric.trend === 'down' ? 'transform rotate-180' : ''}`} />
                  </div>
                </div>
              </div>
            ))}
          </div>
        );
      
      default:
        return null;
    }
  };

  if (!isOpen) return null;

  const currentDashboardData = dashboards[currentDashboard];

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      <div className="fixed inset-0 bg-black/60 backdrop-blur-sm" onClick={onClose}></div>
      
      <div className="flex min-h-full items-center justify-center p-4">
        <div className="relative w-full max-w-7xl bg-white rounded-2xl shadow-2xl max-h-[95vh] overflow-hidden">
          
          {/* Header */}
          <div className="flex items-center justify-between p-6 border-b border-gray-200 bg-gradient-to-r from-blue-50 via-indigo-50 to-purple-50">
            <div className="flex items-center space-x-4">
              <div className="w-12 h-12 bg-gradient-to-br from-blue-500 to-purple-600 rounded-xl flex items-center justify-center">
                <SparklesIcon className="w-6 h-6 text-white" />
              </div>
              <div>
                <h2 className="text-2xl font-bold text-gray-800">Business Intelligence Dashboard</h2>
                <p className="text-sm text-gray-600">AI-powered insights and analytics</p>
              </div>
            </div>
            
            <div className="flex items-center space-x-3">
              {/* Dashboard Switcher */}
              <div className="flex items-center space-x-1 bg-white/80 backdrop-blur-sm rounded-lg p-1">
                {dashboards.map((dashboard, index) => (
                  <button
                    key={dashboard.id}
                    onClick={() => setCurrentDashboard(index)}
                    className={`flex items-center space-x-2 px-3 py-2 rounded-md text-sm font-medium transition-all ${
                      currentDashboard === index
                        ? 'bg-blue-600 text-white shadow-lg transform scale-105'
                        : 'text-gray-600 hover:bg-white/60'
                    }`}
                  >
                    {dashboard.icon}
                    <span className="hidden sm:block">{dashboard.name}</span>
                  </button>
                ))}
              </div>
              
              {/* Controls */}
              <button
                onClick={() => setAutoRotate(!autoRotate)}
                className={`p-2 rounded-lg transition-colors ${
                  autoRotate ? 'bg-blue-100 text-blue-600' : 'bg-gray-100 text-gray-600'
                }`}
                title={autoRotate ? 'Disable auto-rotation' : 'Enable auto-rotation'}
              >
                <ArrowPathIcon className={`w-5 h-5 ${autoRotate ? 'animate-spin' : ''}`} />
              </button>
              
              <button
                onClick={handleRefresh}
                disabled={isLoading}
                className="p-2 bg-white/80 backdrop-blur-sm rounded-lg text-gray-600 hover:bg-white transition-colors"
                title="Refresh data"
              >
                <PresentationChartLineIcon className={`w-5 h-5 ${isLoading ? 'animate-pulse' : ''}`} />
              </button>
              
              <button
                onClick={onClose}
                className="p-2 bg-white/80 backdrop-blur-sm rounded-lg text-gray-600 hover:bg-white transition-colors"
              >
                <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>
          </div>

          {/* Dashboard Content */}
          <div className="p-6 space-y-8 max-h-[calc(95vh-88px)] overflow-y-auto">
            
            {/* AI Insights Section */}
            <div className="bg-gradient-to-r from-blue-50 to-indigo-50 rounded-2xl p-6 border border-blue-100">
              <div className="flex items-start space-x-4">
                <div className="w-10 h-10 bg-gradient-to-br from-blue-500 to-indigo-600 rounded-xl flex items-center justify-center flex-shrink-0">
                  <SparklesIcon className="w-5 h-5 text-white" />
                </div>
                <div className="flex-1">
                  <h3 className="text-lg font-semibold text-gray-800 mb-3">AI-Powered Business Insights</h3>
                  <div className="space-y-3">
                    {currentDashboardData.insights.map((insight, index) => (
                      <div key={index} className="flex items-start space-x-3">
                        <div className="w-2 h-2 bg-blue-500 rounded-full mt-2 flex-shrink-0" />
                        <p className="text-gray-700 leading-relaxed">{insight}</p>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>

            {/* Charts Grid */}
            <div className="grid grid-cols-1 xl:grid-cols-2 gap-8">
              {currentDashboardData.charts.map((chart, index) => (
                <div key={index} className="bg-white border border-gray-200 rounded-2xl p-6 shadow-sm hover:shadow-md transition-shadow">
                  <div className="flex items-center justify-between mb-4">
                    <h4 className="text-lg font-semibold text-gray-800">{chart.title}</h4>
                    <div className={`w-3 h-3 rounded-full ${chart.color}`} />
                  </div>
                  
                  <div className="mb-4">
                    {renderChart(chart)}
                  </div>
                  
                  <div className="pt-4 border-t border-gray-100">
                    <p className="text-sm text-gray-600 italic">💡 {chart.insight}</p>
                  </div>
                </div>
              ))}
            </div>
            
          </div>
        </div>
      </div>
    </div>
  );
};

export default BusinessDashboardAI;