import React, { useEffect, useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '../ui/card';
import { Button } from '../ui/button';
import { Badge } from '../ui/badge';
import { 
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '../ui/table';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../ui/select';
import { 
  Database, 
  RefreshCw,
  AlertCircle,
  CheckCircle,
  Clock,
  Wifi,
  WifiOff,
  Server,
  HardDrive,
  Globe
} from 'lucide-react';
import { adminService, AdminConnection } from '../../services/admin';
import { format } from 'date-fns';

export const ConnectionManagement: React.FC = () => {
  const [connections, setConnections] = useState<AdminConnection[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedTenant, setSelectedTenant] = useState<string>('');
  const [currentPage, setCurrentPage] = useState(0);
  const [totalConnections, setTotalConnections] = useState(0);

  const limit = 20;

  useEffect(() => {
    loadConnections();
  }, [currentPage, selectedTenant]);

  const loadConnections = async () => {
    try {
      setLoading(true);
      const params = new URLSearchParams({
        skip: (currentPage * limit).toString(),
        limit: limit.toString(),
      });

      if (selectedTenant) params.append('tenant_id', selectedTenant);

      const response = await adminService.getConnections(params.toString());
      setConnections(response.items);
      setTotalConnections(response.total);
    } catch (error) {
      console.error('Error loading connections:', error);
    } finally {
      setLoading(false);
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status.toLowerCase()) {
      case 'active':
        return <CheckCircle className="h-4 w-4 text-green-600" />;
      case 'error':
        return <AlertCircle className="h-4 w-4 text-red-600" />;
      case 'pending':
        return <Clock className="h-4 w-4 text-yellow-600" />;
      default:
        return <Wifi className="h-4 w-4 text-gray-600" />;
    }
  };

  const getStatusBadgeVariant = (status: string) => {
    switch (status.toLowerCase()) {
      case 'active': return 'success';
      case 'error': return 'destructive';
      case 'pending': return 'secondary';
      default: return 'outline';
    }
  };

  const getDatabaseTypeColor = (type: string) => {
    switch (type.toLowerCase()) {
      case 'postgresql': return 'text-blue-600';
      case 'mysql': return 'text-orange-600';
      case 'sqlserver': return 'text-red-600';
      case 'oracle': return 'text-purple-600';
      case 'sqlite': return 'text-green-600';
      default: return 'text-gray-600';
    }
  };

  const getDatabaseIcon = (type: string) => {
    switch (type.toLowerCase()) {
      case 'postgresql': return <Database className="h-4 w-4 text-blue-600" />;
      case 'mysql': return <HardDrive className="h-4 w-4 text-orange-600" />;
      case 'sqlserver': return <Server className="h-4 w-4 text-red-600" />;
      default: return <Database className="h-4 w-4 text-gray-600" />;
    }
  };

  return (
    <div className="space-y-6">
      {/* Enhanced Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <div className="w-12 h-12 bg-gradient-to-r from-orange-500 to-amber-600 rounded-xl flex items-center justify-center shadow-lg">
            <Database className="h-6 w-6 text-white" />
          </div>
          <div>
            <h2 className="text-2xl font-bold tracking-tight text-gray-900">Connection Management</h2>
            <p className="text-gray-600">
              Monitor database connections across all organizations
            </p>
          </div>
        </div>
        <Button variant="outline" size="sm" onClick={loadConnections} className="shadow-lg">
          <RefreshCw className="h-4 w-4 mr-2" />
          Refresh
        </Button>
      </div>

      {/* Filters */}
      <Card className="bg-white/90 backdrop-blur-sm shadow-lg border border-gray-200/50">
        <CardContent className="pt-6">
          <div className="flex items-center gap-4">
            <Select value={selectedTenant} onValueChange={setSelectedTenant}>
              <SelectTrigger className="w-[200px]">
                <SelectValue placeholder="All organizations" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="">All organizations</SelectItem>
                {/* Note: In a real implementation, you'd load tenants from an API */}
              </SelectContent>
            </Select>
          </div>
        </CardContent>
      </Card>

      {/* Enhanced Connections Summary */}
      <div className="grid gap-4 md:grid-cols-4">
        <Card className="bg-gradient-to-r from-green-50 to-emerald-50 border-green-200">
          <CardContent className="pt-6">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-green-500 rounded-xl flex items-center justify-center">
                <CheckCircle className="h-5 w-5 text-white" />
              </div>
              <div className="space-y-1">
                <p className="text-sm font-medium text-green-800">Active</p>
                <p className="text-2xl font-bold text-green-900">
                  {connections.filter(c => c.status === 'active').length}
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
        <Card className="bg-gradient-to-r from-red-50 to-rose-50 border-red-200">
          <CardContent className="pt-6">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-red-500 rounded-xl flex items-center justify-center">
                <AlertCircle className="h-5 w-5 text-white" />
              </div>
              <div className="space-y-1">
                <p className="text-sm font-medium text-red-800">Error</p>
                <p className="text-2xl font-bold text-red-900">
                  {connections.filter(c => c.status === 'error').length}
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
        <Card className="bg-gradient-to-r from-gray-50 to-slate-50 border-gray-200">
          <CardContent className="pt-6">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-gray-500 rounded-xl flex items-center justify-center">
                <WifiOff className="h-5 w-5 text-white" />
              </div>
              <div className="space-y-1">
                <p className="text-sm font-medium text-gray-800">Inactive</p>
                <p className="text-2xl font-bold text-gray-900">
                  {connections.filter(c => !c.is_active).length}
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
        <Card className="bg-gradient-to-r from-blue-50 to-indigo-50 border-blue-200">
          <CardContent className="pt-6">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-blue-500 rounded-xl flex items-center justify-center">
                <Database className="h-5 w-5 text-white" />
              </div>
              <div className="space-y-1">
                <p className="text-sm font-medium text-blue-800">Total</p>
                <p className="text-2xl font-bold text-blue-900">{totalConnections}</p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Enhanced Connections Table */}
      <Card className="bg-white/90 backdrop-blur-sm shadow-xl border border-gray-200/50">
        <CardHeader className="bg-gradient-to-r from-orange-50 to-amber-50 border-b border-gray-200/50">
          <CardTitle className="flex items-center gap-3 text-xl">
            <Database className="h-6 w-6 text-orange-600" />
            Database Connections ({totalConnections})
          </CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          {loading ? (
            <div className="flex items-center justify-center h-64">
              <div className="text-center">
                <div className="w-12 h-12 border-4 border-orange-200 border-t-orange-600 rounded-full animate-spin mx-auto mb-4"></div>
                <p className="text-gray-600 font-medium">Loading connections...</p>
              </div>
            </div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead className="font-semibold">Connection</TableHead>
                  <TableHead className="font-semibold">Organization</TableHead>
                  <TableHead className="font-semibold">Database</TableHead>
                  <TableHead className="font-semibold">Status</TableHead>
                  <TableHead className="font-semibold">Active</TableHead>
                  <TableHead className="font-semibold">Last Scan</TableHead>
                  <TableHead className="font-semibold">Created</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {connections.map((connection) => (
                  <TableRow key={connection.id} className="hover:bg-orange-50/50">
                    <TableCell>
                      <div className="flex items-center gap-3">
                        <div className="w-10 h-10 bg-gradient-to-r from-orange-500 to-amber-600 rounded-full flex items-center justify-center">
                          {getDatabaseIcon(connection.database_type)}
                        </div>
                        <div>
                          <div className="font-medium text-gray-900">{connection.name}</div>
                          <div className="text-sm text-gray-600">
                            {connection.host}:{connection.port}
                          </div>
                        </div>
                      </div>
                    </TableCell>
                    <TableCell>
                      {connection.tenant ? (
                        <div className="flex items-center gap-2">
                          <span className="font-medium">{connection.tenant.name}</span>
                          {!connection.tenant.is_active && (
                            <Badge variant="outline" className="text-xs">Inactive</Badge>
                          )}
                        </div>
                      ) : (
                        <span className="text-gray-400">No organization</span>
                      )}
                    </TableCell>
                    <TableCell>
                      <div className="space-y-1">
                        <div className="flex items-center gap-2">
                          <Badge variant="outline" className={`${getDatabaseTypeColor(connection.database_type)} border-current`}>
                            {connection.database_type.toUpperCase()}
                          </Badge>
                        </div>
                        <div className="text-sm text-gray-600 font-mono">
                          {connection.database_name}
                          {connection.schema_name && (
                            <div className="text-xs text-gray-500">
                              schema: {connection.schema_name}
                            </div>
                          )}
                        </div>
                      </div>
                    </TableCell>
                    <TableCell>
                      <div className="flex items-center gap-2">
                        {getStatusIcon(connection.status)}
                        <Badge variant={getStatusBadgeVariant(connection.status)} className="flex items-center gap-1">
                          {connection.status}
                        </Badge>
                      </div>
                      {connection.error_message && (
                        <div className="text-xs text-red-600 mt-1 max-w-[200px] truncate bg-red-50 px-2 py-1 rounded">
                          {connection.error_message}
                        </div>
                      )}
                    </TableCell>
                    <TableCell>
                      <Badge variant={connection.is_active ? 'success' : 'secondary'} className="flex items-center gap-1 w-fit">
                        {connection.is_active ? (
                          <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
                        ) : (
                          <WifiOff className="h-3 w-3" />
                        )}
                        {connection.is_active ? 'Yes' : 'No'}
                      </Badge>
                    </TableCell>
                    <TableCell>
                      {connection.last_scan_at ? (
                        <div className="text-sm flex items-center gap-2">
                          <Clock className="h-4 w-4 text-gray-400" />
                          {format(new Date(connection.last_scan_at), 'MMM dd, HH:mm')}
                        </div>
                      ) : (
                        <span className="text-gray-400 text-sm">Never scanned</span>
                      )}
                    </TableCell>
                    <TableCell>
                      <span className="text-sm text-gray-600">
                        {format(new Date(connection.created_at), 'MMM dd, yyyy')}
                      </span>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>

      {/* Enhanced Pagination */}
      {totalConnections > limit && (
        <Card className="bg-white/90 backdrop-blur-sm shadow-lg border border-gray-200/50">
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <p className="text-sm text-gray-600 font-medium">
                Showing {currentPage * limit + 1} to {Math.min((currentPage + 1) * limit, totalConnections)} of {totalConnections} connections
              </p>
              <div className="flex items-center gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCurrentPage(Math.max(0, currentPage - 1))}
                  disabled={currentPage === 0}
                  className="shadow-md"
                >
                  Previous
                </Button>
                <div className="px-3 py-1 bg-orange-100 text-orange-800 rounded-lg text-sm font-medium">
                  Page {currentPage + 1}
                </div>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCurrentPage(currentPage + 1)}
                  disabled={(currentPage + 1) * limit >= totalConnections}
                  className="shadow-md"
                >
                  Next
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
};