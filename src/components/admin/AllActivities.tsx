import React, { useEffect, useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '../ui/card';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../ui/select';
import { Badge } from '../ui/badge';
import { 
  Activity,
  UserPlus,
  LogIn,
  LogOut,
  UserCheck,
  UserX,
  Shield,
  Database,
  BarChart3,
  AlertCircle,
  Building2,
  Settings,
  Download,
  Upload,
  AlertTriangle,
  Wrench,
  Search,
  Filter,
  Calendar,
  Clock,
  RefreshCw,
  ChevronLeft,
  ChevronRight
} from 'lucide-react';
import { activityService, Activity as ActivityType } from '../../services/activity';
import { format } from 'date-fns';
import { useLanguage } from '../../contexts/LanguageContext';
import { useTheme } from '../../contexts/ThemeContext';

interface PaginationInfo {
  page: number;
  limit: number;
  total: number;
  totalPages: number;
}

export const AllActivities: React.FC = () => {
  const { t } = useLanguage();
  const { resolvedTheme } = useTheme();
  const [activities, setActivities] = useState<ActivityType[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [filterType, setFilterType] = useState('all');
  const [dateFilter, setDateFilter] = useState('all');
  const [pagination, setPagination] = useState<PaginationInfo>({
    page: 1,
    limit: 5,
    total: 0,
    totalPages: 0
  });

  useEffect(() => {
    loadActivities();
  }, [pagination.page, filterType, dateFilter]);

  const loadActivities = async () => {
    try {
      setLoading(true);
      
      // Calculate offset based on current page
      const offset = (pagination.page - 1) * pagination.limit;
      
      // Use the recent activities endpoint with proper pagination
      const data = await activityService.getRecentActivities(
        pagination.limit,
        offset,
        filterType !== 'all' ? filterType : undefined
      );
      
      // Apply client-side search filter if needed
      let filteredData = data;
      if (searchTerm) {
        filteredData = data.filter(a => 
          a.activity_title.toLowerCase().includes(searchTerm.toLowerCase()) ||
          (a.activity_description && a.activity_description.toLowerCase().includes(searchTerm.toLowerCase())) ||
          (a.user_email && a.user_email.toLowerCase().includes(searchTerm.toLowerCase()))
        );
      }
      
      setActivities(filteredData);
      
      // For now, estimate total pages based on whether we got a full page
      // In production, the backend should return total count
      const hasMore = data.length === pagination.limit;
      setPagination(prev => ({
        ...prev,
        total: hasMore ? (pagination.page + 1) * pagination.limit : pagination.page * data.length,
        totalPages: hasMore ? pagination.page + 1 : pagination.page
      }));
    } catch (error) {
      console.error('Error loading activities:', error);
    } finally {
      setLoading(false);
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
      'Wrench': Wrench
    };
    return iconMap[iconName] || Activity;
  };

  const getActivityTypeLabel = (type: string): string => {
    const typeMap: { [key: string]: string } = {
      'user_registered': 'admin.userRegistered',
      'user_login': 'admin.userLoggedIn',
      'user_logout': 'admin.userLoggedOut',
      'user_updated': 'admin.userUpdated',
      'user_deleted': 'admin.userDeleted',
      'user_role_changed': 'admin.roleChanged',
      'connection_added': 'admin.connectionAdded',
      'connection_updated': 'admin.connectionUpdated',
      'connection_deleted': 'admin.connectionDeleted',
      'connection_tested': 'admin.connectionTested',
      'query_executed': 'admin.queryExecuted',
      'query_milestone': 'admin.queryMilestone',
      'query_failed': 'admin.queryFailed',
      'tenant_created': 'admin.tenantCreated',
      'tenant_updated': 'admin.tenantUpdated',
      'tenant_deleted': 'admin.tenantDeleted',
      'settings_changed': 'admin.settingsChanged',
      'export_generated': 'admin.exportGenerated',
      'import_completed': 'admin.importCompleted',
      'system_error': 'admin.systemError',
      'system_maintenance': 'admin.systemMaintenance'
    };
    const translationKey = typeMap[type];
    return translationKey ? t(translationKey) : type;
  };

  const translateActivityTitle = (title: string): string => {
    // Map common activity titles to translation keys
    const activityMap: { [key: string]: string } = {
      // User activities
      'User registered': 'admin.userRegistered',
      'User Registered': 'admin.userRegistered',
      'İstifadəçi daxil oldu': 'admin.userLoggedIn',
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

  const translateActivityDescription = (description: string | null): string => {
    if (!description) return t('admin.systemActivity');
    
    // Pattern matching for descriptions
    if (description.includes('created account')) return t('admin.createdAccount');
    if (description.includes('logged in') || description.includes('signed in')) return t('admin.loggedInDesc');
    if (description.includes('logged out') || description.includes('signed out')) return t('admin.loggedOutDesc');
    if (description.includes('updated profile')) return t('admin.updatedProfile');
    if (description.includes('changed role')) return t('admin.changedRole');
    if (description.includes('created connection')) return t('admin.createdConnectionDesc');
    if (description.includes('updated connection')) return t('admin.updatedConnection');
    if (description.includes('deleted connection')) return t('admin.deletedConnectionDesc');
    if (description.includes('tested connection')) return t('admin.testedConnection');
    if (description.includes('executed query')) return t('admin.executedQueryDesc');
    if (description.includes('query failed')) return t('admin.failedQuery');
    if (description.includes('created tenant') || description.includes('created organization')) return t('admin.createdTenant');
    if (description.includes('updated tenant') || description.includes('updated organization')) return t('admin.updatedTenant');
    if (description.includes('deleted tenant') || description.includes('deleted organization')) return t('admin.deletedTenant');
    if (description.includes('changed settings')) return t('admin.changedSettings');
    if (description.includes('generated export')) return t('admin.generatedExport');
    if (description.includes('completed import')) return t('admin.completedImport');
    if (description.includes('error occurred')) return t('admin.errorOccurred');
    if (description.includes('maintenance started')) return t('admin.maintenanceStarted');
    
    return description;
  };

  const translateRelativeTime = (time: string): string => {
    if (time === 'just now') return t('time.justNow');
    
    const num = time.match(/\d+/)?.[0] || '';
    
    if (time.includes('second')) return `${num} ${t('time.secondsAgo')}`;
    if (time.includes('minute')) return `${num} ${t('time.minutesAgo')}`;
    if (time.includes('hour')) return `${num} ${t('time.hoursAgo')}`;
    if (time.includes('day')) return `${num} ${t('time.daysAgo')}`;
    if (time.includes('week')) return `${num} ${t('time.weeksAgo')}`;
    if (time.includes('month')) return `${num} ${t('time.monthsAgo')}`;
    if (time.includes('year')) return `${num} ${t('time.yearsAgo')}`;
    
    return time;
  };

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    loadActivities();
  };

  const handlePageChange = (newPage: number) => {
    setPagination(prev => ({ ...prev, page: newPage }));
  };

  return (
    <>
      <style>
        {resolvedTheme === 'dark' && `
          .activities-dark * {
            color: #f3f4f6 !important;
          }
          .activities-dark .text-gray-500 {
            color: #9ca3af !important;
          }
          .activities-dark .text-gray-400 {
            color: #9ca3af !important;
          }
        `}
      </style>
      <div className={`space-y-6 p-6 relative overflow-hidden ${
        resolvedTheme === 'cosmic'
          ? 'bg-gradient-to-br from-black via-purple-900/20 to-cyan-900/20 min-h-screen'
          : resolvedTheme === 'dark'
          ? 'bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 min-h-screen activities-dark'
          : 'bg-gradient-to-br from-slate-50 to-blue-50 min-h-screen'
      }`}>
      {/* Cosmic Background Effects */}
      {resolvedTheme === 'cosmic' && (
        <>
          <div className="absolute inset-0 bg-gradient-to-r from-purple-500/5 via-transparent to-cyan-500/5 animate-pulse"></div>
          <div className="absolute top-0 left-1/4 w-96 h-96 bg-purple-500/10 rounded-full blur-3xl animate-float"></div>
          <div className="absolute bottom-0 right-1/4 w-96 h-96 bg-cyan-500/10 rounded-full blur-3xl animate-float" style={{animationDelay: '2s'}}></div>
          <div className="absolute top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2 w-64 h-64 bg-indigo-500/5 rounded-full blur-2xl animate-pulse" style={{animationDelay: '4s'}}></div>
        </>
      )}
      {/* Header and Filters */}
      <Card className={`backdrop-blur-xl shadow-xl relative z-10 ${
        resolvedTheme === 'cosmic'
          ? 'bg-black/30 border-cyan-500/30 cosmic-glow'
          : resolvedTheme === 'dark'
          ? 'bg-gray-900/90 border-gray-600 shadow-2xl'
          : 'bg-white/80 border-white/20'
      }`}>
        <CardHeader className="pb-4">
          <div className="flex items-center justify-between">
            <CardTitle className={`flex items-center gap-3 text-xl font-bold ${
              resolvedTheme === 'cosmic'
                ? 'text-cyan-200 cosmic-text-glow'
                : resolvedTheme === 'dark'
                ? 'text-gray-100'
                : 'text-gray-900'
            }`}>
              <div className={`w-8 h-8 rounded-lg flex items-center justify-center ${
                resolvedTheme === 'cosmic'
                  ? 'bg-gradient-to-r from-indigo-500 to-purple-600 cosmic-glow'
                  : resolvedTheme === 'dark'
                  ? 'bg-gradient-to-r from-gray-700 to-gray-600 shadow-lg'
                  : 'bg-gradient-to-r from-indigo-500 to-purple-600'
              }`}>
                <Clock className="h-5 w-5 text-white" />
              </div>
              {t('activities.title')}
            </CardTitle>
            <Button
              variant="outline"
              size="sm"
              onClick={loadActivities}
              className={`flex items-center gap-2 shadow-lg transition-all duration-200 ${
                resolvedTheme === 'cosmic'
                  ? 'cosmic-button cosmic-button-glow border-cyan-500/50 text-cyan-200 hover:bg-cyan-900/40 hover:border-cyan-400/70'
                  : resolvedTheme === 'dark'
                  ? 'border-gray-500 text-gray-200 hover:bg-gray-700/80 hover:border-gray-400 bg-gray-800/50'
                  : 'border-gray-400 text-gray-700 hover:bg-gray-100 hover:border-gray-500 bg-white'
              }`}
            >
              <RefreshCw className="h-4 w-4" />
              {t('common.refresh')}
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          {/* Filters Row */}
          <div className="flex flex-col lg:flex-row gap-4 mb-6">
            <form onSubmit={handleSearch} className="flex-1 flex gap-2">
              <div className="relative flex-1">
                <Search className={`absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 ${
                  resolvedTheme === 'cosmic'
                    ? 'text-cyan-400'
                    : resolvedTheme === 'dark'
                    ? 'text-gray-400'
                    : 'text-gray-400'
                }`} />
                <Input
                  type="text"
                  placeholder={t('activities.searchPlaceholder')}
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className={`pl-10 ${
                    resolvedTheme === 'cosmic' ? 'cosmic-input' : ''
                  }`}
                />
              </div>
              <Button 
                type="submit" 
                variant="outline"
                className={`${
                  resolvedTheme === 'cosmic'
                    ? 'cosmic-button cosmic-button-glow border-cyan-500/30 text-cyan-200 hover:bg-cyan-900/30'
                    : resolvedTheme === 'dark'
                    ? 'border-gray-600 text-gray-200 hover:bg-gray-700 bg-gray-800/50'
                    : 'border-gray-300 text-gray-700 hover:bg-gray-100'
                }`}
              >
                {t('common.search')}
              </Button>
            </form>
            
            <Select value={filterType} onValueChange={setFilterType}>
              <SelectTrigger className={`w-[200px] ${
                resolvedTheme === 'cosmic' ? 'cosmic-input' : ''
              }`}>
                <Filter className="h-4 w-4 mr-2" />
                <SelectValue placeholder={t('activities.filterByType')} />
              </SelectTrigger>
              <SelectContent className={`${
                resolvedTheme === 'cosmic'
                  ? 'bg-gray-800 border-cyan-500/30'
                  : resolvedTheme === 'dark'
                  ? 'bg-gray-800 border-gray-600'
                  : 'bg-white border-gray-200'
              }`}>
                <SelectItem value="all">{t('activities.allActivities')}</SelectItem>
                <SelectItem value="user_login">{t('activities.logins')}</SelectItem>
                <SelectItem value="user_logout">{t('activities.logouts')}</SelectItem>
                <SelectItem value="user_registered">{t('activities.registrations')}</SelectItem>
                <SelectItem value="user_updated">{t('activities.userUpdates')}</SelectItem>
                <SelectItem value="user_role_changed">{t('activities.roleChanges')}</SelectItem>
                <SelectItem value="user_deleted">{t('activities.userDeletions')}</SelectItem>
                <SelectItem value="query_executed">{t('activities.queries')}</SelectItem>
                <SelectItem value="system_error">{t('activities.errors')}</SelectItem>
              </SelectContent>
            </Select>
            
            <Select value={dateFilter} onValueChange={setDateFilter}>
              <SelectTrigger className={`w-[180px] ${
                resolvedTheme === 'cosmic' ? 'cosmic-input' : ''
              }`}>
                <Calendar className="h-4 w-4 mr-2" />
                <SelectValue placeholder={t('activities.dateRange')} />
              </SelectTrigger>
              <SelectContent className={`${
                resolvedTheme === 'cosmic'
                  ? 'bg-gray-800 border-cyan-500/30'
                  : resolvedTheme === 'dark'
                  ? 'bg-gray-800 border-gray-600'
                  : 'bg-white border-gray-200'
              }`}>
                <SelectItem value="all">{t('activities.allTime')}</SelectItem>
                <SelectItem value="today">{t('activities.today')}</SelectItem>
                <SelectItem value="yesterday">{t('activities.yesterday')}</SelectItem>
                <SelectItem value="week">{t('activities.last7Days')}</SelectItem>
                <SelectItem value="month">{t('activities.last30Days')}</SelectItem>
              </SelectContent>
            </Select>
          </div>

          {/* Activities List */}
          {loading ? (
            <div className="flex items-center justify-center py-12">
              <div className="text-center">
                <div className={`w-8 h-8 border-3 rounded-full animate-spin mx-auto mb-2 ${
                  resolvedTheme === 'cosmic'
                    ? 'border-cyan-200 border-t-cyan-400'
                    : resolvedTheme === 'dark'
                    ? 'border-purple-200 border-t-purple-600'
                    : 'border-blue-200 border-t-blue-600'
                }`}></div>
                <p className={`text-sm ${
                  resolvedTheme === 'cosmic'
                    ? 'text-cyan-200'
                    : resolvedTheme === 'dark'
                    ? 'text-gray-300'
                    : 'text-gray-500'
                }`}>{t('activities.loading')}</p>
              </div>
            </div>
          ) : activities.length === 0 ? (
            <div className="text-center py-12">
              <Activity className={`w-12 h-12 mx-auto mb-3 ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-300'
                  : resolvedTheme === 'dark'
                  ? 'text-gray-400'
                  : 'text-gray-300'
              }`} />
              <p className={`${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-200'
                  : resolvedTheme === 'dark'
                  ? 'text-gray-300'
                  : 'text-gray-500'
              }`}>{t('activities.noActivitiesFound')}</p>
              <p className={`text-sm mt-1 ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-300'
                  : resolvedTheme === 'dark'
                  ? 'text-gray-400'
                  : 'text-gray-400'
              }`}>{t('activities.tryAdjustingFilters')}</p>
            </div>
          ) : (
            <>
              <div className="space-y-3 relative z-10">
                {activities.map((activity) => {
                  const colorClasses = activityService.getColorClasses(activity.color, resolvedTheme || 'light');
                  const IconComponent = getActivityIcon(activity.icon);
                  
                  return (
                    <div 
                      key={activity.id}
                      className={`flex items-start gap-4 p-4 ${colorClasses.bg} rounded-xl border ${colorClasses.border} hover:shadow-md transition-all duration-300 ${
                        resolvedTheme === 'cosmic' 
                          ? 'cosmic-card cosmic-glow hover:bg-black/40 hover:border-cyan-500/50' 
                          : resolvedTheme === 'dark'
                          ? 'bg-gray-800/50 border-gray-700 hover:bg-gray-800/80 hover:border-gray-600'
                          : 'bg-white border-gray-200 hover:bg-gray-50'
                      }`}
                    >
                      <div className={`w-10 h-10 rounded-full flex items-center justify-center flex-shrink-0 ${
                        resolvedTheme === 'cosmic' 
                          ? `bg-gradient-to-r from-${activity.color}-500 to-${activity.color}-600 cosmic-glow cosmic-pulse-glow`
                          : resolvedTheme === 'dark' 
                          ? `bg-gradient-to-r from-${activity.color}-600 to-${activity.color}-700 shadow-lg`
                          : `bg-${activity.color}-500`
                      }`}>
                        <IconComponent className={`h-5 w-5 ${
                          resolvedTheme === 'cosmic' ? 'text-white cosmic-text-glow' : 'text-white'
                        }`} />
                      </div>
                      <div className="flex-1 min-w-0">
                        <div className="flex items-start justify-between gap-4">
                          <div className="flex-1">
                            <div className="flex items-center gap-2 mb-1">
                              <p className={`font-medium ${
                                resolvedTheme === 'cosmic' 
                                  ? 'text-cyan-100 cosmic-text-glow' 
                                  : colorClasses.text
                              }`}>{translateActivityTitle(activity.activity_title)}</p>
                              <Badge variant="outline" className={`text-xs ${
                                resolvedTheme === 'cosmic'
                                  ? 'bg-cyan-900/30 text-cyan-200 border-cyan-500/30 cosmic-glow'
                                  : resolvedTheme === 'dark'
                                  ? 'bg-gray-800/50 text-gray-200 border-gray-600'
                                  : 'bg-gray-100 text-gray-700 border-gray-300'
                              }`}>
                                {getActivityTypeLabel(activity.activity_type)}
                              </Badge>
                            </div>
                            <p className={`text-sm ${
                              resolvedTheme === 'cosmic' 
                                ? 'text-cyan-300 opacity-90' 
                                : `${colorClasses.text} opacity-80`
                            }`}>
                              {translateActivityDescription(activity.activity_description) || activity.user_email || t('admin.systemActivity')}
                            </p>
                            {activity.metadata && Object.keys(activity.metadata).length > 0 && (
                              <div className={`mt-2 text-xs ${
                                resolvedTheme === 'cosmic'
                                  ? 'text-cyan-300'
                                  : resolvedTheme === 'dark'
                                  ? 'text-gray-400'
                                  : 'text-gray-500'
                              }`}>
                                {activity.metadata.email && (
                                  <span className="mr-3">Email: {activity.metadata.email}</span>
                                )}
                                {activity.metadata.old_role && activity.metadata.new_role && (
                                  <span>Role: {activity.metadata.old_role} → {activity.metadata.new_role}</span>
                                )}
                              </div>
                            )}
                          </div>
                          <div className="text-right flex-shrink-0">
                            <p className={`text-xs ${
                              resolvedTheme === 'cosmic'
                                ? 'text-cyan-300'
                                : resolvedTheme === 'dark'
                                ? 'text-gray-400'
                                : 'text-gray-500'
                            }`}>{translateRelativeTime(activity.relative_time)}</p>
                            {activity.created_at && (
                              <p className={`text-xs mt-1 ${
                                resolvedTheme === 'cosmic'
                                  ? 'text-cyan-400'
                                  : resolvedTheme === 'dark'
                                  ? 'text-gray-500'
                                  : 'text-gray-400'
                              }`}>
                                {format(new Date(activity.created_at), 'MMM d, yyyy HH:mm')}
                              </p>
                            )}
                          </div>
                        </div>
                        {activity.ip_address && (
                          <div className={`mt-2 flex items-center gap-4 text-xs ${
                            resolvedTheme === 'cosmic'
                              ? 'text-cyan-400'
                              : resolvedTheme === 'dark'
                              ? 'text-gray-500'
                              : 'text-gray-400'
                          }`}>
                            <span>IP: {activity.ip_address}</span>
                            {activity.user_agent && (
                              <span className="truncate max-w-md" title={activity.user_agent}>
                                Browser: {activity.user_agent.split(' ')[0]}
                              </span>
                            )}
                          </div>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>

              {/* Pagination */}
              {pagination.totalPages > 1 && (
                <div className={`flex items-center justify-between mt-6 pt-4 relative z-10 ${
                  resolvedTheme === 'cosmic'
                    ? 'border-t border-cyan-500/30 cosmic-glow'
                    : resolvedTheme === 'dark'
                    ? 'border-t border-gray-700'
                    : 'border-t border-gray-200'
                }`}>
                  <p className={`text-sm font-semibold ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-100'
                      : resolvedTheme === 'dark'
                      ? 'text-gray-100'
                      : 'text-gray-600'
                  }`}>
                    {t('activities.showing')} <span className={`font-bold ${
                      resolvedTheme === 'cosmic'
                        ? 'text-cyan-300'
                        : resolvedTheme === 'dark'
                        ? 'text-purple-300'
                        : 'text-purple-600'
                    }`}>{((pagination.page - 1) * pagination.limit) + 1}</span> {t('activities.to')}{' '}
                    <span className={`font-bold ${
                      resolvedTheme === 'cosmic'
                        ? 'text-cyan-300'
                        : resolvedTheme === 'dark'
                        ? 'text-purple-300'
                        : 'text-purple-600'
                    }`}>{Math.min(pagination.page * pagination.limit, pagination.total)}</span> {t('activities.of')}{' '}
                    <span className={`font-bold ${
                      resolvedTheme === 'cosmic'
                        ? 'text-cyan-300'
                        : resolvedTheme === 'dark'
                        ? 'text-purple-300'
                        : 'text-purple-600'
                    }`}>{pagination.total}</span> {t('activities.activities')}
                  </p>
                  <div className="flex items-center gap-2">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => handlePageChange(pagination.page - 1)}
                      disabled={pagination.page === 1}
                      className={`${
                        resolvedTheme === 'cosmic'
                          ? 'cosmic-button cosmic-button-glow border-cyan-500/30 text-cyan-300 hover:bg-cyan-900/30 disabled:opacity-50'
                          : resolvedTheme === 'dark'
                          ? 'border-gray-700 text-gray-200 hover:bg-gray-800 disabled:opacity-50 bg-gray-900/50'
                          : 'border-gray-300 text-gray-700 hover:bg-gray-100'
                      }`}
                    >
                      <ChevronLeft className="h-4 w-4" />
                      {t('common.previous')}
                    </Button>
                    <div className="flex items-center gap-1">
                      {Array.from({ length: Math.min(5, pagination.totalPages) }, (_, i) => {
                        const pageNum = i + 1;
                        return (
                          <Button
                            key={pageNum}
                            variant={pagination.page === pageNum ? 'default' : 'outline'}
                            size="sm"
                            onClick={() => handlePageChange(pageNum)}
                            className={`w-10 ${
                              pagination.page === pageNum
                                ? resolvedTheme === 'cosmic'
                                  ? 'bg-cyan-600 hover:bg-cyan-700 text-white'
                                  : resolvedTheme === 'dark'
                                  ? 'bg-gray-800 text-white border-gray-600'
                                  : 'bg-purple-600 hover:bg-purple-700 text-white'
                                : resolvedTheme === 'cosmic'
                                ? 'cosmic-button cosmic-button-glow border-cyan-500/30 text-cyan-300 hover:bg-cyan-900/30'
                                : resolvedTheme === 'dark'
                                ? 'border-gray-700 text-gray-200 hover:bg-gray-800 bg-gray-900/50'
                                : 'hover:bg-purple-50'
                            }`}
                          >
                            {pageNum}
                          </Button>
                        );
                      })}
                      {pagination.totalPages > 5 && (
                        <span className={`px-2 ${
                          resolvedTheme === 'cosmic'
                            ? 'text-cyan-300'
                            : resolvedTheme === 'dark'
                            ? 'text-gray-300'
                            : 'text-gray-500'
                        }`}>...</span>
                      )}
                    </div>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => handlePageChange(pagination.page + 1)}
                      disabled={pagination.page === pagination.totalPages}
                      className={`${
                        resolvedTheme === 'cosmic'
                          ? 'cosmic-button cosmic-button-glow border-cyan-500/30 text-cyan-300 hover:bg-cyan-900/30 disabled:opacity-50'
                          : resolvedTheme === 'dark'
                          ? 'border-gray-700 text-gray-200 hover:bg-gray-800 disabled:opacity-50 bg-gray-900/50'
                          : 'border-gray-300 text-gray-700 hover:bg-gray-100'
                      }`}
                    >
                      {t('common.next')}
                      <ChevronRight className="h-4 w-4" />
                    </Button>
                  </div>
                </div>
              )}
            </>
          )}
        </CardContent>
      </Card>
      </div>
    </>
  );
};