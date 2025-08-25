import api from './api';

export interface DatabaseConnection {
  id: string;
  tenant_id: string;
  name: string;
  database_type: 'postgresql' | 'mysql' | 'sqlite' | 'mssql' | 'oracle';
  host: string;
  port: number;
  database_name: string;
  username: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  last_connected_at?: string;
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

  async toggleConnectionStatus(connectionId: string, isActive: boolean): Promise<DatabaseConnection> {
    const response = await api.patch(`/connections/${connectionId}/status`, { is_active: isActive });
    return response.data;
  }

  async getConnectionSchemas(connectionId: string): Promise<any> {
    const response = await api.get(`/connections/${connectionId}/schemas`);
    return response.data;
  }
}

export const connectionService = new ConnectionService();