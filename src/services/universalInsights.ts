
import api from './api';

export interface UniversalInsightsRequest {
  connection_id: string;
  query_result?: any[];
  analysis_type?: 'auto' | 'detailed' | 'summary';
}

export interface DynamicTab {
  id: string;
  name: string;
  type: string;
  kpis: Array<{
    label: string;
    value: string | number;
    change?: string;
    trend?: 'up' | 'down' | 'neutral';
  }>;
  charts: Array<{
    type: 'bar' | 'pie' | 'donut' | 'line' | 'scatter' | 'heatmap';
    title: string;
    data: any[];
    options?: any;
  }>;
  distribution?: Array<{
    label: string;
    value: number;
    percentage?: number;
  }>;
  insights: string[];
}

export interface UniversalInsightsResponse {
  success: boolean;
  insights: {
    tabs: DynamicTab[];
    summary: {
      total_entities: number;
      total_metrics: number;
      data_quality: string;
    };
  };
  message: string;
}

export interface SchemaAnalysis {
  success: boolean;
  schema: {
    [schemaName: string]: {
      [tableName: string]: {
        columns: Array<{
          name: string;
          type: string;
          nullable?: boolean;
        }>;
        row_count: number;
        entity_type: string;
        data_patterns: any;
      };
    };
  };
  entity_count: number;
  message: string;
}

class UniversalInsightsService {
  async generateInsights(
    connectionId: string,
    queryResult?: any[]
  ): Promise<UniversalInsightsResponse> {
    const request: UniversalInsightsRequest = {
      connection_id: connectionId,
      query_result: queryResult,
      analysis_type: 'auto'
    };

    const response = await api.post('/universal-insights/analyze', request);
    return response.data;
  }

  async analyzeSchema(connectionId: string): Promise<SchemaAnalysis> {
    const response = await api.get(`/universal-insights/schema/${connectionId}`);
    return response.data;
  }

  async generateVisualizations(
    connectionId: string,
    queryResult: any[]
  ): Promise<any> {
    const request = {
      connection_id: connectionId,
      query_result: queryResult
    };

    const response = await api.post('/universal-insights/visualize', request);
    return response.data;
  }

  detectEntityType(columns: string[]): string {
    const columnLower = columns.map(c => c.toLowerCase()).join(' ');
    
    if (columnLower.includes('customer') || columnLower.includes('user') || columnLower.includes('email')) {
      return 'users';
    }
    if (columnLower.includes('product') || columnLower.includes('item') || columnLower.includes('sku')) {
      return 'products';
    }
    if (columnLower.includes('order') || columnLower.includes('sale') || columnLower.includes('transaction')) {
      return 'transactions';
    }
    if (columnLower.includes('department') || columnLower.includes('category') || columnLower.includes('group')) {
      return 'categories';
    }
    
    return 'general';
  }

  generateChartConfig(data: any[], columns: string[]): any {
    if (!data || data.length === 0) return null;

    const firstRow = data[0];
    const charts = [];

    for (const [key, value] of Object.entries(firstRow)) {
      if (typeof value === 'number') {
        charts.push({
          type: 'bar',
          title: `${key} Distribution`,
          dataKey: key,
          aggregation: 'sum'
        });
      } else if (typeof value === 'string') {
        const uniqueValues = new Set(data.map(row => row[key])).size;
        if (uniqueValues <= 10) {
          charts.push({
            type: 'pie',
            title: `${key} Breakdown`,
            dataKey: key,
            aggregation: 'count'
          });
        }
      }
    }

    return charts;
  }

  formatDataForChart(
    data: any[],
    chartType: string,
    dataKey: string,
    aggregation: string = 'count'
  ): any[] {
    if (chartType === 'pie' || chartType === 'donut') {
      const grouped = data.reduce((acc, row) => {
        const key = row[dataKey] || 'Unknown';
        acc[key] = (acc[key] || 0) + 1;
        return acc;
      }, {});

      return Object.entries(grouped)
        .map(([label, value]) => ({
          label,
          value,
          percentage: (value as number / data.length) * 100
        }))
        .sort((a, b) => b.value - a.value)
        .slice(0, 10); // Top 10 items
    }

    if (chartType === 'bar') {
      if (aggregation === 'sum' || aggregation === 'avg') {
        const grouped = data.reduce((acc, row) => {
          const key = row[dataKey];
          if (typeof key === 'number') {
            acc.push({ label: `Item ${acc.length + 1}`, value: key });
          }
          return acc;
        }, []);

        return grouped.slice(0, 20); // Limit to 20 items
      }
    }

    return data.slice(0, 20);
  }
}

export const universalInsightsService = new UniversalInsightsService();