import api from './api';

export interface DatabaseConnection {
  id: string;
  tenant_id: string | null;
  name: string;
  database_type: 'postgresql' | 'mysql' | 'sqlite' | 'mssql' | 'oracle';
  host: string;
  port: number;
  database_name: string;
  username: string;
  is_active: boolean;
  status: string;
  last_scan_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface CreateConnectionRequest {
  name: string;
  database_type: 'postgresql' | 'mysql' | 'sqlite' | 'mssql' | 'oracle';
  host: string;
  port: number;
  database_name: string;
  username: string;
  password: string;
  ssl_enabled?: boolean;
}

export interface TestConnectionRequest {
  database_type: 'postgresql' | 'mysql' | 'sqlite' | 'mssql' | 'oracle';
  host: string;
  port: number;
  database_name: string;
  username: string;
  password: string;
  ssl_enabled?: boolean;
}

export interface TestConnectionResponse {
  success: boolean;
  message: string;
  connection_time_ms?: number;
}

export class ConnectionService {
  async getConnections(): Promise<DatabaseConnection[]> {
    const response = await api.get('/connections');
    return response.data;
  }

  async getConnection(connectionId: string): Promise<DatabaseConnection> {
    const response = await api.get(`/connections/${connectionId}`);
    return response.data;
  }

  async createConnection(data: CreateConnectionRequest): Promise<DatabaseConnection> {
    const response = await api.post('/connections', data);
    return response.data;
  }

  async updateConnection(connectionId: string, data: Partial<CreateConnectionRequest>): Promise<DatabaseConnection> {
    const response = await api.put(`/connections/${connectionId}`, data);
    return response.data;
  }

  async deleteConnection(connectionId: string): Promise<void> {
    await api.delete(`/connections/${connectionId}`);
  }

  async testConnection(data: TestConnectionRequest): Promise<TestConnectionResponse> {
    const response = await api.post('/connections/test', data);
    return response.data;
  }

  async testExistingConnection(connectionId: string): Promise<TestConnectionResponse> {
    const response = await api.post(`/connections/${connectionId}/test`);
    return response.data;
  }

  async toggleConnectionStatus(connectionId: string, isActive: boolean): Promise<DatabaseConnection> {
    if (!connectionId || connectionId === 'undefined') {
      throw new Error('Invalid connection ID provided');
    }
    const response = await api.patch(`/connections/${connectionId}/status`);
    return response.data;
  }

  async getConnectionSchemas(connectionId: string): Promise<any> {
    const response = await api.get(`/connections/${connectionId}/schema`);
    return response.data;
  }

  async getTableSampleData(connectionId: string, schemaName: string, tableName: string, limit: number = 5): Promise<any> {
    const response = await api.get(`/connections/${connectionId}/tables/${schemaName}/${tableName}/sample?limit=${limit}`);
    return response.data;
  }
}

export const connectionService = new ConnectionService();