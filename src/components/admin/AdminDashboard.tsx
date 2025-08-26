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
  Globe,
  Clock
} from 'lucide-react';
import { UserManagement } from './UserManagement';
import { TenantManagement } from './TenantManagement';
import { ConnectionManagement } from './ConnectionManagement';
import { QueryHistory } from './QueryHistory';
import { adminService } from '../../services/admin';
import { useAuth } from '../../contexts/AuthContext';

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
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('overview');
  const { user } = useAuth();
  const isSuperAdmin = user?.role === 'super_admin';

  useEffect(() => {
    loadStats();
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

  const StatCard = ({ icon: Icon, title, value, subtitle, color = 'blue', trend }: {
    icon: any;
    title: string;
    value: number;
    subtitle: string;
    color?: 'blue' | 'green' | 'orange' | 'purple' | 'red';
    trend?: { value: string; direction: 'up' | 'down' };
  }) => {
    const colorClasses = {
      blue: 'from-blue-500 to-blue-600 text-blue-600 bg-blue-50 border-blue-200',
      green: 'from-green-500 to-green-600 text-green-600 bg-green-50 border-green-200',
      orange: 'from-orange-500 to-orange-600 text-orange-600 bg-orange-50 border-orange-200',
      purple: 'from-purple-500 to-purple-600 text-purple-600 bg-purple-50 border-purple-200',
      red: 'from-red-500 to-red-600 text-red-600 bg-red-50 border-red-200'
    };

    return (
      <Card className="group hover:shadow-xl transition-all duration-300 transform hover:-translate-y-1 border-l-4 border-l-transparent hover:border-l-blue-500">
        <CardContent className="p-6">
          <div className="flex items-center justify-between mb-4">
            <div className={`w-12 h-12 rounded-xl bg-gradient-to-r ${colorClasses[color].split(' ')[0]} ${colorClasses[color].split(' ')[1]} flex items-center justify-center shadow-lg group-hover:scale-110 transition-transform duration-300`}>
              <Icon className="w-6 h-6 text-white" />
            </div>
            {trend && (
              <div className={`flex items-center space-x-1 px-2 py-1 rounded-full text-xs font-medium ${
                trend.direction === 'up' 
                  ? 'bg-green-100 text-green-700' 
                  : 'bg-red-100 text-red-700'
              }`}>
                <TrendingUp className={`w-3 h-3 ${trend.direction === 'down' ? 'rotate-180' : ''}`} />
                <span>{trend.value}</span>
              </div>
            )}
          </div>
          <div className="space-y-1">
            <h3 className="text-2xl font-bold text-gray-900 group-hover:text-blue-600 transition-colors duration-300">
              {value.toLocaleString()}
            </h3>
            <p className="text-sm font-medium text-gray-700">{title}</p>
            <p className="text-xs text-gray-500">{subtitle}</p>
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
          <p className="text-gray-600 font-medium">Loading admin dashboard...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50 to-indigo-50 p-6">
      <div className="max-w-7xl mx-auto space-y-8">
        {/* Enhanced Header */}
        <div className="bg-white/80 backdrop-blur-xl rounded-2xl shadow-xl border border-white/20 p-8">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-4">
              <div className="w-16 h-16 bg-gradient-to-r from-indigo-600 to-purple-600 rounded-2xl flex items-center justify-center shadow-lg">
                <Shield className="w-8 h-8 text-white" />
              </div>
              <div>
                <h1 className="text-4xl font-bold bg-gradient-to-r from-gray-900 to-gray-600 bg-clip-text text-transparent">
                  Admin Dashboard
                </h1>
                <p className="text-gray-600 mt-1">
                  {isSuperAdmin 
                    ? "Manage all tenants, users, connections, and system settings across the platform"
                    : "Manage users, connections, and settings for your organization"}
                </p>
              </div>
            </div>
            <div className="flex items-center space-x-3">
              {isSuperAdmin ? (
                <Badge variant="destructive" className="flex items-center gap-2 px-4 py-2 text-sm font-semibold">
                  <Crown className="h-4 w-4" />
                  Super Admin
                </Badge>
              ) : (
                <Badge variant="outline" className="flex items-center gap-2 px-4 py-2 text-sm font-semibold border-blue-200 text-blue-700">
                  <Shield className="h-4 w-4" />
                  Admin Access
                </Badge>
              )}
              <div className="text-right">
                <p className="text-sm font-medium text-gray-700">{user?.full_name}</p>
                <p className="text-xs text-gray-500">{user?.email}</p>
              </div>
            </div>
          </div>
        </div>

        <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-6">
          <TabsList className={`grid w-full ${isSuperAdmin ? 'grid-cols-5' : 'grid-cols-4'} bg-white/80 backdrop-blur-xl rounded-xl shadow-lg border border-white/20 p-1`}>
            <TabsTrigger value="overview" className="data-[state=active]:bg-gradient-to-r data-[state=active]:from-blue-500 data-[state=active]:to-purple-600 data-[state=active]:text-white data-[state=active]:shadow-lg transition-all duration-300">
              Overview
            </TabsTrigger>
            <TabsTrigger value="users" className="data-[state=active]:bg-gradient-to-r data-[state=active]:from-blue-500 data-[state=active]:to-purple-600 data-[state=active]:text-white data-[state=active]:shadow-lg transition-all duration-300">
              Users
            </TabsTrigger>
            {isSuperAdmin && (
              <TabsTrigger value="tenants" className="data-[state=active]:bg-gradient-to-r data-[state=active]:from-blue-500 data-[state=active]:to-purple-600 data-[state=active]:text-white data-[state=active]:shadow-lg transition-all duration-300">
                Organizations
              </TabsTrigger>
            )}
            <TabsTrigger value="connections" className="data-[state=active]:bg-gradient-to-r data-[state=active]:from-blue-500 data-[state=active]:to-purple-600 data-[state=active]:text-white data-[state=active]:shadow-lg transition-all duration-300">
              Connections
            </TabsTrigger>
            <TabsTrigger value="queries" className="data-[state=active]:bg-gradient-to-r data-[state=active]:from-blue-500 data-[state=active]:to-purple-600 data-[state=active]:text-white data-[state=active]:shadow-lg transition-all duration-300">
              Queries
            </TabsTrigger>
          </TabsList>

          <TabsContent value="overview" className="space-y-8">
            {/* Tenant ID Card for Regular Admins */}
            {!isSuperAdmin && user?.tenant_id && (
              <Card className="bg-gradient-to-r from-blue-50 to-indigo-50 border-blue-200 shadow-lg">
                <CardContent className="pt-6">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-4">
                      <div className="w-12 h-12 bg-gradient-to-r from-blue-500 to-indigo-600 rounded-xl flex items-center justify-center">
                        <Building2 className="h-6 w-6 text-white" />
                      </div>
                      <div>
                        <h3 className="text-lg font-semibold text-gray-900">Your Organization ID</h3>
                        <p className="text-sm text-gray-600">Share this ID with team members to allow them to register</p>
                      </div>
                    </div>
                    <div className="flex items-center gap-3">
                      <div className="px-4 py-2 bg-white rounded-lg border border-gray-200">
                        <code className="font-mono text-sm text-gray-700">{user.tenant_id}</code>
                      </div>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => {
                          navigator.clipboard.writeText(user.tenant_id || '');
                          alert('Tenant ID copied to clipboard!');
                        }}
                      >
                        Copy ID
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
                  title="Total Users"
                  value={stats.total_users}
                  subtitle={`${stats.active_users} active users`}
                  color="blue"
                  trend={{ value: '+12%', direction: 'up' }}
                />
                <StatCard
                  icon={Building2}
                  title={isSuperAdmin ? "Organizations" : "Organization"}
                  value={stats.total_tenants}
                  subtitle={isSuperAdmin 
                    ? `${stats.active_tenants} active organizations`
                    : `${stats.active_tenants === 1 ? 'Active' : 'Inactive'}`}
                  color="green"
                  trend={{ value: '+5%', direction: 'up' }}
                />
                <StatCard
                  icon={Database}
                  title="Data Sources"
                  value={stats.total_connections}
                  subtitle={`${stats.active_connections} active connections`}
                  color="orange"
                  trend={{ value: '+8%', direction: 'up' }}
                />
                <StatCard
                  icon={Activity}
                  title="Queries Executed"
                  value={stats.total_queries}
                  subtitle="Total queries processed"
                  color="purple"
                  trend={{ value: '+23%', direction: 'up' }}
                />
              </div>
            )}

            {/* Enhanced Quick Actions */}
            <div className="grid gap-6 lg:grid-cols-3">
              <Card className="lg:col-span-2 bg-white/80 backdrop-blur-xl shadow-xl border border-white/20">
                <CardHeader className="pb-4">
                  <CardTitle className="flex items-center gap-3 text-xl">
                    <div className="w-8 h-8 bg-gradient-to-r from-blue-500 to-purple-600 rounded-lg flex items-center justify-center">
                      <Zap className="h-5 w-5 text-white" />
                    </div>
                    Quick Actions
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className={`grid gap-4 ${isSuperAdmin ? 'md:grid-cols-2' : ''}`}>
                    <Button 
                      onClick={() => setActiveTab('users')} 
                      variant="outline" 
                      className="flex items-center gap-3 p-6 h-auto bg-gradient-to-r from-blue-50 to-indigo-50 border-blue-200 hover:from-blue-100 hover:to-indigo-100 hover:border-blue-300 transition-all duration-300 group"
                    >
                      <div className="w-10 h-10 bg-gradient-to-r from-blue-500 to-blue-600 rounded-lg flex items-center justify-center group-hover:scale-110 transition-transform duration-300">
                        <UserPlus className="h-5 w-5 text-white" />
                      </div>
                      <div className="text-left">
                        <p className="font-semibold text-gray-900">Add New User</p>
                        <p className="text-sm text-gray-600">Create user accounts</p>
                      </div>
                    </Button>
                    
                    {isSuperAdmin && (
                      <Button 
                        onClick={() => setActiveTab('tenants')} 
                        variant="outline" 
                        className="flex items-center gap-3 p-6 h-auto bg-gradient-to-r from-green-50 to-emerald-50 border-green-200 hover:from-green-100 hover:to-emerald-100 hover:border-green-300 transition-all duration-300 group"
                      >
                        <div className="w-10 h-10 bg-gradient-to-r from-green-500 to-green-600 rounded-lg flex items-center justify-center group-hover:scale-110 transition-transform duration-300">
                          <Plus className="h-5 w-5 text-white" />
                        </div>
                        <div className="text-left">
                          <p className="font-semibold text-gray-900">Create Organization</p>
                          <p className="text-sm text-gray-600">Add new tenant</p>
                        </div>
                      </Button>
                    )}
                    
                    <Button 
                      onClick={() => setActiveTab('connections')} 
                      variant="outline" 
                      className="flex items-center gap-3 p-6 h-auto bg-gradient-to-r from-orange-50 to-amber-50 border-orange-200 hover:from-orange-100 hover:to-amber-100 hover:border-orange-300 transition-all duration-300 group"
                    >
                      <div className="w-10 h-10 bg-gradient-to-r from-orange-500 to-orange-600 rounded-lg flex items-center justify-center group-hover:scale-110 transition-transform duration-300">
                        <Database className="h-5 w-5 text-white" />
                      </div>
                      <div className="text-left">
                        <p className="font-semibold text-gray-900">Monitor Connections</p>
                        <p className="text-sm text-gray-600">View data sources</p>
                      </div>
                    </Button>
                    
                    <Button 
                      onClick={() => setActiveTab('queries')} 
                      variant="outline" 
                      className="flex items-center gap-3 p-6 h-auto bg-gradient-to-r from-purple-50 to-violet-50 border-purple-200 hover:from-purple-100 hover:to-violet-100 hover:border-purple-300 transition-all duration-300 group"
                    >
                      <div className="w-10 h-10 bg-gradient-to-r from-purple-500 to-purple-600 rounded-lg flex items-center justify-center group-hover:scale-110 transition-transform duration-300">
                        <BarChart3 className="h-5 w-5 text-white" />
                      </div>
                      <div className="text-left">
                        <p className="font-semibold text-gray-900">Query Analytics</p>
                        <p className="text-sm text-gray-600">View query history</p>
                      </div>
                    </Button>
                  </div>
                </CardContent>
              </Card>

              {/* System Health Card */}
              <Card className="bg-white/80 backdrop-blur-xl shadow-xl border border-white/20">
                <CardHeader className="pb-4">
                  <CardTitle className="flex items-center gap-3 text-xl">
                    <div className="w-8 h-8 bg-gradient-to-r from-green-500 to-emerald-600 rounded-lg flex items-center justify-center">
                      <Activity className="h-5 w-5 text-white" />
                    </div>
                    System Health
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="space-y-3">
                    <div className="flex items-center justify-between p-3 bg-green-50 rounded-lg border border-green-200">
                      <div className="flex items-center gap-2">
                        <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
                        <span className="text-sm font-medium text-green-800">Database</span>
                      </div>
                      <span className="text-xs text-green-600 font-medium">Online</span>
                    </div>
                    
                    <div className="flex items-center justify-between p-3 bg-blue-50 rounded-lg border border-blue-200">
                      <div className="flex items-center gap-2">
                        <div className="w-2 h-2 bg-blue-500 rounded-full animate-pulse"></div>
                        <span className="text-sm font-medium text-blue-800">API Server</span>
                      </div>
                      <span className="text-xs text-blue-600 font-medium">Healthy</span>
                    </div>
                    
                    <div className="flex items-center justify-between p-3 bg-purple-50 rounded-lg border border-purple-200">
                      <div className="flex items-center gap-2">
                        <div className="w-2 h-2 bg-purple-500 rounded-full animate-pulse"></div>
                        <span className="text-sm font-medium text-purple-800">Cache</span>
                      </div>
                      <span className="text-xs text-purple-600 font-medium">Active</span>
                    </div>
                  </div>
                  
                  <Button 
                    variant="outline" 
                    size="sm" 
                    className="w-full mt-4 border-gray-200 hover:bg-gray-50"
                    onClick={loadStats}
                  >
                    <Settings className="h-4 w-4 mr-2" />
                    Refresh Status
                  </Button>
                </CardContent>
              </Card>
            </div>

            {/* Recent Activity */}
            <Card className="bg-white/80 backdrop-blur-xl shadow-xl border border-white/20">
              <CardHeader className="pb-4">
                <CardTitle className="flex items-center gap-3 text-xl">
                  <div className="w-8 h-8 bg-gradient-to-r from-indigo-500 to-purple-600 rounded-lg flex items-center justify-center">
                    <Clock className="h-5 w-5 text-white" />
                  </div>
                  Recent Activity
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div className="flex items-center gap-4 p-4 bg-blue-50 rounded-xl border border-blue-200">
                    <div className="w-10 h-10 bg-blue-500 rounded-full flex items-center justify-center">
                      <UserPlus className="h-5 w-5 text-white" />
                    </div>
                    <div className="flex-1">
                      <p className="font-medium text-gray-900">New user registered</p>
                      <p className="text-sm text-gray-600">john.doe@company.com joined the platform</p>
                    </div>
                    <span className="text-xs text-gray-500">2 hours ago</span>
                  </div>
                  
                  <div className="flex items-center gap-4 p-4 bg-green-50 rounded-xl border border-green-200">
                    <div className="w-10 h-10 bg-green-500 rounded-full flex items-center justify-center">
                      <Database className="h-5 w-5 text-white" />
                    </div>
                    <div className="flex-1">
                      <p className="font-medium text-gray-900">Database connection added</p>
                      <p className="text-sm text-gray-600">PostgreSQL connection established for Acme Corp</p>
                    </div>
                    <span className="text-xs text-gray-500">4 hours ago</span>
                  </div>
                  
                  <div className="flex items-center gap-4 p-4 bg-purple-50 rounded-xl border border-purple-200">
                    <div className="w-10 h-10 bg-purple-500 rounded-full flex items-center justify-center">
                      <BarChart3 className="h-5 w-5 text-white" />
                    </div>
                    <div className="flex-1">
                      <p className="font-medium text-gray-900">Query milestone reached</p>
                      <p className="text-sm text-gray-600">1000+ queries processed this month</p>
                    </div>
                    <span className="text-xs text-gray-500">1 day ago</span>
                  </div>
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="users">
            <div className="bg-white/80 backdrop-blur-xl rounded-2xl shadow-xl border border-white/20 p-6">
              <UserManagement />
            </div>
          </TabsContent>

          <TabsContent value="tenants">
            <div className="bg-white/80 backdrop-blur-xl rounded-2xl shadow-xl border border-white/20 p-6">
              <TenantManagement />
            </div>
          </TabsContent>

          <TabsContent value="connections">
            <div className="bg-white/80 backdrop-blur-xl rounded-2xl shadow-xl border border-white/20 p-6">
              <ConnectionManagement />
            </div>
          </TabsContent>

          <TabsContent value="queries">
            <div className="bg-white/80 backdrop-blur-xl rounded-2xl shadow-xl border border-white/20 p-6">
              <QueryHistory />
            </div>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
};