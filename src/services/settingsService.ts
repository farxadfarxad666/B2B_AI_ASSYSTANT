import api from './api';

export interface SettingsCategory {
  name: string;
  display_name: string;
  description: string;
  icon: string;
}

export interface SettingsResponse {
  id: string;
  level: 'user' | 'tenant' | 'system';
  entity_id: string;
  category: string;
  settings_data: Record<string, any>;
  is_active: boolean;
  is_inherited: boolean;
  created_at: string;
  updated_at: string;
  version: number;
}

export interface SettingsHistory {
  id: string;
  settings_id: string;
  old_value: Record<string, any>;
  new_value: Record<string, any>;
  changed_by: string;
  change_reason?: string;
  created_at: string;
  changes: Record<string, any>;
}

export interface SettingsSummary {
  total_categories: number;
  configured_categories: number;
  last_updated?: string;
  compliance_status: Record<string, string>;
  critical_settings: Record<string, any>;
  recommendations: string[];
}

class SettingsService {
  private baseUrl = '/settings';

  async getSettings(level: 'user' | 'tenant' | 'system', category?: string): Promise<Record<string, any>> {
    try {
      const endpoint = `${this.baseUrl}/${level}`;
      const params = category ? { category } : {};
      const response = await api.get(endpoint, { params });
      return response.data;
    } catch (error) {
      console.error('Failed to get settings:', error);
      throw error;
    }
  }

  async updateSettings(
    level: 'user' | 'tenant' | 'system', 
    category: string, 
    settings: Record<string, any>
  ): Promise<SettingsResponse> {
    try {
      const endpoint = `${this.baseUrl}/${level}/${category}`;
      const response = await api.put(endpoint, { settings_data: settings });
      return response.data;
    } catch (error) {
      console.error('Failed to update settings:', error);
      throw error;
    }
  }

  async resetToDefaults(
    level: 'user' | 'tenant' | 'system',
    category: string
  ): Promise<SettingsResponse> {
    try {
      const endpoint = `${this.baseUrl}/reset/${level}/${category}`;
      const response = await api.post(endpoint);
      return response.data;
    } catch (error) {
      console.error('Failed to reset settings:', error);
      throw error;
    }
  }

  async getCategories(): Promise<SettingsCategory[]> {
    try {
      const response = await api.get(`${this.baseUrl}/categories`);
      return response.data;
    } catch (error) {
      console.error('Failed to get categories:', error);
      throw error;
    }
  }

  async getHistory(settingsId: string, limit: number = 50): Promise<SettingsHistory[]> {
    try {
      const response = await api.get(`${this.baseUrl}/history/${settingsId}`, {
        params: { limit }
      });
      return response.data;
    } catch (error) {
      console.error('Failed to get settings history:', error);
      throw error;
    }
  }

  async rollback(settingsId: string, version: number): Promise<SettingsResponse> {
    try {
      const response = await api.post(`${this.baseUrl}/rollback/${settingsId}/${version}`);
      return response.data;
    } catch (error) {
      console.error('Failed to rollback settings:', error);
      throw error;
    }
  }

  async getSummary(): Promise<SettingsSummary> {
    try {
      const response = await api.get(`${this.baseUrl}/summary`);
      return response.data;
    } catch (error) {
      console.error('Failed to get settings summary:', error);
      throw error;
    }
  }

  async exportSettings(
    level: 'user' | 'tenant' | 'system',
    format: 'json' | 'yaml' = 'json',
    includeDefaults: boolean = false
  ): Promise<any> {
    try {
      const response = await api.post(`${this.baseUrl}/export`, {
        level,
        format,
        include_defaults: includeDefaults
      });
      return response.data;
    } catch (error) {
      console.error('Failed to export settings:', error);
      throw error;
    }
  }

  async importSettings(
    level: 'user' | 'tenant' | 'system',
    data: string,
    format: 'json' | 'yaml' = 'json',
    merge: boolean = true
  ): Promise<any> {
    try {
      const response = await api.post(`${this.baseUrl}/import`, {
        level,
        data,
        format,
        merge
      });
      return response.data;
    } catch (error) {
      console.error('Failed to import settings:', error);
      throw error;
    }
  }

  async copySettings(
    sourceEntityId: string,
    targetEntityId: string,
    level: 'user' | 'tenant' | 'system',
    categories?: string[]
  ): Promise<any> {
    try {
      const response = await api.post(`${this.baseUrl}/copy`, {
        source_entity_id: sourceEntityId,
        target_entity_id: targetEntityId,
        level,
        categories
      });
      return response.data;
    } catch (error) {
      console.error('Failed to copy settings:', error);
      throw error;
    }
  }
}

export default new SettingsService();