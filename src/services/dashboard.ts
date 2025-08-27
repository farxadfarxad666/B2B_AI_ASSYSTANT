import api from './api';

export interface DashboardMetric {
  title: string;
  value: string;
  change: string;
  trend: string;
  color: string;
}

export interface DashboardChart {
  type: string;
  title: string;
  data: any[];
  insight: string;
  color: string;
}

export interface BusinessDashboard {
  id: string;
  name: string;
  description: string;
  insights: string[];
  metrics: DashboardMetric[];
  charts: DashboardChart[];
}

export interface AllDashboardsResponse {
  sales: BusinessDashboard;
  customer: BusinessDashboard;
  operations: BusinessDashboard;
}

class DashboardService {
  async getSalesDashboard(connectionId: string): Promise<BusinessDashboard> {
    const response = await api.get(`/dashboards/sales/${connectionId}`);
    return response.data.data;
  }

  async getCustomerDashboard(connectionId: string): Promise<BusinessDashboard> {
    const response = await api.get(`/dashboards/customer/${connectionId}`);
    return response.data.data;
  }

  async getOperationsDashboard(connectionId: string): Promise<BusinessDashboard> {
    const response = await api.get(`/dashboards/operations/${connectionId}`);
    return response.data.data;
  }

  async getAllDashboards(connectionId: string): Promise<AllDashboardsResponse> {
    const response = await api.get(`/dashboards/all/${connectionId}`);
    return response.data.data;
  }
}

export const dashboardService = new DashboardService();