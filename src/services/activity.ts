import api from './api';

export interface Activity {
  id: string;
  tenant_id: string | null;
  user_id: string | null;
  activity_type: string;
  activity_title: string;
  activity_description: string | null;
  metadata: any;
  ip_address: string | null;
  user_agent: string | null;
  created_at: string;
  relative_time: string;
  icon: string;
  color: string;
  user_name?: string;
  user_email?: string;
}

export interface ActivityStats {
  total_activities: number;
  activities_by_type: Record<string, number>;
  most_active_users: Array<{
    user_id: string;
    activity_count: number;
  }>;
  period_days: number;
  daily_average: number;
}

export const activityService = {
  async getRecentActivities(limit = 20, offset = 0, activityType?: string): Promise<Activity[]> {
    const params = new URLSearchParams({
      limit: limit.toString(),
      offset: offset.toString(),
    });
    
    if (activityType) {
      params.append('activity_type', activityType);
    }
    
    const response = await api.get(`/activities/recent?${params}`);
    return response.data;
  },

  async getDashboardActivities(limit = 10): Promise<Activity[]> {
    const response = await api.get(`/activities/dashboard?limit=${limit}`);
    return response.data;
  },

  async getActivityStats(days = 30): Promise<ActivityStats> {
    const response = await api.get(`/activities/stats?days=${days}`);
    return response.data;
  },

  async getActivityTypes(): Promise<string[]> {
    const response = await api.get('/activities/types');
    return response.data;
  },

  async getMyActivities(limit = 20, offset = 0): Promise<Activity[]> {
    const params = new URLSearchParams({
      limit: limit.toString(),
      offset: offset.toString(),
    });
    
    const response = await api.get(`/activities/my-activities?${params}`);
    return response.data;
  },

  async cleanupOldActivities(days = 90): Promise<{ message: string; count: number; days: number }> {
    const response = await api.delete(`/activities/cleanup?days=${days}`);
    return response.data;
  },

  // Helper function to get icon component name for Lucide React
  getIconComponent(activity: Activity): string {
    const iconMap: Record<string, string> = {
      'UserPlus': 'UserPlus',
      'LogIn': 'LogIn',
      'LogOut': 'LogOut',
      'UserCheck': 'UserCheck',
      'UserX': 'UserX',
      'Shield': 'Shield',
      'Database': 'Database',
      'Activity': 'Activity',
      'BarChart3': 'BarChart3',
      'AlertCircle': 'AlertCircle',
      'Building2': 'Building2',
      'Settings': 'Settings',
      'Download': 'Download',
      'Upload': 'Upload',
      'AlertTriangle': 'AlertTriangle',
      'Wrench': 'Wrench',
    };
    
    return iconMap[activity.icon] || 'Activity';
  },

  // Helper function to get color classes for Tailwind
  getColorClasses(color: string, theme: string = 'light'): { bg: string; text: string; border: string } {
    const colorMap: Record<string, Record<string, { bg: string; text: string; border: string }>> = {
      light: {
        blue: {
          bg: 'bg-blue-50',
          text: 'text-blue-600',
          border: 'border-blue-200'
        },
        green: {
          bg: 'bg-green-50',
          text: 'text-green-600',
          border: 'border-green-200'
        },
        red: {
          bg: 'bg-red-50',
          text: 'text-red-600',
          border: 'border-red-200'
        },
        purple: {
          bg: 'bg-purple-50',
          text: 'text-purple-600',
          border: 'border-purple-200'
        },
        orange: {
          bg: 'bg-orange-50',
          text: 'text-orange-600',
          border: 'border-orange-200'
        },
        gray: {
          bg: 'bg-gray-50',
          text: 'text-gray-800',
          border: 'border-gray-200'
        }
      },
      dark: {
        blue: {
          bg: 'bg-blue-900/30',
          text: 'text-blue-200',
          border: 'border-blue-500/30'
        },
        green: {
          bg: 'bg-green-900/30',
          text: 'text-green-200',
          border: 'border-green-500/30'
        },
        red: {
          bg: 'bg-red-900/30',
          text: 'text-red-200',
          border: 'border-red-500/30'
        },
        purple: {
          bg: 'bg-purple-900/30',
          text: 'text-purple-200',
          border: 'border-purple-500/30'
        },
        orange: {
          bg: 'bg-orange-900/30',
          text: 'text-orange-200',
          border: 'border-orange-500/30'
        },
        gray: {
          bg: 'bg-gray-700/50',
          text: 'text-white',
          border: 'border-gray-600'
        }
      },
      cosmic: {
        blue: {
          bg: 'bg-cyan-900/30',
          text: 'text-cyan-200',
          border: 'border-cyan-500/30'
        },
        green: {
          bg: 'bg-emerald-900/30',
          text: 'text-emerald-200',
          border: 'border-emerald-500/30'
        },
        red: {
          bg: 'bg-red-900/30',
          text: 'text-red-200',
          border: 'border-red-500/30'
        },
        purple: {
          bg: 'bg-purple-900/30',
          text: 'text-purple-200',
          border: 'border-purple-500/30'
        },
        orange: {
          bg: 'bg-orange-900/30',
          text: 'text-orange-200',
          border: 'border-orange-500/30'
        },
        gray: {
          bg: 'bg-gray-800/50',
          text: 'text-cyan-200',
          border: 'border-cyan-500/30'
        }
      }
    };
    
    return colorMap[theme]?.[color] || colorMap.light.gray;
  }
};