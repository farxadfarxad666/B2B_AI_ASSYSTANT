import React from 'react';
import { BarChart3, PieChart, TrendingUp, Eye, Trash2, Database, Clock, Hash } from 'lucide-react';
import MiniDonutChart from './charts/MiniDonutChart';

interface DynamicDashboardTileProps {
  insights: any; // Accept ANY data structure
  onDelete: () => void;
  onViewDetails: () => void;
}

const DynamicDashboardTile: React.FC<DynamicDashboardTileProps> = ({ 
  insights, 
  onDelete, 
  onViewDetails 
}) => {
  // Dynamically extract data from ANY structure
  const extractMetadata = () => {
    return {
      title: insights?.metadata?.title || 
             insights?.title || 
             insights?.name || 
             'Data Analysis',
      recordCount: insights?.data?.totalRecords || 
                   insights?.totalRecords || 
                   insights?.total || 
                   insights?.count || 
                   '—',
      timestamp: insights?.metadata?.generated_at || 
                 insights?.generated_at || 
                 insights?.created_at || 
                 new Date().toISOString()
    };
  };

  // Dynamically find distributions in the data
  const findDistributions = () => {
    // Check multiple possible locations
    const distributions = insights?.analysis?.distributions || 
                         insights?.distributions ||
                         insights?.data?.distributions;
    
    if (distributions && typeof distributions === 'object') {
      return distributions;
    }

    // Try to find breakdown data in nested structures
    if (insights?.departments?.breakdown) {
      return {
        'Department': Object.fromEntries(
          insights.departments.breakdown.map((item: any) => 
            [item.department || item.name, item.employee_count || item.count || 1]
          )
        )
      };
    }

    if (insights?.customers?.top_customers) {
      return {
        'Customer': Object.fromEntries(
          insights.customers.top_customers.map((item: any) => 
            [item.name, item.count || item.revenue || 1]
          )
        )
      };
    }

    return null;
  };

  // Dynamically find metrics in the data
  const findMetrics = () => {
    const metrics = insights?.analysis?.keyMetrics || 
                   insights?.keyMetrics || 
                   insights?.key_metrics || 
                   insights?.metrics || 
                   [];
    
    // If no metrics, try to create from statistics
    if (metrics.length === 0 && insights?.analysis?.statistics) {
      const stats = insights.analysis.statistics;
      return Object.entries(stats).slice(0, 4).map(([key, value]: [string, any]) => ({
        label: key,
        value: value.avg || value.sum || value.max || '—',
        description: `Min: ${value.min || '—'}, Max: ${value.max || '—'}`
      }));
    }

    // If still no metrics, try to extract from any numeric data
    if (metrics.length === 0 && insights?.data?.columns) {
      const numericCols = insights.data.columns.filter((col: any) => col.type === 'number');
      return numericCols.slice(0, 4).map((col: any) => ({
        label: col.name,
        value: '—',
        description: `${col.uniqueCount || '—'} unique values`
      }));
    }

    return metrics;
  };

  // Dynamically find sample data
  const findSampleData = () => {
    return insights?.data?.sampleData || 
           insights?.sampleData || 
           insights?.sample_data || 
           insights?.rows?.slice(0, 3) || 
           [];
  };

  // Dynamically find columns info
  const findColumns = () => {
    return insights?.data?.columns || 
           insights?.columns || 
           [];
  };

  const metadata = extractMetadata();
  const distributions = findDistributions();
  const metrics = findMetrics();
  const sampleData = findSampleData();
  const columns = findColumns();

  // Color palette for charts
  const colors = ['#3B82F6', '#10B981', '#F59E0B', '#EF4444', '#8B5CF6', '#EC4899', '#14B8A6', '#F97316'];

  return (
    <div 
      className="bg-white rounded-xl shadow-lg border border-gray-200 overflow-auto hover:shadow-xl transition-shadow h-full"
      style={{ minHeight: '600px', maxHeight: '800px' }}
    >
      <div className="p-6">
        {/* Header */}
        <div className="flex items-start justify-between mb-6">
          <div className="flex-1">
            <div className="flex items-center gap-2 mb-2">
              <Database className="h-5 w-5 text-purple-600" />
              <h3 className="text-lg font-semibold text-gray-900">
                {metadata.title}
              </h3>
            </div>
            <div className="flex items-center gap-4 text-xs text-gray-500">
              <span className="flex items-center gap-1">
                <Hash className="h-3 w-3" />
                {metadata.recordCount} records
              </span>
              <span className="flex items-center gap-1">
                <Clock className="h-3 w-3" />
                {new Date(metadata.timestamp).toLocaleDateString()}
              </span>
            </div>
          </div>
          <button
            onClick={(e) => {
              e.stopPropagation();
              onDelete();
            }}
            className="ml-2 p-1.5 text-gray-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors"
            title="Delete"
          >
            <Trash2 className="h-4 w-4" />
          </button>
        </div>

        {/* Column Info - if available */}
        {columns.length > 0 && (
          <div className="grid grid-cols-3 gap-3 mb-4">
            {columns.slice(0, 3).map((col: any, idx: number) => (
              <div key={idx} className="bg-gray-50 rounded p-2">
                <div className="text-xs font-medium text-gray-700 truncate">{col.name}</div>
                <div className="text-[10px] text-gray-500 mt-1">
                  {col.type} • {col.uniqueCount || '—'} unique
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Dynamic Visualizations */}
        <div className="space-y-6">
          {/* Smart content detection - show what we have */}
          {(() => {
            const hasDistributions = distributions && Object.keys(distributions).length > 0 && 
              Object.values(distributions).some((d: any) => Object.keys(d).length > 0);
            const hasRealMetrics = Array.isArray(metrics) && metrics.some((m: any) => m.value && m.value !== '—' && m.value !== 0);
            const hasSamples = sampleData.length > 0;
            const hasInsights = (insights?.analysis?.insights?.length > 0) || 
                               (insights?.insights?.length > 0) || 
                               (insights?.recommendations?.length > 0);
            
            // If we have NO meaningful data, show a nice summary instead
            if (!hasDistributions && !hasRealMetrics && !hasSamples && !hasInsights) {
              return (
                <div className="bg-gradient-to-br from-blue-50 to-indigo-50 rounded-lg p-6 text-center">
                  <Database className="h-12 w-12 text-blue-600 mx-auto mb-3" />
                  <h3 className="text-lg font-semibold text-gray-900 mb-2">
                    {metadata.title}
                  </h3>
                  <p className="text-sm text-gray-600 mb-4">
                    {metadata.recordCount} records analyzed
                  </p>
                  {columns.length > 0 && (
                    <div className="flex flex-wrap gap-2 justify-center">
                      {columns.slice(0, 5).map((col: any, idx: number) => (
                        <span key={idx} className="px-3 py-1 bg-white rounded-full text-xs font-medium text-gray-700">
                          {col.name}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              );
            }
            
            return null; // Continue with normal rendering
          })()}
          {/* Distributions - ONLY if we have actual data */}
          {distributions && Object.keys(distributions).length > 0 && (
            (() => {
              const firstDistKey = Object.keys(distributions)[0];
              const distData = distributions[firstDistKey];
              const hasValidData = distData && Object.keys(distData).length > 0 && 
                                   Object.values(distData).some((v: any) => v && Number(v) > 0);
              
              if (!hasValidData) return null;
              
              const maxVal = Math.max(...Object.values(distData).map((v: any) => v as number));
              const chartData = Object.entries(distData)
                .filter(([_, value]: [string, any]) => Number(value) > 0)
                .slice(0, 5);
              
              return (
                <div className="grid grid-cols-2 gap-4">
                  {/* Bar Chart */}
                  <div>
                    <h4 className="text-sm font-medium text-gray-700 mb-3 flex items-center gap-2">
                      <BarChart3 className="h-4 w-4" />
                      {firstDistKey} Distribution
                    </h4>
                    <div className="space-y-1">
                      {chartData.map(([name, value]: [string, any], idx: number) => {
                        const percentage = maxVal > 0 ? (Number(value) / maxVal) * 100 : 0;
                        return (
                          <div key={idx} className="flex items-center gap-2">
                            <div className="text-xs text-gray-600 truncate w-24" title={name}>
                              {name}
                            </div>
                            <div className="flex-1 bg-gray-100 rounded-full h-4 relative overflow-hidden">
                              <div 
                                className="h-full rounded-full transition-all duration-500"
                                style={{ 
                                  width: `${Math.max(percentage, 5)}%`,
                                  backgroundColor: colors[idx % colors.length]
                                }}
                              />
                            </div>
                            <div className="text-xs text-gray-700 w-8 text-right">
                              {value}
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>

                  {/* Donut Chart - only if we have enough variety */}
                  {chartData.length >= 2 && (
                    <div className="flex flex-col items-center">
                      <h4 className="text-sm font-medium text-gray-700 mb-3">
                        <PieChart className="h-4 w-4 inline mr-2" />
                        Breakdown
                      </h4>
                      <MiniDonutChart 
                        data={chartData.map(([name, value]: [string, any]) => ({
                          name,
                          value: value as number,
                          percentage: ((value as number) / maxVal) * 100
                        }))}
                        size={100}
                        strokeWidth={12}
                      />
                    </div>
                  )}
                </div>
              );
            })()
          )}

          {/* Metrics - ONLY show real metrics with actual values */}
          {(() => {
            const validMetrics = metrics.filter((m: any) => 
              m.value && 
              m.value !== '—' && 
              m.value !== 0 && 
              m.value !== '0'
            ).slice(0, 4);
            
            if (validMetrics.length === 0) return null;
            
            return (
              <div>
                <h4 className="text-sm font-medium text-gray-700 mb-3 flex items-center gap-2">
                  <TrendingUp className="h-4 w-4" />
                  Key Metrics
                </h4>
                <div className={`grid gap-3 ${validMetrics.length <= 2 ? 'grid-cols-1' : 'grid-cols-2'}`}>
                  {validMetrics.map((metric: any, idx: number) => (
                    <div key={idx} className="bg-gradient-to-br from-white to-gray-50 border border-gray-200 rounded-lg p-3 hover:shadow-md transition-shadow">
                      <div className="text-xs text-gray-600 truncate">{metric.label}</div>
                      <div className="text-lg font-bold text-gray-900">
                        {metric.value}
                      </div>
                      {metric.description && (
                        <div className="text-[10px] text-gray-500 truncate">{metric.description}</div>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            );
          })()}

          {/* Sample Data - if available */}
          {sampleData.length > 0 && (
            <div>
              <h4 className="text-sm font-medium text-gray-700 mb-3">Sample Records</h4>
              <div className="bg-gray-50 rounded-lg overflow-hidden">
                <table className="min-w-full text-xs">
                  <thead className="bg-gray-100">
                    <tr className="text-gray-600">
                      {Object.keys(sampleData[0] || {}).slice(0, 4).map((key) => (
                        <th key={key} className="text-left px-3 py-2 font-medium truncate max-w-[100px]">
                          {key}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="bg-white">
                    {sampleData.slice(0, 3).map((row: any, idx: number) => (
                      <tr key={idx} className="border-t border-gray-200">
                        {Object.values(row).slice(0, 4).map((value: any, cellIdx: number) => (
                          <td key={cellIdx} className="px-3 py-2 text-gray-700 truncate max-w-[100px]">
                            {String(value || '—')}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Insights - ONLY if we have actual insights */}
          {(() => {
            const allInsights = [
              ...(insights?.analysis?.insights || []),
              ...(insights?.insights || []),
              ...(insights?.recommendations || [])
            ].filter((i: any) => i && i.length > 0);
            
            if (allInsights.length === 0) return null;
            
            return (
              <div className="bg-gradient-to-r from-blue-50 to-indigo-50 rounded-lg p-4 border border-blue-100">
                <h4 className="text-sm font-medium text-blue-900 mb-3 flex items-center gap-2">
                  <TrendingUp className="h-4 w-4" />
                  Key Insights
                </h4>
                <ul className="space-y-2">
                  {allInsights.slice(0, 3).map((insight: string, idx: number) => (
                    <li key={idx} className="text-xs text-blue-800 flex items-start">
                      <span className="text-blue-500 mr-2 mt-0.5">→</span>
                      <span className="line-clamp-2">{insight}</span>
                    </li>
                  ))}
                </ul>
                {allInsights.length > 3 && (
                  <p className="text-xs text-blue-600 mt-2 text-center">
                    +{allInsights.length - 3} more insights
                  </p>
                )}
              </div>
            );
          })()}
        </div>

        {/* Footer */}
        <div className="mt-6 pt-4 border-t border-gray-200">
          <button
            onClick={onViewDetails}
            className="w-full flex items-center justify-center gap-2 text-sm text-blue-600 hover:text-blue-700 font-medium py-2 px-4 rounded-lg hover:bg-blue-50 transition-colors"
          >
            <Eye className="h-4 w-4" />
            View Full Analysis
          </button>
        </div>
      </div>
    </div>
  );
};

export default DynamicDashboardTile;