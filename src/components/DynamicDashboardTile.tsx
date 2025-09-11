import React from 'react';
import { TrendingUp, Eye, Trash2, Database, Clock, Hash } from 'lucide-react';
import { IntelligentChartRenderer } from './charts/IntelligentChartRenderer';
import { useTheme } from '@/contexts/ThemeContext';
import { useLanguage } from '@/contexts/LanguageContext';
import { cn } from '@/lib/utils';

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
  const { resolvedTheme } = useTheme();
  const { t, language } = useLanguage();
  
  // Check if we have the original saved data structure
  const actualInsights = insights?.originalData || insights;
  
  // Dynamically extract data from ANY structure
  const extractMetadata = () => {
    return {
      title: actualInsights?.metadata?.title || 
             actualInsights?.title || 
             actualInsights?.name || 
             t('dashboardTile.dataAnalysis'),
      recordCount: actualInsights?.cachedData?.length ||
                   actualInsights?.data?.totalRecords || 
                   actualInsights?.totalRecords || 
                   actualInsights?.total || 
                   actualInsights?.count || 
                   '—',
      timestamp: actualInsights?.metadata?.generated_at || 
                 actualInsights?.generated_at || 
                 actualInsights?.created_at || 
                 new Date().toISOString()
    };
  };

  // Dynamically find distributions in the data
  const findDistributions = () => {
    // Check multiple possible locations
    const distributions = actualInsights?.analysis?.distributions || 
                         actualInsights?.distributions ||
                         actualInsights?.data?.distributions;
    
    if (distributions && typeof distributions === 'object' && Object.keys(distributions).length > 0) {
      return distributions;
    }

    // Generate distributions from cachedData if available
    if (actualInsights?.cachedData && Array.isArray(actualInsights.cachedData) && actualInsights.cachedData.length > 0) {
      const firstRow = actualInsights.cachedData[0];
      const keys = Object.keys(firstRow);
      
      // Find a suitable field for distribution (preferably with counts or names)
      if (keys.includes('department_name') && keys.includes('employee_count')) {
        const dist: any = {};
        actualInsights.cachedData.forEach((row: any) => {
          dist[row.department_name] = row.employee_count;
        });
        return { [t('common.departmentDistribution')]: dist };
      }
      
      // Generic distribution for any categorical field
      const categoricalField = keys.find(k => typeof firstRow[k] === 'string');
      const numericField = keys.find(k => typeof firstRow[k] === 'number');
      
      if (categoricalField && numericField) {
        const dist: any = {};
        actualInsights.cachedData.forEach((row: any) => {
          dist[row[categoricalField]] = row[numericField] || 1;
        });
        return { [`${categoricalField.replace(/_/g, ' ')} ${t('common.distribution')}`]: dist };
      }
    }

    // Try to find breakdown data in nested structures
    if (actualInsights?.departments?.breakdown) {
      return {
        'Department': Object.fromEntries(
          actualInsights.departments.breakdown.map((item: any) => 
            [item.department || item.name, item.employee_count || item.count || 1]
          )
        )
      };
    }

    if (actualInsights?.customers?.top_customers) {
      return {
        'Customer': Object.fromEntries(
          actualInsights.customers.top_customers.map((item: any) => 
            [item.name, item.count || item.revenue || 1]
          )
        )
      };
    }

    return null;
  };

  // Dynamically find metrics in the data
  const findMetrics = () => {
    const metrics = actualInsights?.analysis?.keyMetrics || 
                   actualInsights?.keyMetrics || 
                   actualInsights?.key_metrics || 
                   actualInsights?.metrics || 
                   [];
    
    // If no metrics, try to create from statistics
    if (metrics.length === 0 && actualInsights?.analysis?.statistics) {
      const stats = actualInsights.analysis.statistics;
      return Object.entries(stats).slice(0, 4).map(([key, value]: [string, any]) => ({
        label: key,
        value: value.avg || value.sum || value.max || '—',
        description: `${t('common.min')}: ${value.min || '—'}, ${t('common.max')}: ${value.max || '—'}`
      }));
    }

    // If still no metrics, try to extract from any numeric data
    if (metrics.length === 0 && actualInsights?.data?.columns) {
      const numericCols = actualInsights.data.columns.filter((col: any) => col.type === 'number');
      return numericCols.slice(0, 4).map((col: any) => ({
        label: col.name,
        value: '—',
        description: `${col.uniqueCount || '—'} ${t('common.uniqueValues')}`
      }));
    }

    return metrics;
  };

  // Dynamically find sample data
  const findSampleData = () => {
    return actualInsights?.cachedData?.slice(0, 3) ||
           actualInsights?.data?.sampleData || 
           actualInsights?.sampleData || 
           actualInsights?.sample_data || 
           actualInsights?.rows?.slice(0, 3) || 
           [];
  };

  // Dynamically find columns info
  const findColumns = () => {
    return actualInsights?.data?.columns || 
           actualInsights?.columns || 
           [];
  };

  const metadata = extractMetadata();
  const distributions = findDistributions();
  const metrics = findMetrics();
  const sampleData = findSampleData();
  const columns = findColumns();

  // Check for visualization data (it's an array, get first element)
  const visualizationData = Array.isArray(actualInsights?.visualization) 
    ? actualInsights.visualization[0] 
    : actualInsights?.visualization;
  
  // Convert distributions to visualization format for IntelligentChartRenderer
  const createVisualizationFromDistributions = () => {
    if (!distributions || Object.keys(distributions).length === 0) return null;
    
    const firstDistKey = Object.keys(distributions)[0];
    const distData = distributions[firstDistKey];
    
    if (!distData || Object.keys(distData).length === 0) return null;
    
    // Convert to chart data format
    const chartData = Object.entries(distData)
      .filter(([_, value]: [string, any]) => Number(value) > 0)
      .map(([name, value]) => ({
        name,
        value: Number(value)
      }));
    
    if (chartData.length === 0) return null;
    
    // Create visualization object matching IntelligentChartRenderer format
    return {
      primary: {
        type: 'bar',
        data: chartData,
        config: {
          xAxisKey: 'name',
          yAxisKey: 'value',
          title: firstDistKey,
          showLegend: false,
          colorScheme: 'default'
        }
      },
      secondary: chartData.length >= 2 ? {
        type: 'pie',
        data: chartData,
        config: {
          dataKey: 'value',
          nameKey: 'name',
          showLegend: true,
          colorScheme: 'default'
        }
      } : null
    };
  };
  
  // Create visualization from metrics
  const createVisualizationFromMetrics = () => {
    const validMetrics = metrics.filter((m: any) => 
      m.value && m.value !== '—' && m.value !== 0 && m.value !== '0'
    );
    
    if (validMetrics.length === 0) return null;
    
    return {
      primary: {
        type: 'metric',
        data: validMetrics.slice(0, 4),
        config: {
          showTrend: false,
          colorScheme: 'default'
        }
      }
    };
  };
  
  // Create visualization for sample data table
  const createVisualizationFromSampleData = () => {
    if (!sampleData || sampleData.length === 0) return null;
    
    return {
      primary: {
        type: 'table',
        data: sampleData.slice(0, 5),
        config: {
          showPagination: false,
          compact: true,
          colorScheme: 'default'
        }
      }
    };
  };
  
  return (
    <div 
      className={cn(
        "rounded-xl shadow-lg border overflow-auto hover:shadow-xl transition-shadow h-full",
        resolvedTheme === 'dark'
          ? "bg-card border-border"
          : "bg-card border-border"
      )}
      style={{ minHeight: '600px', maxHeight: '800px' }}
    >
      <div className="p-6">
        {/* If we have visualization data, use IntelligentChartRenderer */}
        {(() => {
          if (visualizationData) {
            return (
              <div className="mb-6">
                <IntelligentChartRenderer 
                  visualization={visualizationData}
                  data={visualizationData.primary.data || actualInsights?.cachedData || []}
                  title={t('dynamicInsights.businessIntelligenceInsights')}
                  description={(visualizationData.primary.data?.length || actualInsights?.cachedData?.length) 
                    ? t('dynamicInsights.interactiveVisualization', { 
                        count: visualizationData.primary.data?.length || actualInsights?.cachedData?.length || 0 
                      })
                    : ''
                  }
                />
              </div>
            );
          }
          
          // Otherwise render the regular tile content
          return (
            <>
              {/* Header */}
              <div className="flex items-start justify-between mb-6">
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-2">
                    <Database className={cn("h-5 w-5", resolvedTheme === 'dark' ? 'text-purple-400' : 'text-purple-600')} />
                    <h3 className={cn("text-lg font-semibold text-foreground")}>
                      {metadata.title}
                    </h3>
                  </div>
                  <div className={cn("flex items-center gap-4 text-xs text-muted-foreground")}>
                    <span className="flex items-center gap-1">
                      <Hash className="h-3 w-3" />
                      {metadata.recordCount} {t('common.records')}
                    </span>
                    <span className="flex items-center gap-1">
                      <Clock className="h-3 w-3" />
                      {new Date(metadata.timestamp).toLocaleDateString(
                        language === 'ru' ? 'ru-RU' : language === 'az' ? 'az-AZ' : 'en-US'
                      )}
                    </span>
                  </div>
                </div>
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    onDelete();
                  }}
                  className={cn(
                    "ml-2 p-1.5 rounded-lg transition-colors",
                    "text-muted-foreground hover:text-destructive hover:bg-destructive/10"
                  )}
                  title={t('common.delete')}
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>

              {/* Column Info - if available */}
              {columns.length > 0 && (
                <div className="grid grid-cols-3 gap-3 mb-4">
                  {columns.slice(0, 3).map((col: any, idx: number) => (
                    <div key={idx} className={cn(
                      "rounded p-2",
                      resolvedTheme === 'dark' ? "bg-muted" : "bg-muted"
                    )}>
                      <div className={cn(
                        "text-xs font-medium truncate",
                        "text-foreground"
                      )}>{col.name}</div>
                      <div className={cn(
                        "text-[10px] mt-1",
                        "text-muted-foreground"
                      )}>
                        {col.type} • {col.uniqueCount || '—'} {t('common.unique')}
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
            const hasInsights = (actualInsights?.analysis?.insights?.length > 0) || 
                               (actualInsights?.insights?.length > 0) || 
                               (actualInsights?.recommendations?.length > 0);
            
            // If we have NO meaningful data, show a nice summary instead
            if (!hasDistributions && !hasRealMetrics && !hasSamples && !hasInsights) {
              return (
                <div className={cn(
                  "rounded-lg p-6 text-center",
                  resolvedTheme === 'dark'
                    ? "bg-gradient-to-br from-blue-900/20 to-indigo-900/20"
                    : "bg-gradient-to-br from-blue-50 to-indigo-50"
                )}>
                  <Database className={cn(
                    "h-12 w-12 mx-auto mb-3",
                    resolvedTheme === 'dark' ? "text-blue-400" : "text-blue-600"
                  )} />
                  <h3 className={cn(
                    "text-lg font-semibold mb-2",
                    "text-foreground"
                  )}>
                    {metadata.title}
                  </h3>
                  <p className={cn(
                    "text-sm mb-4",
                    "text-muted-foreground"
                  )}>
                    {metadata.recordCount} {t('common.recordsAnalyzed')}
                  </p>
                  {columns.length > 0 && (
                    <div className="flex flex-wrap gap-2 justify-center">
                      {columns.slice(0, 5).map((col: any, idx: number) => (
                        <span key={idx} className={cn(
                          "px-3 py-1 rounded-full text-xs font-medium",
                          "bg-muted text-foreground"
                        )}>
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
          {/* Distributions using IntelligentChartRenderer */}
          {(() => {
            const distVisualization = createVisualizationFromDistributions();
            if (!distVisualization) return null;
            
            return (
              <div className="mb-4">
                <IntelligentChartRenderer
                  visualization={distVisualization}
                  data={distVisualization.primary.data}
                  title={`${distVisualization.primary.config.title} ${t('common.distribution')}`}
                  description=""
                  isCompact={true}
                />
              </div>
            );
          })()}

          {/* Metrics using IntelligentChartRenderer */}
          {(() => {
            const metricsVisualization = createVisualizationFromMetrics();
            if (!metricsVisualization) return null;
            
            return (
              <div className="mb-4">
                <IntelligentChartRenderer
                  visualization={metricsVisualization}
                  data={metricsVisualization.primary.data}
                  title={t('dashboardTile.keyMetrics')}
                  description=""
                  isCompact={true}
                />
              </div>
            );
          })()}

          {/* Sample Data using IntelligentChartRenderer */}
          {(() => {
            const sampleDataVisualization = createVisualizationFromSampleData();
            if (!sampleDataVisualization) return null;
            
            return (
              <div className="mb-4">
                <IntelligentChartRenderer
                  visualization={sampleDataVisualization}
                  data={sampleDataVisualization.primary.data}
                  title={t('dashboardTile.sampleRecords')}
                  description=""
                  isCompact={true}
                />
              </div>
            );
          })()}

          {/* Insights - ONLY if we have actual insights */}
          {(() => {
            const allInsights = [
              ...(actualInsights?.analysis?.insights || []),
              ...(actualInsights?.insights || []),
              ...(actualInsights?.recommendations || [])
            ].filter((i: any) => i && i.length > 0);
            
            if (allInsights.length === 0) return null;
            
            return (
              <div className={cn(
                "rounded-lg p-4 border",
                resolvedTheme === 'dark' 
                  ? "bg-gradient-to-r from-blue-900/20 to-indigo-900/20 border-blue-800"
                  : "bg-gradient-to-r from-blue-50 to-indigo-50 border-blue-100"
              )}>
                <h4 className={cn(
                  "text-sm font-medium mb-3 flex items-center gap-2",
                  "text-foreground"
                )}>
                  <TrendingUp className="h-4 w-4" />
                  {t('dashboardTile.keyInsights')}
                </h4>
                <ul className="space-y-2">
                  {allInsights.slice(0, 3).map((insight: string, idx: number) => (
                    <li key={idx} className={cn(
                      "text-xs flex items-start",
                      "text-foreground"
                    )}>
                      <span className={cn(
                        "mr-2 mt-0.5",
                        "text-foreground"
                      )}>→</span>
                      <span className="line-clamp-2">{insight}</span>
                    </li>
                  ))}
                </ul>
                {allInsights.length > 3 && (
                  <p className={cn(
                    "text-xs mt-2 text-center",
                    "text-foreground"
                  )}>
                    +{allInsights.length - 3} {t('dashboardTile.moreInsights')}
                  </p>
                )}
              </div>
            );
          })()}
        </div>

              {/* Footer */}
              <div className={cn("mt-6 pt-4 border-t border-border")}>
                <button
                  onClick={onViewDetails}
                  className={cn(
                    "w-full flex items-center justify-center gap-2 text-sm font-medium py-2 px-4 rounded-lg transition-colors",
                    "text-primary hover:text-primary/90 hover:bg-primary/10"
                  )}
                >
                  <Eye className="h-4 w-4" />
                  {t('dashboardTile.viewFullAnalysis')}
                </button>
              </div>
            </>
          );
        })()}
      </div>
    </div>
  );
};

export default DynamicDashboardTile;