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

export interface Dashboard {
  id: string;
  name: string;
  description?: string;
  tiles_count?: number;
  created_at?: string;
  is_public?: boolean;
}

export interface DashboardTile {
  dashboard_id: string;
  title: string;
  type: string;
  position_x: number;
  position_y: number;
  width: number;
  height: number;
  config: any;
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
  
  async getDashboards(): Promise<{ data: Dashboard[] }> {
    try {
      const collectionResponse = await api.post('/collections/ensure-personal');
      const collectionId = collectionResponse.data.collection_id;
      
      const response = await api.get(`/dashboards?collection_id=${collectionId}`);
      
      const dashboards = (response.data || []).map((d: any) => ({
        id: d.id,
        name: d.name,
        description: d.description || '',
        tiles_count: d.tiles_count || 0,
        created_at: d.created_at || new Date().toISOString()
      }));
      
      return { data: dashboards };
    } catch (error: any) {
      console.error('Failed to get dashboards:', error);
      if (error.response?.data) {
        console.error('Error details:', error.response.data);
      }
      return { data: [] };
    }
  }
  
  async createDashboard(data: { name: string; description: string; is_public: boolean }): Promise<Dashboard> {
    try {
      const collectionResponse = await api.post('/collections/ensure-personal');
      const collectionId = collectionResponse.data.collection_id;
      
      const response = await api.post('/dashboards', {
        name: data.name,
        collection_id: collectionId
      });
      
      return {
        id: response.data.id,
        name: response.data.name,
        description: data.description || '',
        tiles_count: 0,
        created_at: response.data.created_at || new Date().toISOString()
      };
    } catch (error: any) {
      console.error('Failed to create dashboard:', error);
      if (error.response?.data) {
        console.error('Create dashboard error details:', error.response.data);
      }
      throw error;
    }
  }
  
  async addTile(dashboardId: string, tileData: DashboardTile): Promise<any> {
    try {
      const collectionResponse = await api.post('/collections/ensure-personal');
      const collectionId = collectionResponse.data.collection_id;
      
      const cardResponse = await api.post('/cards', {
        name: tileData.title,
        collection_id: collectionId,
        datasource_id: 'insights',  // Use 'insights' as datasource for AI-generated content
        sql: '', // Leave SQL empty
        params: {},
        viz_spec: tileData.config.insights_data || tileData.config, // Store the full insights data in viz_spec
        nl_prompt: tileData.title
      });
      
      const cardId = cardResponse.data.id;
      
      const response = await api.post(`/dashboards/${dashboardId}/tiles`, {
        card_id: cardId,
        layout: {
          w: tileData.width || 6,
          h: tileData.height || 8,
          x: tileData.position_x || 0,
          y: tileData.position_y || 0
        }
      });
      
      return response.data;
    } catch (error) {
      console.error('Failed to add tile to dashboard:', error);
      throw error;
    }
  }
}

export const dashboardService = new DashboardService();