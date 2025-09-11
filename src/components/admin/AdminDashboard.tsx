import React, { useEffect, useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '../ui/card';
import { Button } from '../ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../ui/tabs';
import { Badge } from '../ui/badge';
import { 
  Users, 
  Building2, 
  Database, 
  Activity,
  UserPlus,
  Plus,
  Settings,
  Shield,
  TrendingUp,
  Crown,
  BarChart3,
  Zap,
  Clock,
  LogIn,
  LogOut,
  UserCheck,
  UserX,
  Download,
  Upload,
  AlertCircle,
  AlertTriangle,
  Wrench
} from 'lucide-react';
import { UserManagement } from './UserManagement';
import { TenantManagement } from './TenantManagement';
import { ConnectionManagement } from './ConnectionManagement';
import { QueryHistory } from './QueryHistory';
import { AllActivities } from './AllActivities';
import { adminService } from '../../services/admin';
import { activityService, Activity as ActivityType } from '../../services/activity';
import { healthService, SystemHealth } from '../../services/health';
import { useAuth } from '../../contexts/AuthContext';
import { useLanguage } from '../../contexts/LanguageContext';
import { useTheme } from '../../contexts/ThemeContext';

interface AdminStats {
  total_users: number;
  active_users: number;
  total_tenants: number;
  active_tenants: number;
  total_connections: number;
  active_connections: number;
  total_queries: number;
}

export const AdminDashboard: React.FC = () => {
  const [stats, setStats] = useState<AdminStats | null>(null);
  const [activities, setActivities] = useState<ActivityType[]>([]);
  const [health, setHealth] = useState<SystemHealth | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadingActivities, setLoadingActivities] = useState(true);
  const [loadingHealth, setLoadingHealth] = useState(true);
  const [activeTab, setActiveTab] = useState('overview');
  const { user } = useAuth();
  const { t } = useLanguage();
  const { resolvedTheme } = useTheme();
  const isSuperAdmin = user?.role === 'super_admin';

  useEffect(() => {
    loadStats();
    loadActivities();
    loadHealth();
  }, []);

  const loadStats = async () => {
    try {
      setLoading(true);
      const data = await adminService.getStats();
      setStats(data);
    } catch (error) {
      console.error('Error loading admin stats:', error);
    } finally {
      setLoading(false);
    }
  };

  const loadActivities = async () => {
    try {
      setLoadingActivities(true);
      const data = await activityService.getDashboardActivities(5);
      setActivities(data);
    } catch (error) {
      console.error('Error loading activities:', error);
    } finally {
      setLoadingActivities(false);
    }
  };

  const loadHealth = async () => {
    try {
      setLoadingHealth(true);
      const data = await healthService.getSystemHealth();
      setHealth(data);
    } catch (error) {
      console.error('Error loading system health:', error);
    } finally {
      setLoadingHealth(false);
    }
  };

  const getActivityIcon = (iconName: string) => {
    const iconMap: { [key: string]: any } = {
      'UserPlus': UserPlus,
      'LogIn': LogIn,
      'LogOut': LogOut,
      'UserCheck': UserCheck,
      'UserX': UserX,
      'Shield': Shield,
      'Database': Database,
      'Activity': Activity,
      'BarChart3': BarChart3,
      'AlertCircle': AlertCircle,
      'Building2': Building2,
      'Settings': Settings,
      'Download': Download,
      'Upload': Upload,
      'AlertTriangle': AlertTriangle,
      'Wrench': Wrench,
    };
    
    return iconMap[iconName] || Activity;
  };

  const translateActivityTitle = (title: string): string => {
    // Map common activity titles to translation keys
    const activityMap: { [key: string]: string } = {
      // User activities
      'User registered': 'admin.userRegistered',
      'User Registered': 'admin.userRegistered',
      'User logged in': 'admin.userLoggedIn',
      'User Login': 'admin.userLoggedIn',
      'User logged out': 'admin.userLoggedOut',
      'User Logout': 'admin.userLoggedOut',
      'User updated': 'admin.userUpdated',
      'User Updated': 'admin.userUpdated',
      'User deleted': 'admin.userDeleted',
      'User Deleted': 'admin.userDeleted',
      'Role Changed': 'admin.roleChanged',
      
      // Connection activities
      'Connection created': 'admin.connectionCreated',
      'Connection Added': 'admin.connectionAdded',
      'Connection updated': 'admin.connectionUpdated',
      'Connection Updated': 'admin.connectionUpdated',
      'Connection deleted': 'admin.connectionDeleted',
      'Connection Deleted': 'admin.connectionDeleted',
      'Connection tested': 'admin.connectionTested',
      'Connection Tested': 'admin.connectionTested',
      
      // Query activities
      'Query executed': 'admin.queryExecuted',
      'Query Executed': 'admin.queryExecuted',
      'Query failed': 'admin.queryFailed',
      'Query Failed': 'admin.queryFailed',
      'Query Milestone': 'admin.queryMilestone',
      
      // Organization/Tenant activities
      'Organization created': 'admin.organizationCreated',
      'Tenant Created': 'admin.tenantCreated',
      'Organization updated': 'admin.organizationUpdated',
      'Tenant Updated': 'admin.tenantUpdated',
      'Organization deleted': 'admin.organizationDeleted',
      'Tenant Deleted': 'admin.tenantDeleted',
      
      // Settings and system
      'Settings updated': 'admin.settingsUpdated',
      'Settings Changed': 'admin.settingsChanged',
      'User settings updated for general': 'admin.settingsUpdated',
      'Export Generated': 'admin.exportGenerated',
      'Import Completed': 'admin.importCompleted',
      'System Error': 'admin.systemError',
      'System Maintenance': 'admin.systemMaintenance',
    };
    
    // Check for exact match first
    const translationKey = activityMap[title];
    if (translationKey) {
      return t(translationKey);
    }
    
    // Pattern matching for dynamic titles
    if (title.includes('settings updated')) {
      return t('admin.settingsUpdated');
    }
    if (title.includes('User settings')) {
      return t('admin.settingsUpdated');
    }
    
    return title;
  };

  const translateActivityDescription = (description: string | null, email: string | null): string => {
    if (description) {
      // Check for common patterns and translate
      if (description.includes('created account') || description.includes('registered')) {
        return t('admin.createdAccount');
      } else if (description.includes('logged in') || description.includes('signed in')) {
        return t('admin.loggedInDesc');
      } else if (description.includes('logged out') || description.includes('signed out')) {
        return t('admin.loggedOutDesc');
      } else if (description.includes('executed query') || description.includes('ran query')) {
        return t('admin.executedQueryDesc');
      } else if (description.includes('created connection') || description.includes('added connection')) {
        return t('admin.createdConnectionDesc');
      } else if (description.includes('deleted connection') || description.includes('removed connection')) {
        return t('admin.deletedConnectionDesc');
      } else if (description.includes('updated connection')) {
        return t('admin.updatedConnectionDesc');
      } else if (description.includes('tested connection')) {
        return t('admin.testedConnectionDesc');
      } else if (description.includes('updated user') || description.includes('modified user')) {
        return t('admin.updatedUserDesc');
      } else if (description.includes('deleted user') || description.includes('removed user')) {
        return t('admin.deletedUserDesc');
      } else if (description.includes('changed role') || description.includes('updated role')) {
        return t('admin.changedRoleDesc');
      } else if (description.includes('created organization') || description.includes('created tenant')) {
        return t('admin.createdOrganizationDesc');
      } else if (description.includes('updated organization') || description.includes('updated tenant')) {
        return t('admin.updatedOrganizationDesc');
      } else if (description.includes('deleted organization') || description.includes('deleted tenant')) {
        return t('admin.deletedOrganizationDesc');
      } else if (description.includes('changed settings') || description.includes('updated settings')) {
        return t('admin.changedSettingsDesc');
      } else if (description.includes('exported') || description.includes('generated export')) {
        return t('admin.exportedDataDesc');
      } else if (description.includes('imported') || description.includes('completed import')) {
        return t('admin.importedDataDesc');
      } else if (description.includes('query failed') || description.includes('error in query')) {
        return t('admin.queryFailedDesc');
      } else if (description.includes('system error') || description.includes('error occurred')) {
        return t('admin.systemErrorDesc');
      } else if (description.includes('maintenance') || description.includes('system maintenance')) {
        return t('admin.systemMaintenanceDesc');
      }
      return description;
    }
    return email || t('admin.systemActivity');
  };

  const translateRelativeTime = (time: string): string => {
    // Simple translation for relative time
    const num = time.match(/\d+/)?.[0] || '';
    
    if (time === 'just now') {
      return t('time.justNow');
    } else if (time.includes('second')) {
      return `${num} ${t('time.secondsAgo')}`;
    } else if (time.includes('minute')) {
      return `${num} ${t('time.minutesAgo')}`;
    } else if (time.includes('hour')) {
      return `${num} ${t('time.hoursAgo')}`;
    } else if (time.includes('day')) {
      return `${num} ${t('time.daysAgo')}`;
    } else if (time.includes('week')) {
      return `${num} ${t('time.weeksAgo')}`;
    } else if (time.includes('month')) {
      return `${num} ${t('time.monthsAgo')}`;
    } else if (time.includes('year')) {
      return `${num} ${t('time.yearsAgo')}`;
    }
    return time;
  };

  const StatCard = ({ icon: Icon, title, value, subtitle, color = 'blue', trend }: {
    icon: any;
    title: string;
    value: number;
    subtitle: string;
    color?: 'blue' | 'green' | 'orange' | 'purple' | 'red';
    trend?: { value: string; direction: 'up' | 'down' };
  }) => {
    const getColorClasses = (colorType: string) => {
      if (resolvedTheme === 'cosmic') {
        const cosmicColors = {
          blue: 'from-cyan-400 to-cyan-600 text-cyan-300 bg-cyan-900/30 border-cyan-500/30',
          green: 'from-emerald-400 to-emerald-600 text-emerald-300 bg-emerald-900/30 border-emerald-500/30',
          orange: 'from-orange-400 to-orange-600 text-orange-300 bg-orange-900/30 border-orange-500/30',
          purple: 'from-purple-400 to-purple-600 text-purple-300 bg-purple-900/30 border-purple-500/30',
          red: 'from-red-400 to-red-600 text-red-300 bg-red-900/30 border-red-500/30'
        };
        return cosmicColors[colorType as keyof typeof cosmicColors] || cosmicColors.blue;
      } else if (resolvedTheme === 'dark') {
        const darkColors = {
          blue: 'from-blue-500 to-blue-600 text-blue-300 bg-blue-900/30 border-blue-500/30',
          green: 'from-green-500 to-green-600 text-green-300 bg-green-900/30 border-green-500/30',
          orange: 'from-orange-500 to-orange-600 text-orange-300 bg-orange-900/30 border-orange-500/30',
          purple: 'from-purple-500 to-purple-600 text-purple-300 bg-purple-900/30 border-purple-500/30',
          red: 'from-red-500 to-red-600 text-red-300 bg-red-900/30 border-red-500/30'
        };
        return darkColors[colorType as keyof typeof darkColors] || darkColors.blue;
      } else {
        const lightColors = {
          blue: 'from-blue-500 to-blue-600 text-blue-600 bg-blue-50 border-blue-200',
          green: 'from-green-500 to-green-600 text-green-600 bg-green-50 border-green-200',
          orange: 'from-orange-500 to-orange-600 text-orange-600 bg-orange-50 border-orange-200',
          purple: 'from-purple-500 to-purple-600 text-purple-600 bg-purple-50 border-purple-200',
          red: 'from-red-500 to-red-600 text-red-600 bg-red-50 border-red-200'
        };
        return lightColors[colorType as keyof typeof lightColors] || lightColors.blue;
      }
    };

    const colorClasses = getColorClasses(color);

    return (
      <Card className={`group hover:shadow-xl transition-all duration-300 transform hover:-translate-y-1 border-l-4 border-l-transparent hover:border-l-blue-500 ${
        resolvedTheme === 'cosmic' 
          ? 'cosmic-stat-card cosmic-pulse-glow' 
          : resolvedTheme === 'dark'
          ? 'bg-gray-800/80 border-gray-700'
          : 'bg-white/80 border-white/20'
      }`}>
        <CardContent className="p-6">
          <div className="flex items-center justify-between mb-4">
            <div className={`w-12 h-12 rounded-xl ${
              resolvedTheme === 'cosmic'
                ? `bg-gradient-to-r ${String(colorClasses[color as keyof typeof colorClasses] || '').split(' ')[0] || ''} ${String(colorClasses[color as keyof typeof colorClasses] || '').split(' ')[1] || ''}`
                : resolvedTheme === 'dark'
                ? `bg-gradient-to-r ${String(colorClasses[color as keyof typeof colorClasses] || '').split(' ')[0] || ''} ${String(colorClasses[color as keyof typeof colorClasses] || '').split(' ')[1] || ''}`
                : 'bg-white border-2 border-gray-200'
            } flex items-center justify-center shadow-lg group-hover:scale-110 transition-transform duration-300`}>
              <Icon className={`w-6 h-6 ${
                resolvedTheme === 'cosmic'
                  ? 'text-white'
                  : resolvedTheme === 'dark'
                  ? 'text-white'
                  : String(colorClasses[color as keyof typeof colorClasses] || '').split(' ')[2] || 'text-blue-600'
              }`} />
            </div>
            {trend && (
              <div className={`flex items-center space-x-1 px-2 py-1 rounded-full text-xs font-medium ${
                trend.direction === 'up' 
                  ? resolvedTheme === 'cosmic' 
                    ? 'bg-emerald-900/50 text-emerald-300 border border-emerald-500/30'
                    : resolvedTheme === 'dark'
                    ? 'bg-green-900/50 text-green-300'
                    : 'bg-green-100 text-green-700'
                  : resolvedTheme === 'cosmic'
                  ? 'bg-red-900/50 text-red-300 border border-red-500/30'
                  : resolvedTheme === 'dark'
                  ? 'bg-red-900/50 text-red-300'
                  : 'bg-red-100 text-red-700'
              }`}>
                <TrendingUp className={`w-3 h-3 ${trend.direction === 'down' ? 'rotate-180' : ''}`} />
                <span>{trend.value}</span>
              </div>
            )}
          </div>
          <div className="space-y-1">
            <h3 className={`text-2xl font-bold group-hover:text-blue-600 transition-colors duration-300 ${
              resolvedTheme === 'cosmic'
                ? 'text-cyan-300 group-hover:text-cyan-200 cosmic-text-glow'
                : resolvedTheme === 'dark'
                ? 'text-white group-hover:text-blue-300'
                : 'text-gray-900 group-hover:text-blue-600'
            }`}>
              {value.toLocaleString()}
            </h3>
            <p className={`text-sm font-medium ${
              resolvedTheme === 'cosmic'
                ? 'text-cyan-200'
                : resolvedTheme === 'dark'
                ? 'text-gray-300'
                : 'text-gray-700'
            }`}>{title}</p>
            <p className={`text-xs ${
              resolvedTheme === 'cosmic'
                ? 'text-cyan-300/70'
                : resolvedTheme === 'dark'
                ? 'text-gray-400'
                : 'text-gray-500'
            }`}>{subtitle}</p>
          </div>
        </CardContent>
      </Card>
    );
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="text-center">
          <div className="w-16 h-16 border-4 border-blue-200 border-t-blue-600 rounded-full animate-spin mx-auto mb-4"></div>
          <p className="text-gray-600 font-medium">{t('common.loading')}</p>
        </div>
      </div>
    );
  }

  return (
    <div className={`min-h-screen p-6 ${
      resolvedTheme === 'cosmic'
        ? 'bg-gradient-to-br from-purple-900 via-blue-900 to-indigo-900'
        : resolvedTheme === 'dark'
        ? 'bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900'
        : 'bg-gradient-to-br from-slate-50 via-blue-50 to-indigo-50'
    }`}>
      <div className="max-w-7xl mx-auto space-y-8">
        {/* Enhanced Header */}
        <div className={`backdrop-blur-xl rounded-2xl shadow-xl border p-8 ${
          resolvedTheme === 'cosmic'
            ? 'bg-black/30 border-cyan-500/30 cosmic-glow'
            : resolvedTheme === 'dark'
            ? 'bg-gray-800/80 border-gray-700'
            : 'bg-white/80 border-white/20'
        }`}>
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-4">
              <div className="w-16 h-16 bg-gradient-to-r from-indigo-600 to-purple-600 rounded-2xl flex items-center justify-center shadow-lg">
                <Shield className="w-8 h-8 text-white" />
              </div>
              <div>
                <h1 className={`text-4xl font-bold ${
                  resolvedTheme === 'cosmic'
                    ? 'cosmic-text cosmic-text-glow'
                    : resolvedTheme === 'dark'
                    ? 'text-white'
                    : 'bg-gradient-to-r from-gray-900 to-gray-600 bg-clip-text text-transparent'
                }`}>
                  {t('admin.dashboard')}
                </h1>
                <p className={`mt-1 ${
                  resolvedTheme === 'cosmic'
                    ? 'text-cyan-300'
                    : resolvedTheme === 'dark'
                    ? 'text-gray-300'
                    : 'text-gray-600'
                }`}>
                  {isSuperAdmin 
                    ? t('admin.manageAllTenants')
                    : t('admin.manageOrganization')}
                </p>
              </div>
            </div>
            <div className="flex items-center space-x-3">
              {isSuperAdmin ? (
                <Badge variant="destructive" className="flex items-center gap-2 px-4 py-2 text-sm font-semibold">
                  <Crown className="h-4 w-4" />
                  {t('profile.superAdmin')}
                </Badge>
              ) : (
                <Badge variant="outline" className="flex items-center gap-2 px-4 py-2 text-sm font-semibold border-blue-200 text-blue-700">
                  <Shield className="h-4 w-4" />
                  {t('profile.admin')}
                </Badge>
              )}
              <div className="text-right">
                <p className={`text-sm font-medium ${
                  resolvedTheme === 'cosmic'
                    ? 'text-cyan-300'
                    : resolvedTheme === 'dark'
                    ? 'text-gray-300'
                    : 'text-gray-700'
                }`}>{user?.full_name}</p>
                <p className={`text-xs ${
                  resolvedTheme === 'cosmic'
                    ? 'text-cyan-200'
                    : resolvedTheme === 'dark'
                    ? 'text-gray-400'
                    : 'text-gray-500'
                }`}>{user?.email}</p>
              </div>
            </div>
          </div>
        </div>

        <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-6">
          <TabsList className={`grid w-full ${isSuperAdmin ? 'grid-cols-6' : 'grid-cols-5'} backdrop-blur-xl rounded-xl shadow-lg border p-1 ${
            resolvedTheme === 'cosmic'
              ? 'bg-gray-800/60 border-cyan-400/50 cosmic-glow'
              : resolvedTheme === 'dark'
              ? 'bg-gray-700/90 border-gray-600'
              : 'bg-gray-50/90 border-gray-200'
          }`}>
            <TabsTrigger value="overview" className={`data-[state=active]:bg-gradient-to-r data-[state=active]:from-blue-500 data-[state=active]:to-purple-600 data-[state=active]:text-white data-[state=active]:shadow-lg transition-all duration-300 ${
              resolvedTheme === 'cosmic'
                ? 'text-cyan-200 data-[state=inactive]:hover:text-cyan-100 cosmic-text-glow'
                : resolvedTheme === 'dark'
                ? 'text-gray-100 data-[state=inactive]:hover:text-white'
                : 'text-gray-700 data-[state=inactive]:hover:text-gray-900'
            }`}>
              {t('dashboard.overview')}
            </TabsTrigger>
            <TabsTrigger value="users" className={`data-[state=active]:bg-gradient-to-r data-[state=active]:from-blue-500 data-[state=active]:to-purple-600 data-[state=active]:text-white data-[state=active]:shadow-lg transition-all duration-300 ${
              resolvedTheme === 'cosmic'
                ? 'text-cyan-200 data-[state=inactive]:hover:text-cyan-100 cosmic-text-glow'
                : resolvedTheme === 'dark'
                ? 'text-gray-100 data-[state=inactive]:hover:text-white'
                : 'text-gray-700 data-[state=inactive]:hover:text-gray-900'
            }`}>
              {t('admin.users')}
            </TabsTrigger>
            {isSuperAdmin && (
              <TabsTrigger value="tenants" className={`data-[state=active]:bg-gradient-to-r data-[state=active]:from-blue-500 data-[state=active]:to-purple-600 data-[state=active]:text-white data-[state=active]:shadow-lg transition-all duration-300 ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-200 data-[state=inactive]:hover:text-cyan-100 cosmic-text-glow'
                  : resolvedTheme === 'dark'
                  ? 'text-gray-100 data-[state=inactive]:hover:text-white'
                  : 'text-gray-700 data-[state=inactive]:hover:text-gray-900'
              }`}>
                {t('admin.organizations')}
              </TabsTrigger>
            )}
            <TabsTrigger value="connections" className={`data-[state=active]:bg-gradient-to-r data-[state=active]:from-blue-500 data-[state=active]:to-purple-600 data-[state=active]:text-white data-[state=active]:shadow-lg transition-all duration-300 ${
              resolvedTheme === 'cosmic'
                ? 'text-cyan-200 data-[state=inactive]:hover:text-cyan-100 cosmic-text-glow'
                : resolvedTheme === 'dark'
                ? 'text-gray-100 data-[state=inactive]:hover:text-white'
                : 'text-gray-700 data-[state=inactive]:hover:text-gray-900'
            }`}>
              {t('admin.connections')}
            </TabsTrigger>
            <TabsTrigger value="queries" className={`data-[state=active]:bg-gradient-to-r data-[state=active]:from-blue-500 data-[state=active]:to-purple-600 data-[state=active]:text-white data-[state=active]:shadow-lg transition-all duration-300 ${
              resolvedTheme === 'cosmic'
                ? 'text-cyan-200 data-[state=inactive]:hover:text-cyan-100 cosmic-text-glow'
                : resolvedTheme === 'dark'
                ? 'text-gray-100 data-[state=inactive]:hover:text-white'
                : 'text-gray-700 data-[state=inactive]:hover:text-gray-900'
            }`}>
              {t('admin.queries')}
            </TabsTrigger>
            <TabsTrigger value="activities" className={`data-[state=active]:bg-gradient-to-r data-[state=active]:from-blue-500 data-[state=active]:to-purple-600 data-[state=active]:text-white data-[state=active]:shadow-lg transition-all duration-300 ${
              resolvedTheme === 'cosmic'
                ? 'text-cyan-200 data-[state=inactive]:hover:text-cyan-100 cosmic-text-glow'
                : resolvedTheme === 'dark'
                ? 'text-gray-100 data-[state=inactive]:hover:text-white'
                : 'text-gray-700 data-[state=inactive]:hover:text-gray-900'
            }`}>
              {t('admin.activities')}
            </TabsTrigger>
          </TabsList>

          <TabsContent value="overview" className="space-y-8">
            {/* Tenant ID Card for Regular Admins */}
            {!isSuperAdmin && user?.tenant_id && (
              <Card className={`shadow-lg ${
                resolvedTheme === 'cosmic'
                  ? 'bg-gradient-to-r from-cyan-900/30 to-indigo-900/30 border-cyan-500/30 cosmic-glow'
                  : resolvedTheme === 'dark'
                  ? 'bg-gradient-to-r from-blue-900/30 to-indigo-900/30 border-blue-500/30'
                  : 'bg-gradient-to-r from-blue-50 to-indigo-50 border-blue-200'
              }`}>
                <CardContent className="pt-6">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-4">
                      <div className="w-12 h-12 bg-gradient-to-r from-blue-500 to-indigo-600 rounded-xl flex items-center justify-center">
                        <Building2 className="h-6 w-6 text-white" />
                      </div>
                      <div>
                        <h3 className={`text-lg font-semibold ${
                          resolvedTheme === 'cosmic'
                            ? 'text-cyan-300'
                            : resolvedTheme === 'dark'
                            ? 'text-white'
                            : 'text-gray-900'
                        }`}>{t('admin.organizationId')}</h3>
                        <p className={`text-sm ${
                          resolvedTheme === 'cosmic'
                            ? 'text-cyan-200'
                            : resolvedTheme === 'dark'
                            ? 'text-gray-300'
                            : 'text-gray-600'
                        }`}>{t('admin.shareIdMessage')}</p>
                      </div>
                    </div>
                    <div className="flex items-center gap-3">
                      <div className={`px-4 py-2 rounded-lg border ${
                        resolvedTheme === 'cosmic'
                          ? 'bg-black/50 border-cyan-500/30'
                          : resolvedTheme === 'dark'
                          ? 'bg-gray-800 border-gray-600'
                          : 'bg-white border-gray-200'
                      }`}>
                        <code className={`font-mono text-sm ${
                          resolvedTheme === 'cosmic'
                            ? 'text-cyan-300'
                            : resolvedTheme === 'dark'
                            ? 'text-gray-300'
                            : 'text-gray-700'
                        }`}>{user.tenant_id}</code>
                      </div>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => {
                          navigator.clipboard.writeText(user.tenant_id || '');
                          alert(t('admin.copiedToClipboard'));
                        }}
                        className={resolvedTheme === 'cosmic' ? 'cosmic-button cosmic-button-glow' : ''}
                      >
                        {t('common.copy')}
                      </Button>
                    </div>
                  </div>
                </CardContent>
              </Card>
            )}
            
            {/* Enhanced Stats Grid */}
            {stats && (
              <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-4">
                <StatCard
                  icon={Users}
                  title={t('admin.totalUsers')}
                  value={stats.total_users}
                  subtitle={`${stats.active_users} ${t('admin.activeUsers')}`}
                  color="blue"
                  trend={{ value: '+12%', direction: 'up' }}
                />
                <StatCard
                  icon={Building2}
                  title={isSuperAdmin ? t('admin.organizations') : t('admin.organization')}
                  value={stats.total_tenants}
                  subtitle={isSuperAdmin 
                    ? `${stats.active_tenants} ${t('admin.activeOrganizations')}`
                    : `${stats.active_tenants === 1 ? t('admin.active') : t('tenants.inactive')}`}
                  color="green"
                  trend={{ value: '+5%', direction: 'up' }}
                />
                <StatCard
                  icon={Database}
                  title={t('admin.dataSources')}
                  value={stats.total_connections}
                  subtitle={`${stats.active_connections} ${t('admin.activeConnections')}`}
                  color="orange"
                  trend={{ value: '+8%', direction: 'up' }}
                />
                <StatCard
                  icon={Activity}
                  title={t('admin.queriesExecuted')}
                  value={stats.total_queries}
                  subtitle={t('admin.totalQueriesProcessed')}
                  color="purple"
                  trend={{ value: '+23%', direction: 'up' }}
                />
              </div>
            )}

            {/* Enhanced Quick Actions */}
            <div className="grid gap-6 lg:grid-cols-3">
              <Card className={`lg:col-span-2 backdrop-blur-xl shadow-xl ${
                resolvedTheme === 'cosmic'
                  ? 'bg-black/30 border-cyan-500/30 cosmic-glow'
                  : resolvedTheme === 'dark'
                  ? 'bg-gray-800/80 border-gray-700'
                  : 'bg-white/80 border-white/20'
              }`}>
                <CardHeader className="pb-4">
                  <CardTitle className={`flex items-center gap-3 text-xl ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-300'
                      : resolvedTheme === 'dark'
                      ? 'text-white'
                      : 'text-gray-900'
                  }`}>
                    <div className="w-8 h-8 bg-gradient-to-r from-blue-500 to-purple-600 rounded-lg flex items-center justify-center">
                      <Zap className="h-5 w-5 text-white" />
                    </div>
                    {t('admin.quickActions')}
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className={`grid gap-4 ${isSuperAdmin ? 'md:grid-cols-2' : ''}`}>
                    <Button 
                      onClick={() => setActiveTab('users')} 
                      variant="outline" 
                      className={`flex items-center gap-3 p-6 h-auto transition-all duration-300 group ${
                        resolvedTheme === 'cosmic'
                          ? 'bg-gradient-to-r from-cyan-900/30 to-indigo-900/30 border-cyan-500/30 hover:from-cyan-800/40 hover:to-indigo-800/40 hover:border-cyan-400/50 cosmic-glow'
                          : resolvedTheme === 'dark'
                          ? 'bg-gradient-to-r from-blue-900/30 to-indigo-900/30 border-blue-500/30 hover:from-blue-800/40 hover:to-indigo-800/40 hover:border-blue-400/50'
                          : 'bg-gradient-to-r from-blue-50 to-indigo-50 border-blue-200 hover:from-blue-100 hover:to-indigo-100 hover:border-blue-300'
                      }`}
                    >
                      <div className="w-10 h-10 bg-gradient-to-r from-blue-500 to-blue-600 rounded-lg flex items-center justify-center group-hover:scale-110 transition-transform duration-300">
                        <UserPlus className="h-5 w-5 text-white" />
                      </div>
                      <div className="text-left">
                        <p className={`font-semibold ${
                          resolvedTheme === 'cosmic'
                            ? 'text-cyan-300'
                            : resolvedTheme === 'dark'
                            ? 'text-white'
                            : 'text-gray-900'
                        }`}>{t('admin.addNewUser')}</p>
                        <p className={`text-sm ${
                          resolvedTheme === 'cosmic'
                            ? 'text-cyan-200'
                            : resolvedTheme === 'dark'
                            ? 'text-gray-300'
                            : 'text-gray-600'
                        }`}>{t('admin.createUserAccounts')}</p>
                      </div>
                    </Button>
                    
                    {isSuperAdmin && (
                      <Button 
                        onClick={() => setActiveTab('tenants')} 
                        variant="outline" 
                        className={`flex items-center gap-3 p-6 h-auto transition-all duration-300 group ${
                          resolvedTheme === 'cosmic'
                            ? 'bg-gradient-to-r from-emerald-900/30 to-green-900/30 border-emerald-500/30 hover:from-emerald-800/40 hover:to-green-800/40 hover:border-emerald-400/50 cosmic-glow'
                            : resolvedTheme === 'dark'
                            ? 'bg-gradient-to-r from-green-900/30 to-emerald-900/30 border-green-500/30 hover:from-green-800/40 hover:to-emerald-800/40 hover:border-green-400/50'
                            : 'bg-gradient-to-r from-green-50 to-emerald-50 border-green-200 hover:from-green-100 hover:to-emerald-100 hover:border-green-300'
                        }`}
                      >
                        <div className="w-10 h-10 bg-gradient-to-r from-green-500 to-green-600 rounded-lg flex items-center justify-center group-hover:scale-110 transition-transform duration-300">
                          <Plus className="h-5 w-5 text-white" />
                        </div>
                        <div className="text-left">
                          <p className={`font-semibold ${
                            resolvedTheme === 'cosmic'
                              ? 'text-emerald-300'
                              : resolvedTheme === 'dark'
                              ? 'text-white'
                              : 'text-gray-900'
                          }`}>{t('admin.createOrganization')}</p>
                          <p className={`text-sm ${
                            resolvedTheme === 'cosmic'
                              ? 'text-emerald-200'
                              : resolvedTheme === 'dark'
                              ? 'text-gray-300'
                              : 'text-gray-600'
                          }`}>{t('admin.addNewTenant')}</p>
                        </div>
                      </Button>
                    )}
                    
                    <Button 
                      onClick={() => setActiveTab('connections')} 
                      variant="outline" 
                      className={`flex items-center gap-3 p-6 h-auto transition-all duration-300 group ${
                        resolvedTheme === 'cosmic'
                          ? 'bg-gradient-to-r from-orange-900/30 to-amber-900/30 border-orange-500/30 hover:from-orange-800/40 hover:to-amber-800/40 hover:border-orange-400/50 cosmic-glow'
                          : resolvedTheme === 'dark'
                          ? 'bg-gradient-to-r from-orange-900/30 to-amber-900/30 border-orange-500/30 hover:from-orange-800/40 hover:to-amber-800/40 hover:border-orange-400/50'
                          : 'bg-gradient-to-r from-orange-50 to-amber-50 border-orange-200 hover:from-orange-100 hover:to-amber-100 hover:border-orange-300'
                      }`}
                    >
                      <div className="w-10 h-10 bg-gradient-to-r from-orange-500 to-orange-600 rounded-lg flex items-center justify-center group-hover:scale-110 transition-transform duration-300">
                        <Database className="h-5 w-5 text-white" />
                      </div>
                      <div className="text-left">
                        <p className={`font-semibold ${
                          resolvedTheme === 'cosmic'
                            ? 'text-orange-300'
                            : resolvedTheme === 'dark'
                            ? 'text-white'
                            : 'text-gray-900'
                        }`}>{t('admin.monitorConnections')}</p>
                        <p className={`text-sm ${
                          resolvedTheme === 'cosmic'
                            ? 'text-orange-200'
                            : resolvedTheme === 'dark'
                            ? 'text-gray-300'
                            : 'text-gray-600'
                        }`}>{t('admin.viewDataSources')}</p>
                      </div>
                    </Button>
                    
                    <Button 
                      onClick={() => setActiveTab('queries')} 
                      variant="outline" 
                      className={`flex items-center gap-3 p-6 h-auto transition-all duration-300 group ${
                        resolvedTheme === 'cosmic'
                          ? 'bg-gradient-to-r from-purple-900/30 to-violet-900/30 border-purple-500/30 hover:from-purple-800/40 hover:to-violet-800/40 hover:border-purple-400/50 cosmic-glow'
                          : resolvedTheme === 'dark'
                          ? 'bg-gradient-to-r from-purple-900/30 to-violet-900/30 border-purple-500/30 hover:from-purple-800/40 hover:to-violet-800/40 hover:border-purple-400/50'
                          : 'bg-gradient-to-r from-purple-50 to-violet-50 border-purple-200 hover:from-purple-100 hover:to-violet-100 hover:border-purple-300'
                      }`}
                    >
                      <div className="w-10 h-10 bg-gradient-to-r from-purple-500 to-purple-600 rounded-lg flex items-center justify-center group-hover:scale-110 transition-transform duration-300">
                        <BarChart3 className="h-5 w-5 text-white" />
                      </div>
                      <div className="text-left">
                        <p className={`font-semibold ${
                          resolvedTheme === 'cosmic'
                            ? 'text-purple-300'
                            : resolvedTheme === 'dark'
                            ? 'text-white'
                            : 'text-gray-900'
                        }`}>{t('admin.queryAnalytics')}</p>
                        <p className={`text-sm ${
                          resolvedTheme === 'cosmic'
                            ? 'text-purple-200'
                            : resolvedTheme === 'dark'
                            ? 'text-gray-300'
                            : 'text-gray-600'
                        }`}>{t('admin.viewQueryHistory')}</p>
                      </div>
                    </Button>
                  </div>
                </CardContent>
              </Card>

              {/* System Health Card */}
              <Card className={`backdrop-blur-xl shadow-xl ${
                resolvedTheme === 'cosmic'
                  ? 'bg-black/30 border-cyan-500/30 cosmic-glow'
                  : resolvedTheme === 'dark'
                  ? 'bg-gray-800/80 border-gray-700'
                  : 'bg-white/80 border-white/20'
              }`}>
                <CardHeader className="pb-4">
                  <CardTitle className={`flex items-center gap-3 text-xl ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-300'
                      : resolvedTheme === 'dark'
                      ? 'text-white'
                      : 'text-gray-900'
                  }`}>
                    <div className="w-8 h-8 bg-gradient-to-r from-green-500 to-emerald-600 rounded-lg flex items-center justify-center">
                      <Activity className="h-5 w-5 text-white" />
                    </div>
                    {t('admin.systemHealth')}
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  {loadingHealth ? (
                    <div className="flex items-center justify-center py-8">
                      <div className="text-center">
                        <div className="w-8 h-8 border-3 border-green-200 border-t-green-600 rounded-full animate-spin mx-auto mb-2"></div>
                        <p className="text-sm text-gray-500">{t('admin.checkingSystemHealth')}</p>
                      </div>
                    </div>
                  ) : health ? (
                    <div className="space-y-3">
                      {/* Database Status */}
                      {health.services?.database && (
                        <div className={`flex items-center justify-between p-3 rounded-lg border ${
                          health.services.database.status === 'healthy' 
                            ? 'bg-green-50 border-green-200' 
                            : health.services.database.status === 'degraded'
                            ? 'bg-yellow-50 border-yellow-200'
                            : 'bg-red-50 border-red-200'
                        }`}>
                          <div className="flex items-center gap-2">
                            <div className={`w-2 h-2 rounded-full animate-pulse ${
                              health.services.database.status === 'healthy' ? 'bg-green-500' : 
                              health.services.database.status === 'degraded' ? 'bg-yellow-500' : 'bg-red-500'
                            }`}></div>
                            <span className={`text-sm font-medium ${
                              health.services.database.status === 'healthy' ? 'text-green-800' : 
                              health.services.database.status === 'degraded' ? 'text-yellow-800' : 'text-red-800'
                            }`}>{t('admin.databaseLabel')}</span>
                          </div>
                          <div className="flex items-center gap-2">
                            <span className={`text-xs font-medium ${
                              health.services.database.status === 'healthy' ? 'text-green-600' : 
                              health.services.database.status === 'degraded' ? 'text-yellow-600' : 'text-red-600'
                            }`}>
                              {health.services.database.status === 'healthy' ? t('admin.healthy') : 
                               health.services.database.status === 'degraded' ? t('admin.degraded') : t('admin.unhealthy')}
                            </span>
                            {health.services.database.details?.active_connections !== undefined && (
                              <span className="text-xs text-gray-500">
                                ({health.services.database.details.active_connections} {t('admin.conn')})
                              </span>
                            )}
                          </div>
                        </div>
                      )}
                      
                      {/* Redis Status */}
                      {health.services?.redis && (
                        <div className={`flex items-center justify-between p-3 rounded-lg border ${
                          health.services.redis.status === 'healthy' 
                            ? 'bg-purple-50 border-purple-200' 
                            : health.services.redis.status === 'unavailable'
                            ? 'bg-gray-50 border-gray-200'
                            : 'bg-red-50 border-red-200'
                        }`}>
                          <div className="flex items-center gap-2">
                            <div className={`w-2 h-2 rounded-full animate-pulse ${
                              health.services.redis.status === 'healthy' ? 'bg-purple-500' : 
                              health.services.redis.status === 'unavailable' ? 'bg-gray-500' : 'bg-red-500'
                            }`}></div>
                            <span className={`text-sm font-medium ${
                              health.services.redis.status === 'healthy' ? 'text-purple-800' : 
                              health.services.redis.status === 'unavailable' ? 'text-gray-800' : 'text-red-800'
                            }`}>{t('admin.cacheRedis')}</span>
                          </div>
                          <div className="flex items-center gap-2">
                            <span className={`text-xs font-medium ${
                              health.services.redis.status === 'healthy' ? 'text-purple-600' : 
                              health.services.redis.status === 'unavailable' ? 'text-gray-600' : 'text-red-600'
                            }`}>
                              {health.services.redis.status === 'healthy' ? t('admin.active') : 
                               health.services.redis.status === 'unavailable' ? t('admin.notConfigured') : t('admin.offline')}
                            </span>
                            {health.services.redis.details?.memory_usage && (
                              <span className="text-xs text-gray-500">
                                ({health.services.redis.details.memory_usage})
                            </span>
                          )}
                        </div>
                      </div>
                      )}
                      
                      {/* API Status */}
                      {health.services?.api && (
                        <div className={`flex items-center justify-between p-3 rounded-lg border ${
                          health.services.api.status === 'healthy' 
                            ? 'bg-blue-50 border-blue-200' 
                            : health.services.api.status === 'degraded'
                            ? 'bg-yellow-50 border-yellow-200'
                            : 'bg-red-50 border-red-200'
                        }`}>
                          <div className="flex items-center gap-2">
                            <div className={`w-2 h-2 rounded-full animate-pulse ${
                              health.services.api.status === 'healthy' ? 'bg-blue-500' : 
                              health.services.api.status === 'degraded' ? 'bg-yellow-500' : 'bg-red-500'
                            }`}></div>
                            <span className={`text-sm font-medium ${
                              health.services.api.status === 'healthy' ? 'text-blue-800' : 
                              health.services.api.status === 'degraded' ? 'text-yellow-800' : 'text-red-800'
                          }`}>{t('admin.apiServer')}</span>
                        </div>
                        <div className="flex items-center gap-2">
                          <span className={`text-xs font-medium ${
                            health.services.api.status === 'healthy' ? 'text-blue-600' : 
                            health.services.api.status === 'degraded' ? 'text-yellow-600' : 'text-red-600'
                          }`}>
                            {health.services.api.status === 'healthy' ? t('admin.healthy') : 
                             health.services.api.status === 'degraded' ? t('admin.degraded') : t('admin.unhealthy')}
                          </span>
                          {health.services.api.response_time_ms && (
                            <span className="text-xs text-gray-500">
                              ({health.services.api.response_time_ms}ms)
                            </span>
                          )}
                        </div>
                      </div>
                      )}
                      
                      {/* System Resources */}
                      {health.services?.api?.details?.system && (
                        <>
                          <div className={`pt-2 border-t ${
                            resolvedTheme === 'cosmic'
                              ? 'border-cyan-500/30'
                              : resolvedTheme === 'dark'
                              ? 'border-gray-600'
                              : 'border-gray-200'
                          }`}>
                            <div className="flex items-center justify-between text-xs">
                              <span className={`${
                                resolvedTheme === 'cosmic'
                                  ? 'text-cyan-200'
                                  : resolvedTheme === 'dark'
                                  ? 'text-gray-300'
                                  : 'text-gray-600'
                              }`}>{t('admin.cpuUsage')}</span>
                              <span className={`font-medium ${
                                resolvedTheme === 'cosmic'
                                  ? 'text-cyan-100'
                                  : resolvedTheme === 'dark'
                                  ? 'text-white'
                                  : 'text-gray-800'
                              }`}>{health.services.api.details.system.cpu_usage || 'N/A'}</span>
                            </div>
                            {health.services.api.details.system.cpu_usage !== 'N/A' && (
                              <div className="w-full bg-gray-200 rounded-full h-1.5 mt-1">
                                <div 
                                  className={`h-1.5 rounded-full ${
                                    parseFloat(health.services.api.details.system.cpu_usage) < 60 ? 'bg-green-500' :
                                    parseFloat(health.services.api.details.system.cpu_usage) < 80 ? 'bg-yellow-500' : 'bg-red-500'
                                  }`}
                                  style={{ width: `${Math.min(parseFloat(health.services.api.details.system.cpu_usage) || 0, 100)}%` }}
                                ></div>
                              </div>
                            )}
                          </div>
                          
                          <div>
                            <div className="flex items-center justify-between text-xs">
                              <span className={`${
                                resolvedTheme === 'cosmic'
                                  ? 'text-cyan-200'
                                  : resolvedTheme === 'dark'
                                  ? 'text-gray-300'
                                  : 'text-gray-600'
                              }`}>{t('admin.memoryUsage')}</span>
                              <span className={`font-medium ${
                                resolvedTheme === 'cosmic'
                                  ? 'text-cyan-100'
                                  : resolvedTheme === 'dark'
                                  ? 'text-white'
                                  : 'text-gray-800'
                              }`}>{health.services.api.details.system.memory_usage || 'N/A'}</span>
                            </div>
                            {health.services.api.details.system.memory_usage !== 'N/A' && (
                              <div className="w-full bg-gray-200 rounded-full h-1.5 mt-1">
                                <div 
                                  className={`h-1.5 rounded-full ${
                                    parseFloat(health.services.api.details.system.memory_usage) < 60 ? 'bg-green-500' :
                                    parseFloat(health.services.api.details.system.memory_usage) < 80 ? 'bg-yellow-500' : 'bg-red-500'
                                  }`}
                                  style={{ width: `${Math.min(parseFloat(health.services.api.details.system.memory_usage) || 0, 100)}%` }}
                                ></div>
                              </div>
                            )}
                          </div>
                        </>
                      )}
                    </div>
                  ) : (
                    <div className="text-center py-4">
                      <AlertCircle className="w-12 h-12 text-gray-300 mx-auto mb-3" />
                      <p className="text-sm text-gray-500">{t('admin.unableToLoadHealth')}</p>
                    </div>
                  )}
                  
                  <Button 
                    variant="outline" 
                    size="sm" 
                    className="w-full mt-4 border-gray-200 hover:bg-gray-50"
                    onClick={loadHealth}
                    disabled={loadingHealth}
                  >
                    <Settings className="h-4 w-4 mr-2" />
                    {t('admin.refreshStatus')}
                  </Button>
                </CardContent>
              </Card>
            </div>

            {/* Recent Activity */}
            <Card className={`backdrop-blur-xl shadow-xl ${
              resolvedTheme === 'cosmic'
                ? 'bg-black/30 border-cyan-500/30 cosmic-glow'
                : resolvedTheme === 'dark'
                ? 'bg-gray-800/80 border-gray-700'
                : 'bg-white/80 border-white/20'
            }`}>
              <CardHeader className="pb-4">
                <CardTitle className={`flex items-center gap-3 text-xl ${
                  resolvedTheme === 'cosmic'
                    ? 'text-cyan-300'
                    : resolvedTheme === 'dark'
                    ? 'text-white'
                    : 'text-gray-900'
                }`}>
                  <div className="w-8 h-8 bg-gradient-to-r from-indigo-500 to-purple-600 rounded-lg flex items-center justify-center">
                    <Clock className="h-5 w-5 text-white" />
                  </div>
                  {t('admin.recentActivity')}
                </CardTitle>
              </CardHeader>
              <CardContent>
                {loadingActivities ? (
                  <div className="flex items-center justify-center py-8">
                    <div className="text-center">
                      <div className={`w-8 h-8 border-3 rounded-full animate-spin mx-auto mb-2 ${
                        resolvedTheme === 'cosmic'
                          ? 'border-cyan-200 border-t-cyan-400'
                          : resolvedTheme === 'dark'
                          ? 'border-blue-200 border-t-blue-600'
                          : 'border-blue-200 border-t-blue-600'
                      }`}></div>
                      <p className={`text-sm ${
                        resolvedTheme === 'cosmic'
                          ? 'text-cyan-200'
                          : resolvedTheme === 'dark'
                          ? 'text-gray-300'
                          : 'text-gray-500'
                      }`}>{t('admin.loadingActivities')}</p>
                    </div>
                  </div>
                ) : activities.length === 0 ? (
                  <div className="text-center py-8">
                    <Activity className={`w-12 h-12 mx-auto mb-3 ${
                      resolvedTheme === 'cosmic'
                        ? 'text-cyan-400'
                        : resolvedTheme === 'dark'
                        ? 'text-gray-300'
                        : 'text-gray-300'
                    }`} />
                    <p className={`text-sm ${
                      resolvedTheme === 'cosmic'
                        ? 'text-cyan-200'
                        : resolvedTheme === 'dark'
                        ? 'text-gray-300'
                        : 'text-gray-500'
                    }`}>{t('admin.noRecentActivities')}</p>
                  </div>
                ) : (
                  <div className="space-y-4">
                    {activities.map((activity) => {
                      const colorClasses = activityService.getColorClasses(activity.color, resolvedTheme);
                      const IconComponent = getActivityIcon(activity.icon);
                      
                      return (
                        <div 
                          key={activity.id}
                          className={`flex items-center gap-4 p-4 ${colorClasses.bg} rounded-xl border ${colorClasses.border} ${
                            resolvedTheme === 'cosmic' ? 'cosmic-glow' : ''
                          }`}
                        >
                          <div className={`w-10 h-10 bg-${activity.color}-500 rounded-full flex items-center justify-center`}>
                            <IconComponent className="h-5 w-5 text-white" />
                          </div>
                          <div className="flex-1">
                            <p className={`font-medium ${colorClasses.text}`}>{translateActivityTitle(activity.activity_title)}</p>
                            <p className={`text-sm ${colorClasses.text} opacity-80`}>
                              {translateActivityDescription(activity.activity_description, activity.user_email || null)}
                            </p>
                          </div>
                          <span className={`text-xs ${
                            resolvedTheme === 'cosmic'
                              ? 'text-cyan-300/70'
                              : resolvedTheme === 'dark'
                              ? 'text-gray-400'
                              : 'text-gray-500'
                          }`}>{translateRelativeTime(activity.relative_time)}</span>
                        </div>
                      );
                    })}
                  </div>
                )}
                {!loadingActivities && activities.length > 0 && (
                  <Button 
                    variant="ghost" 
                    size="sm" 
                    className="w-full mt-4"
                    onClick={() => setActiveTab('activities')}
                  >
                    {t('admin.viewAllActivities')}
                  </Button>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="users">
            <div className={`backdrop-blur-xl rounded-2xl shadow-xl p-6 ${
              resolvedTheme === 'cosmic'
                ? 'bg-black/30 border-cyan-500/30 cosmic-glow'
                : resolvedTheme === 'dark'
                ? 'bg-gray-800/80 border-gray-700'
                : 'bg-white/80 border-white/20'
            }`}>
              <UserManagement />
            </div>
          </TabsContent>

          <TabsContent value="tenants">
            <div className={`backdrop-blur-xl rounded-2xl shadow-xl p-6 ${
              resolvedTheme === 'cosmic'
                ? 'bg-black/30 border-cyan-500/30 cosmic-glow'
                : resolvedTheme === 'dark'
                ? 'bg-gray-800/80 border-gray-700'
                : 'bg-white/80 border-white/20'
            }`}>
              <TenantManagement />
            </div>
          </TabsContent>

          <TabsContent value="connections">
            <div className={`backdrop-blur-xl rounded-2xl shadow-xl p-6 ${
              resolvedTheme === 'cosmic'
                ? 'bg-black/30 border-cyan-500/30 cosmic-glow'
                : resolvedTheme === 'dark'
                ? 'bg-gray-800/80 border-gray-700'
                : 'bg-white/80 border-white/20'
            }`}>
              <ConnectionManagement />
            </div>
          </TabsContent>

          <TabsContent value="queries">
            <div className={`backdrop-blur-xl rounded-2xl shadow-xl p-6 ${
              resolvedTheme === 'cosmic'
                ? 'bg-black/30 border-cyan-500/30 cosmic-glow'
                : resolvedTheme === 'dark'
                ? 'bg-gray-800/80 border-gray-700'
                : 'bg-white/80 border-white/20'
            }`}>
              <QueryHistory />
            </div>
          </TabsContent>

          <TabsContent value="activities">
            <AllActivities />
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
};