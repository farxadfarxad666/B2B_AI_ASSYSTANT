
export interface DynamicInsights {
  metadata: {
    id: string;
    title: string;
    description?: string;
    generated_at: string;
    query_id?: string;
    source?: {
      type: 'database' | 'csv' | 'api' | 'manual';
      connection_id?: string;
      table_name?: string;
    };
  };

  data: {
    columns: Array<{
      name: string;
      type: 'string' | 'number' | 'date' | 'boolean' | 'json' | 'unknown';
      uniqueCount?: number;
      nullCount?: number;
      samples?: any[];
    }>;
    rows: any[][];  // Raw data rows
    totalRecords: number;
    sampleData: Array<Record<string, any>>; // First N rows as objects
  };

  analysis: {
    distributions?: Record<string, Record<string, number>>;
    
    statistics?: Record<string, {
      sum?: number;
      avg?: number;
      min?: number;
      max?: number;
      median?: number;
      stdDev?: number;
      percentiles?: Record<string, number>;
    }>;
    
    timeSeries?: Record<string, Array<{
      period: string;
      value: number;
      count: number;
    }>>;
    
    correlations?: Array<{
      column1: string;
      column2: string;
      correlation: number;
      strength: 'strong' | 'moderate' | 'weak';
    }>;
    
    keyMetrics?: Array<{
      label: string;
      value: string | number;
      unit?: string;
      change?: string;
      trend?: 'up' | 'down' | 'stable';
      description?: string;
      color?: string;
    }>;
    
    insights?: string[];
    
    patterns?: Array<{
      type: string;
      description: string;
      affected_columns: string[];
      confidence: number;
    }>;
  };

  visualizations: {
    recommended: Array<{
      type: 'bar' | 'line' | 'pie' | 'scatter' | 'heatmap' | 'table' | 'metric' | 'geo' | 'network';
      title: string;
      config: {
        xAxis?: string;
        yAxis?: string;
        groupBy?: string;
        aggregate?: string;
        filters?: Record<string, any>;
      };
      priority: number; // 1-10, higher is better
    }>;
    
    saved?: Array<{
      id: string;
      type: string;
      config: Record<string, any>;
    }>;
  };

  recommendations?: {
    actions: string[];
    warnings?: string[];
    opportunities?: string[];
  };
}

export const InsightsHelper = {
  getBestVisualization: (insights: DynamicInsights) => {
    return insights.visualizations.recommended
      .sort((a, b) => b.priority - a.priority)[0];
  },

  getNumericColumns: (insights: DynamicInsights) => {
    return insights.data.columns
      .filter(col => col.type === 'number')
      .map(col => col.name);
  },

  getCategoricalColumns: (insights: DynamicInsights) => {
    return insights.data.columns
      .filter(col => col.type === 'string' && (col.uniqueCount || 0) < 50)
      .map(col => col.name);
  },

  getDateColumns: (insights: DynamicInsights) => {
    return insights.data.columns
      .filter(col => col.type === 'date')
      .map(col => col.name);
  },

  prepareChartData: (insights: DynamicInsights, vizConfig: any) => {
    const { type, xAxis, yAxis, groupBy } = vizConfig;
    
    return {
      labels: [],
      datasets: []
    };
  }
};

export type InsightsColumn = DynamicInsights['data']['columns'][0];
export type InsightsMetric = NonNullable<DynamicInsights['analysis']['keyMetrics']>[0];
export type InsightsVisualization = DynamicInsights['visualizations']['recommended'][0];