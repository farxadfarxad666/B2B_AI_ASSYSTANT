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
  WifiOff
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
      case 'active': return 'default';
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

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold tracking-tight">Connection Management</h2>
          <p className="text-muted-foreground">
            Monitor database connections across all tenants
          </p>
        </div>
        <Button variant="outline" size="sm" onClick={loadConnections}>
          <RefreshCw className="h-4 w-4 mr-2" />
          Refresh
        </Button>
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="pt-6">
          <div className="flex items-center gap-4">
            <Select value={selectedTenant} onValueChange={setSelectedTenant}>
              <SelectTrigger className="w-[200px]">
                <SelectValue placeholder="All tenants" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="">All tenants</SelectItem>
                {/* Note: In a real implementation, you'd load tenants from an API */}
              </SelectContent>
            </Select>
          </div>
        </CardContent>
      </Card>

      {/* Connections Summary */}
      <div className="grid gap-4 md:grid-cols-4">
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center space-x-2">
              <CheckCircle className="h-4 w-4 text-green-600" />
              <div className="space-y-1">
                <p className="text-sm font-medium">Active</p>
                <p className="text-2xl font-bold">
                  {connections.filter(c => c.status === 'active').length}
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center space-x-2">
              <AlertCircle className="h-4 w-4 text-red-600" />
              <div className="space-y-1">
                <p className="text-sm font-medium">Error</p>
                <p className="text-2xl font-bold">
                  {connections.filter(c => c.status === 'error').length}
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center space-x-2">
              <WifiOff className="h-4 w-4 text-gray-600" />
              <div className="space-y-1">
                <p className="text-sm font-medium">Inactive</p>
                <p className="text-2xl font-bold">
                  {connections.filter(c => !c.is_active).length}
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center space-x-2">
              <Database className="h-4 w-4 text-blue-600" />
              <div className="space-y-1">
                <p className="text-sm font-medium">Total</p>
                <p className="text-2xl font-bold">{totalConnections}</p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Connections Table */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Database className="h-5 w-5" />
            Database Connections ({totalConnections})
          </CardTitle>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="flex items-center justify-center h-32">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
            </div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Name</TableHead>
                  <TableHead>Tenant</TableHead>
                  <TableHead>Type</TableHead>
                  <TableHead>Host</TableHead>
                  <TableHead>Database</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Active</TableHead>
                  <TableHead>Last Scan</TableHead>
                  <TableHead>Created</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {connections.map((connection) => (
                  <TableRow key={connection.id}>
                    <TableCell className="font-medium">{connection.name}</TableCell>
                    <TableCell>
                      {connection.tenant ? (
                        <div className="flex items-center gap-2">
                          <span>{connection.tenant.name}</span>
                          {!connection.tenant.is_active && (
                            <Badge variant="outline" className="text-xs">Inactive</Badge>
                          )}
                        </div>
                      ) : '-'}
                    </TableCell>
                    <TableCell>
                      <span className={`font-medium ${getDatabaseTypeColor(connection.database_type)}`}>
                        {connection.database_type.toUpperCase()}
                      </span>
                    </TableCell>
                    <TableCell>
                      <div className="font-mono text-sm">
                        {connection.host}:{connection.port}
                      </div>
                    </TableCell>
                    <TableCell className="font-mono text-sm">
                      {connection.database_name}
                      {connection.schema_name && (
                        <div className="text-muted-foreground">
                          schema: {connection.schema_name}
                        </div>
                      )}
                    </TableCell>
                    <TableCell>
                      <div className="flex items-center gap-2">
                        {getStatusIcon(connection.status)}
                        <Badge variant={getStatusBadgeVariant(connection.status)}>
                          {connection.status}
                        </Badge>
                      </div>
                      {connection.error_message && (
                        <div className="text-xs text-red-600 mt-1 max-w-[200px] truncate">
                          {connection.error_message}
                        </div>
                      )}
                    </TableCell>
                    <TableCell>
                      <Badge variant={connection.is_active ? 'default' : 'secondary'}>
                        {connection.is_active ? 'Yes' : 'No'}
                      </Badge>
                    </TableCell>
                    <TableCell>
                      {connection.last_scan_at ? (
                        <div className="text-sm">
                          {format(new Date(connection.last_scan_at), 'MMM dd, HH:mm')}
                        </div>
                      ) : (
                        <span className="text-muted-foreground">Never</span>
                      )}
                    </TableCell>
                    <TableCell>
                      {format(new Date(connection.created_at), 'MMM dd, yyyy')}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>

      {/* Pagination */}
      {totalConnections > limit && (
        <div className="flex items-center justify-between">
          <p className="text-sm text-muted-foreground">
            Showing {currentPage * limit + 1} to {Math.min((currentPage + 1) * limit, totalConnections)} of {totalConnections} connections
          </p>
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setCurrentPage(Math.max(0, currentPage - 1))}
              disabled={currentPage === 0}
            >
              Previous
            </Button>
            <Button
              variant="outline"
              size="sm"
              onClick={() => setCurrentPage(currentPage + 1)}
              disabled={(currentPage + 1) * limit >= totalConnections}
            >
              Next
            </Button>
          </div>
        </div>
      )}
    </div>
  );
};