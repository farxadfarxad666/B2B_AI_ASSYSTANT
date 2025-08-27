import api from './api';

export interface InsightMetric {
  name: string;
  value: string | number;
  percentage_change?: number;
  trend: string;
  category: string;
  description: string;
}

export interface DepartmentInsights {
  total_departments: number;
  total_employees: number;
  total_payroll: number;
  breakdown: Array<{
    department: string;
    employee_count: number;
    employee_percentage: number;
    avg_hourly_rate: number;
    total_payroll: number;
    payroll_percentage: number;
  }>;
  insights: string[];
}

export interface CustomerInsights {
  total_customers: number;
  total_revenue: number;
  total_orders: number;
  avg_order_value: number;
  high_value_customers: number;
  top_customers: Array<{
    name: string;
    count?: number;
    percentage?: number;
  }>;
  metrics: {
    person_types?: number;
    largest_group_percentage?: number;
  };
  insights: string[];
}

export interface SalesInsights {
  total_revenue: number;
  monthly_trends: Array<{
    period: string;
    revenue: number;
    orders: number;
    customers: number;
    avg_order_value: number;
  }>;
  growth_rate: number;
  best_month?: {
    period: string;
    revenue: number;
    orders: number;
    customers: number;
    avg_order_value: number;
  };
  product_categories?: Array<{
    category: string;
    product_count: number;
    percentage: number;
  }>;
  metrics: {
    total_products: number;
    avg_list_price: number;
    avg_cost: number;
    profit_margin: number;
  };
  insights: string[];
}

export interface ChartData {
  id: string;
  title: string;
  type: 'doughnut' | 'bar' | 'line';
  data: Array<{
    name: string;
    value: number;
    percentage?: number;
    list_price?: number;
    cost?: number;
    margin?: number;
  }>;
  description: string;
}

export interface DynamicInsightsResponse {
  success: boolean;
  message: string;
  data: {
    title: string;
    summary: string;
    key_metrics: InsightMetric[];
    departments: DepartmentInsights;
    customers: CustomerInsights;
    sales: SalesInsights;
    charts: ChartData[];
    recommendations: string[];
    generated_at: string;
  };
}

export interface InsightsRequest {
  query: string;
  data?: any[];
}

class InsightsService {
  async getDynamicInsights(connectionId: string, request: InsightsRequest): Promise<DynamicInsightsResponse> {
    const response = await api.post(`/dashboards/insights/${connectionId}`, request);
    return response.data;
  }

  async getDynamicInsightsFromQuery(connectionId: string, userQuery: string): Promise<DynamicInsightsResponse> {
    return this.getDynamicInsights(connectionId, {
      query: userQuery,
      data: []
    });
  }
}

export const insightsService = new InsightsService();