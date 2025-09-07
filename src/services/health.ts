import api from './api';

export interface ServiceHealth {
  status: 'healthy' | 'unhealthy' | 'degraded' | 'unavailable' | 'error';
  response_time_ms?: number;
  error?: string;
  details: Record<string, any>;
}

export interface SystemHealth {
  status: 'healthy' | 'unhealthy' | 'degraded' | 'error';
  message: string;
  timestamp: string;
  services: {
    database?: ServiceHealth;
    redis?: ServiceHealth;
    api?: ServiceHealth;
  };
}

export const healthService = {
  async getSystemHealth(): Promise<SystemHealth> {
    const response = await api.get('/system/health');
    return response.data;
  },

  // Helper function to get status color
  getStatusColor(status: string): { bg: string; text: string; border: string } {
    switch (status) {
      case 'healthy':
        return {
          bg: 'bg-green-50',
          text: 'text-green-700',
          border: 'border-green-200'
        };
      case 'degraded':
        return {
          bg: 'bg-yellow-50',
          text: 'text-yellow-700',
          border: 'border-yellow-200'
        };
      case 'unhealthy':
      case 'error':
        return {
          bg: 'bg-red-50',
          text: 'text-red-700',
          border: 'border-red-200'
        };
      case 'unavailable':
        return {
          bg: 'bg-gray-50',
          text: 'text-gray-700',
          border: 'border-gray-200'
        };
      default:
        return {
          bg: 'bg-gray-50',
          text: 'text-gray-700',
          border: 'border-gray-200'
        };
    }
  },

  // Helper function to get status icon
  getStatusIcon(status: string): string {
    switch (status) {
      case 'healthy':
        return 'CheckCircle';
      case 'degraded':
        return 'AlertCircle';
      case 'unhealthy':
      case 'error':
        return 'XCircle';
      case 'unavailable':
        return 'MinusCircle';
      default:
        return 'HelpCircle';
    }
  },

  // Helper function to format uptime
  formatUptime(seconds: number): string {
    const days = Math.floor(seconds / 86400);
    const hours = Math.floor((seconds % 86400) / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);

    if (days > 0) {
      return `${days}d ${hours}h`;
    } else if (hours > 0) {
      return `${hours}h ${minutes}m`;
    } else {
      return `${minutes}m`;
    }
  },

  // Helper function to format bytes
  formatBytes(bytes: number): string {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return `${parseFloat((bytes / Math.pow(k, i)).toFixed(2))} ${sizes[i]}`;
  }
};