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
  Crown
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

  const StatCard = ({ icon: Icon, title, value, subtitle, color = 'blue' }: {
    icon: any;
    title: string;
    value: number;
    subtitle: string;
    color?: 'blue' | 'green' | 'orange' | 'purple';
  }) => (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className="text-sm font-medium">{title}</CardTitle>
        <Icon className={`h-4 w-4 text-${color}-600`} />
      </CardHeader>
      <CardContent>
        <div className="text-2xl font-bold">{value.toLocaleString()}</div>
        <p className="text-xs text-muted-foreground">{subtitle}</p>
      </CardContent>
    </Card>
  );

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Admin Dashboard</h1>
          <p className="text-muted-foreground">
            {isSuperAdmin 
              ? "Manage all tenants, users, connections, and system settings across the platform"
              : "Manage users, connections, and settings for your organization"}
          </p>
        </div>
        <div className="flex items-center space-x-2">
          {isSuperAdmin ? (
            <Badge variant="destructive" className="flex items-center gap-1">
              <Crown className="h-3 w-3" />
              Super Admin
            </Badge>
          ) : (
            <Badge variant="outline" className="flex items-center gap-1">
              <Shield className="h-3 w-3" />
              Admin Access
            </Badge>
          )}
        </div>
      </div>

      <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-4">
        <TabsList className="grid w-full grid-cols-5">
          <TabsTrigger value="overview">Overview</TabsTrigger>
          <TabsTrigger value="users">Users</TabsTrigger>
          <TabsTrigger value="tenants">Tenants</TabsTrigger>
          <TabsTrigger value="connections">Connections</TabsTrigger>
          <TabsTrigger value="queries">Queries</TabsTrigger>
        </TabsList>

        <TabsContent value="overview" className="space-y-4">
          {/* Stats Grid */}
          {stats && (
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
              <StatCard
                icon={Users}
                title="Users"
                value={stats.total_users}
                subtitle={`${stats.active_users} active users`}
                color="blue"
              />
              <StatCard
                icon={Building2}
                title={isSuperAdmin ? "Tenants" : "Organization"}
                value={stats.total_tenants}
                subtitle={isSuperAdmin 
                  ? `${stats.active_tenants} active tenants`
                  : `${stats.active_tenants === 1 ? 'Active' : 'Inactive'}`}
                color="green"
              />
              <StatCard
                icon={Database}
                title="Connections"
                value={stats.total_connections}
                subtitle={`${stats.active_connections} active connections`}
                color="orange"
              />
              <StatCard
                icon={Activity}
                title="Queries"
                value={stats.total_queries}
                subtitle="Total queries executed"
                color="purple"
              />
            </div>
          )}

          {/* Quick Actions */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <TrendingUp className="h-5 w-5" />
                Quick Actions
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid gap-4 md:grid-cols-3">
                <Button 
                  onClick={() => setActiveTab('users')} 
                  variant="outline" 
                  className="flex items-center gap-2"
                >
                  <UserPlus className="h-4 w-4" />
                  Add New User
                </Button>
                <Button 
                  onClick={() => setActiveTab('tenants')} 
                  variant="outline" 
                  className="flex items-center gap-2"
                >
                  <Plus className="h-4 w-4" />
                  Create Tenant
                </Button>
                <Button 
                  onClick={() => setActiveTab('connections')} 
                  variant="outline" 
                  className="flex items-center gap-2"
                >
                  <Settings className="h-4 w-4" />
                  View Connections
                </Button>
              </div>
            </CardContent>
          </Card>

          {/* Recent Activity placeholder */}
          <Card>
            <CardHeader>
              <CardTitle>Recent Activity</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-muted-foreground">
                Activity monitoring will be displayed here. This includes recent user registrations, 
                tenant creations, and system events.
              </p>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="users">
          <UserManagement />
        </TabsContent>

        <TabsContent value="tenants">
          <TenantManagement />
        </TabsContent>

        <TabsContent value="connections">
          <ConnectionManagement />
        </TabsContent>

        <TabsContent value="queries">
          <QueryHistory />
        </TabsContent>
      </Tabs>
    </div>
  );
};