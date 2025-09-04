// Dynamic Insights Type System - Works with ANY database and ANY data structure

export interface DynamicInsights {
  // Metadata about the insights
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

  // Raw data - completely flexible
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

  // Dynamic analysis - adapts to ANY data
  analysis: {
    // Distributions for categorical/text columns
    distributions?: Record<string, Record<string, number>>;
    
    // Statistics for numeric columns
    statistics?: Record<string, {
      sum?: number;
      avg?: number;
      min?: number;
      max?: number;
      median?: number;
      stdDev?: number;
      percentiles?: Record<string, number>;
    }>;
    
    // Time series analysis if date columns exist
    timeSeries?: Record<string, Array<{
      period: string;
      value: number;
      count: number;
    }>>;
    
    // Correlations between columns
    correlations?: Array<{
      column1: string;
      column2: string;
      correlation: number;
      strength: 'strong' | 'moderate' | 'weak';
    }>;
    
    // Dynamic key metrics - extracted from ANY data
    keyMetrics?: Array<{
      label: string;
      value: string | number;
      unit?: string;
      change?: string;
      trend?: 'up' | 'down' | 'stable';
      description?: string;
      color?: string;
    }>;
    
    // AI-generated insights
    insights?: string[];
    
    // Detected patterns
    patterns?: Array<{
      type: string;
      description: string;
      affected_columns: string[];
      confidence: number;
    }>;
  };

  // Dynamic visualizations - suggests best charts for the data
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
    
    // User's selected/saved visualizations
    saved?: Array<{
      id: string;
      type: string;
      config: Record<string, any>;
    }>;
  };

  // AI recommendations based on the data
  recommendations?: {
    actions: string[];
    warnings?: string[];
    opportunities?: string[];
  };
}

// Helper functions to work with dynamic insights
export const InsightsHelper = {
  // Get the best visualization for the data
  getBestVisualization: (insights: DynamicInsights) => {
    return insights.visualizations.recommended
      .sort((a, b) => b.priority - a.priority)[0];
  },

  // Get numeric columns
  getNumericColumns: (insights: DynamicInsights) => {
    return insights.data.columns
      .filter(col => col.type === 'number')
      .map(col => col.name);
  },

  // Get categorical columns
  getCategoricalColumns: (insights: DynamicInsights) => {
    return insights.data.columns
      .filter(col => col.type === 'string' && (col.uniqueCount || 0) < 50)
      .map(col => col.name);
  },

  // Get date columns
  getDateColumns: (insights: DynamicInsights) => {
    return insights.data.columns
      .filter(col => col.type === 'date')
      .map(col => col.name);
  },

  // Prepare data for chart libraries
  prepareChartData: (insights: DynamicInsights, vizConfig: any) => {
    // Dynamic chart data preparation based on viz type
    const { type, xAxis, yAxis, groupBy } = vizConfig;
    
    // This would be implemented based on the specific chart library
    // Returns data in the format needed by the chart
    return {
      labels: [],
      datasets: []
    };
  }
};

// Export types for use in components
export type InsightsColumn = DynamicInsights['data']['columns'][0];
export type InsightsMetric = NonNullable<DynamicInsights['analysis']['keyMetrics']>[0];
export type InsightsVisualization = DynamicInsights['visualizations']['recommended'][0];