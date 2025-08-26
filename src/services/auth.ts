import api from './api';

export interface User {
  id: string;
  tenant_id: string | null;  // null for super_admin
  email: string;
  full_name?: string;
  role: string;
  is_active: boolean;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface LoginResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  user_id: string;
  tenant_id: string | null;  // null for super_admin
  email: string;
  full_name?: string;
  role: string;
}

export interface RegisterRequest {
  tenant_id: string;
  email: string;
  password: string;
  full_name: string;
  role?: string;
}

export class AuthService {
  async login(credentials: LoginRequest): Promise<LoginResponse> {
    const response = await api.post('/auth/login', credentials);
    const data = response.data;
    
    // Store tokens and user info
    localStorage.setItem('access_token', data.access_token);
    localStorage.setItem('refresh_token', data.refresh_token);
    localStorage.setItem('user', JSON.stringify({
      id: data.user_id,
      tenant_id: data.tenant_id,
      email: data.email,
      full_name: data.full_name,
      role: data.role,
      is_active: true
    }));
    
    return data;
  }

  async register(userData: RegisterRequest): Promise<User> {
    const response = await api.post('/auth/register', userData);
    return response.data;
  }

  async logout(): Promise<void> {
    const refreshToken = localStorage.getItem('refresh_token');
    
    if (refreshToken) {
      try {
        await api.post('/auth/logout', { refresh_token: refreshToken });
      } catch (error) {
        console.warn('Logout request failed, but continuing with local cleanup');
      }
    }
    
    // Clear local storage
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    localStorage.removeItem('user');
  }

  async getCurrentUser(): Promise<User> {
    const response = await api.get('/auth/me');
    return response.data;
  }

  isAuthenticated(): boolean {
    const token = localStorage.getItem('access_token');
    const user = localStorage.getItem('user');
    return !!(token && user);
  }

  getUser(): User | null {
    const userStr = localStorage.getItem('user');
    return userStr ? JSON.parse(userStr) : null;
  }

  getToken(): string | null {
    return localStorage.getItem('access_token');
  }

  async changePassword(currentPassword: string, newPassword: string, logoutAllDevices = true): Promise<void> {
    await api.post('/auth/change-password', {
      current_password: currentPassword,
      new_password: newPassword,
      logout_all_devices: logoutAllDevices
    });
  }
}

export const authService = new AuthService();