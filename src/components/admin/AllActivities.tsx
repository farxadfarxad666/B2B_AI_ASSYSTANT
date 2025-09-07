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

interface PaginationInfo {
  page: number;
  limit: number;
  total: number;
  totalPages: number;
}

export const AllActivities: React.FC = () => {
  const [activities, setActivities] = useState<ActivityType[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [filterType, setFilterType] = useState('all');
  const [dateFilter, setDateFilter] = useState('all');
  const [pagination, setPagination] = useState<PaginationInfo>({
    page: 1,
    limit: 20,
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
    const labels: { [key: string]: string } = {
      'user_registered': 'User Registered',
      'user_login': 'User Login',
      'user_logout': 'User Logout',
      'user_updated': 'User Updated',
      'user_deleted': 'User Deleted',
      'user_role_changed': 'Role Changed',
      'connection_added': 'Connection Added',
      'connection_updated': 'Connection Updated',
      'connection_deleted': 'Connection Deleted',
      'connection_tested': 'Connection Tested',
      'query_executed': 'Query Executed',
      'query_milestone': 'Query Milestone',
      'query_failed': 'Query Failed',
      'tenant_created': 'Tenant Created',
      'tenant_updated': 'Tenant Updated',
      'tenant_deleted': 'Tenant Deleted',
      'settings_changed': 'Settings Changed',
      'export_generated': 'Export Generated',
      'import_completed': 'Import Completed',
      'system_error': 'System Error',
      'system_maintenance': 'System Maintenance'
    };
    return labels[type] || type;
  };

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    loadActivities();
  };

  const handlePageChange = (newPage: number) => {
    setPagination(prev => ({ ...prev, page: newPage }));
  };

  return (
    <div className="space-y-6">
      {/* Header and Filters */}
      <Card className="bg-white/80 backdrop-blur-xl shadow-xl border border-white/20">
        <CardHeader className="pb-4">
          <div className="flex items-center justify-between">
            <CardTitle className="flex items-center gap-3 text-xl">
              <div className="w-8 h-8 bg-gradient-to-r from-indigo-500 to-purple-600 rounded-lg flex items-center justify-center">
                <Clock className="h-5 w-5 text-white" />
              </div>
              Activity History
            </CardTitle>
            <Button
              variant="outline"
              size="sm"
              onClick={loadActivities}
              className="flex items-center gap-2"
            >
              <RefreshCw className="h-4 w-4" />
              Refresh
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          {/* Filters Row */}
          <div className="flex flex-col lg:flex-row gap-4 mb-6">
            <form onSubmit={handleSearch} className="flex-1 flex gap-2">
              <div className="relative flex-1">
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
                <Input
                  type="text"
                  placeholder="Search activities..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="pl-10"
                />
              </div>
              <Button type="submit" variant="outline">
                Search
              </Button>
            </form>
            
            <Select value={filterType} onValueChange={setFilterType}>
              <SelectTrigger className="w-[200px]">
                <Filter className="h-4 w-4 mr-2" />
                <SelectValue placeholder="Filter by type" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Activities</SelectItem>
                <SelectItem value="user_login">Logins</SelectItem>
                <SelectItem value="user_logout">Logouts</SelectItem>
                <SelectItem value="user_registered">Registrations</SelectItem>
                <SelectItem value="user_updated">User Updates</SelectItem>
                <SelectItem value="user_role_changed">Role Changes</SelectItem>
                <SelectItem value="user_deleted">User Deletions</SelectItem>
                <SelectItem value="query_executed">Queries</SelectItem>
                <SelectItem value="system_error">Errors</SelectItem>
              </SelectContent>
            </Select>
            
            <Select value={dateFilter} onValueChange={setDateFilter}>
              <SelectTrigger className="w-[180px]">
                <Calendar className="h-4 w-4 mr-2" />
                <SelectValue placeholder="Date range" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Time</SelectItem>
                <SelectItem value="today">Today</SelectItem>
                <SelectItem value="yesterday">Yesterday</SelectItem>
                <SelectItem value="week">Last 7 Days</SelectItem>
                <SelectItem value="month">Last 30 Days</SelectItem>
              </SelectContent>
            </Select>
          </div>

          {/* Activities List */}
          {loading ? (
            <div className="flex items-center justify-center py-12">
              <div className="text-center">
                <div className="w-8 h-8 border-3 border-blue-200 border-t-blue-600 rounded-full animate-spin mx-auto mb-2"></div>
                <p className="text-sm text-gray-500">Loading activities...</p>
              </div>
            </div>
          ) : activities.length === 0 ? (
            <div className="text-center py-12">
              <Activity className="w-12 h-12 text-gray-300 mx-auto mb-3" />
              <p className="text-gray-500">No activities found</p>
              <p className="text-sm text-gray-400 mt-1">Try adjusting your filters</p>
            </div>
          ) : (
            <>
              <div className="space-y-3">
                {activities.map((activity) => {
                  const colorClasses = activityService.getColorClasses(activity.color);
                  const IconComponent = getActivityIcon(activity.icon);
                  
                  return (
                    <div 
                      key={activity.id}
                      className={`flex items-start gap-4 p-4 ${colorClasses.bg} rounded-xl border ${colorClasses.border} hover:shadow-md transition-shadow duration-200`}
                    >
                      <div className={`w-10 h-10 bg-${activity.color}-500 rounded-full flex items-center justify-center flex-shrink-0`}>
                        <IconComponent className="h-5 w-5 text-white" />
                      </div>
                      <div className="flex-1 min-w-0">
                        <div className="flex items-start justify-between gap-4">
                          <div className="flex-1">
                            <div className="flex items-center gap-2 mb-1">
                              <p className="font-medium text-gray-900">{activity.activity_title}</p>
                              <Badge variant="outline" className="text-xs">
                                {getActivityTypeLabel(activity.activity_type)}
                              </Badge>
                            </div>
                            <p className="text-sm text-gray-600">
                              {activity.activity_description || activity.user_email || 'System activity'}
                            </p>
                            {activity.metadata && Object.keys(activity.metadata).length > 0 && (
                              <div className="mt-2 text-xs text-gray-500">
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
                            <p className="text-xs text-gray-500">{activity.relative_time}</p>
                            {activity.created_at && (
                              <p className="text-xs text-gray-400 mt-1">
                                {format(new Date(activity.created_at), 'MMM d, yyyy HH:mm')}
                              </p>
                            )}
                          </div>
                        </div>
                        {activity.ip_address && (
                          <div className="mt-2 flex items-center gap-4 text-xs text-gray-400">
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
                <div className="flex items-center justify-between mt-6 pt-4 border-t">
                  <p className="text-sm text-gray-600">
                    Showing {((pagination.page - 1) * pagination.limit) + 1} to{' '}
                    {Math.min(pagination.page * pagination.limit, pagination.total)} of{' '}
                    {pagination.total} activities
                  </p>
                  <div className="flex items-center gap-2">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => handlePageChange(pagination.page - 1)}
                      disabled={pagination.page === 1}
                    >
                      <ChevronLeft className="h-4 w-4" />
                      Previous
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
                            className="w-10"
                          >
                            {pageNum}
                          </Button>
                        );
                      })}
                      {pagination.totalPages > 5 && (
                        <span className="px-2 text-gray-500">...</span>
                      )}
                    </div>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => handlePageChange(pagination.page + 1)}
                      disabled={pagination.page === pagination.totalPages}
                    >
                      Next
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
  );
};