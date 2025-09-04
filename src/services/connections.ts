import api from './api';

export interface DatabaseConnection {
  id: string;
  tenant_id: string | null;
  name: string;
  database_type: 'postgresql' | 'mysql' | 'sqlite' | 'mssql' | 'oracle' | 'supabase' | 'excel' | 'mongodb';
  host?: string;
  port?: number;
  database_name?: string;
  username?: string;
  is_active: boolean;
  status: string;
  last_scan_at: string | null;
  created_at: string;
  updated_at: string;
  supabase_url?: string;
  supabase_key?: string;
  excel_file_name?: string;
  excel_file_size?: number;
  mongodb_connection_string?: string;
  mongodb_auth_database?: string;
}

export interface CreateConnectionRequest {
  name: string;
  database_type: 'postgresql' | 'mysql' | 'sqlite' | 'mssql' | 'oracle' | 'supabase' | 'excel' | 'mongodb';
  host?: string;
  port?: number;
  database_name?: string;
  username?: string;
  password?: string;
  ssl_enabled?: boolean;
  supabase_url?: string;
  supabase_key?: string;
  excel_file?: File;
  mongodb_connection_string?: string;
  mongodb_auth_database?: string;
}

export interface TestConnectionRequest {
  database_type: 'postgresql' | 'mysql' | 'sqlite' | 'mssql' | 'oracle' | 'supabase' | 'excel' | 'mongodb';
  host?: string;
  port?: number;
  database_name?: string;
  username?: string;
  password?: string;
  ssl_enabled?: boolean;
  supabase_url?: string;
  supabase_key?: string;
  excel_file?: File;
  mongodb_connection_string?: string;
  mongodb_auth_database?: string;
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
    if (data.database_type === 'excel' && data.excel_file) {
      const formData = new FormData();
      formData.append('name', data.name);
      formData.append('database_type', data.database_type);
      formData.append('excel_file', data.excel_file);
      const response = await api.post('/connections', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      return response.data;
    } else {
      const response = await api.post('/connections', data);
      return response.data;
    }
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

  async downloadExcelFile(connectionId: string): Promise<void> {
    const response = await api.get(`/connections/${connectionId}/download`, {
      responseType: 'blob'
    });
    
    const blob = new Blob([response.data], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' });
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `connection_${connectionId}.xlsx`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    window.URL.revokeObjectURL(url);
  }

  async testSupabaseConnection(url: string, key: string): Promise<TestConnectionResponse> {
    const response = await api.post('/connections/test-supabase', { url, key });
    return response.data;
  }
}

export const connectionService = new ConnectionService();