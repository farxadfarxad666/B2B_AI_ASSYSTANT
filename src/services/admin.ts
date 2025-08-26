import api from './api';

export interface AdminStats {
  total_users: number;
  active_users: number;
  total_tenants: number;
  active_tenants: number;
  total_connections: number;
  active_connections: number;
  total_queries: number;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  skip: number;
  limit: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface AdminUser {
  id: string;
  email: string;
  full_name: string | null;
  role: string;
  is_active: boolean;
  tenant_id: string;
  tenant?: {
    id: string;
    name: string;
    is_active: boolean;
  };
  last_login: string | null;
  created_at: string;
  updated_at: string;
}

export interface AdminTenant {
  id: string;
  name: string;
  description: string | null;
  plan: string;
  settings: string | null;
  is_active: boolean;
  created_by: string | null;
  created_at: string;
  updated_at: string;
}

export interface AdminConnection {
  id: string;
  tenant_id: string;
  tenant?: {
    id: string;
    name: string;
    is_active: boolean;
  };
  name: string;
  connection_type: string;
  database_type: string;
  host: string;
  port: number;
  database_name: string;
  username: string;
  schema_name: string | null;
  ssl_mode: string;
  is_active: boolean;
  last_scan_at: string | null;
  status: string;
  error_message: string | null;
  created_at: string;
  updated_at: string;
}

export interface AdminQuery {
  id: string;
  tenant_id: string;
  user_id: string;
  tenant?: {
    id: string;
    name: string;
    is_active: boolean;
  };
  user?: {
    id: string;
    email: string;
    full_name: string | null;
  };
  connection_id: string | null;
  question: string;
  query_text: string | null;
  generated_sql: string | null;
  status: string;
  execution_time_ms: number | null;
  error_message: string | null;
  created_at: string;
  updated_at: string;
}

export interface CreateUserRequest {
  email: string;
  full_name: string;
  password: string;
  role: string;
  tenant_id: string;
  is_active: boolean;
}

export interface UpdateUserRequest {
  email?: string;
  full_name?: string;
  password?: string;
  role?: string;
  tenant_id?: string;
  is_active?: boolean;
}

export interface CreateTenantRequest {
  name: string;
  description?: string;
  plan?: string;
  settings?: string;
  is_active?: boolean;
}

export interface UpdateTenantRequest {
  name?: string;
  description?: string;
  plan?: string;
  settings?: string;
  is_active?: boolean;
}

class AdminService {
  private baseUrl = '/admin';  // api.ts already includes /api/v1

  async getStats(): Promise<AdminStats> {
    const response = await api.get(`${this.baseUrl}/stats`);
    return response.data;
  }

  // User Management
  async getUsers(params?: string): Promise<PaginatedResponse<AdminUser>> {
    const url = params ? `${this.baseUrl}/users?${params}` : `${this.baseUrl}/users`;
    const response = await api.get(url);
    return response.data;
  }

  async getUser(userId: string): Promise<AdminUser> {
    const response = await api.get(`${this.baseUrl}/users/${userId}`);
    return response.data;
  }

  async createUser(userData: CreateUserRequest): Promise<AdminUser> {
    const response = await api.post(`${this.baseUrl}/users`, userData);
    return response.data;
  }

  async updateUser(userId: string, userData: UpdateUserRequest): Promise<AdminUser> {
    const response = await api.put(`${this.baseUrl}/users/${userId}`, userData);
    return response.data;
  }

  async deleteUser(userId: string): Promise<void> {
    await api.delete(`${this.baseUrl}/users/${userId}`);
  }

  // Tenant Management
  async getTenants(params?: string): Promise<PaginatedResponse<AdminTenant>> {
    const url = params ? `${this.baseUrl}/tenants?${params}` : `${this.baseUrl}/tenants`;
    const response = await api.get(url);
    return response.data;
  }

  async getTenant(tenantId: string): Promise<AdminTenant> {
    const response = await api.get(`${this.baseUrl}/tenants/${tenantId}`);
    return response.data;
  }

  async createTenant(tenantData: CreateTenantRequest): Promise<AdminTenant> {
    const response = await api.post(`${this.baseUrl}/tenants`, tenantData);
    return response.data;
  }

  async updateTenant(tenantId: string, tenantData: UpdateTenantRequest): Promise<AdminTenant> {
    const response = await api.put(`${this.baseUrl}/tenants/${tenantId}`, tenantData);
    return response.data;
  }

  async deleteTenant(tenantId: string): Promise<void> {
    await api.delete(`${this.baseUrl}/tenants/${tenantId}`);
  }

  // Connection Management
  async getConnections(params?: string): Promise<PaginatedResponse<AdminConnection>> {
    const url = params ? `${this.baseUrl}/connections?${params}` : `${this.baseUrl}/connections`;
    const response = await api.get(url);
    return response.data;
  }

  // Query History
  async getQueries(params?: string): Promise<PaginatedResponse<AdminQuery>> {
    const url = params ? `${this.baseUrl}/queries?${params}` : `${this.baseUrl}/queries`;
    const response = await api.get(url);
    return response.data;
  }

  // Bulk Operations
  async bulkUpdateUsers(userIds: string[], action: string): Promise<any> {
    const response = await api.post(`${this.baseUrl}/users/bulk`, {
      user_ids: userIds,
      action
    });
    return response.data;
  }

  // System Operations
  async exportUsers(): Promise<Blob> {
    const response = await api.get(`${this.baseUrl}/export/users`, {
      responseType: 'blob'
    });
    return response.data;
  }

  async exportTenants(): Promise<Blob> {
    const response = await api.get(`${this.baseUrl}/export/tenants`, {
      responseType: 'blob'
    });
    return response.data;
  }

  // Activity Logs (future implementation)
  async getActivityLogs(params?: string): Promise<any> {
    const url = params ? `${this.baseUrl}/logs?${params}` : `${this.baseUrl}/logs`;
    const response = await api.get(url);
    return response.data;
  }
}

export const adminService = new AdminService();