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
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '../ui/dialog';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../ui/select';
import { 
  Activity, 
  RefreshCw,
  Eye,
  CheckCircle,
  XCircle,
  Clock,
  Zap
} from 'lucide-react';
import { adminService, AdminQuery } from '../../services/admin';
import { format } from 'date-fns';

export const QueryHistory: React.FC = () => {
  const [queries, setQueries] = useState<AdminQuery[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedTenant, setSelectedTenant] = useState<string>('');
  const [selectedUser, setSelectedUser] = useState<string>('');
  const [currentPage, setCurrentPage] = useState(0);
  const [totalQueries, setTotalQueries] = useState(0);
  const [selectedQuery, setSelectedQuery] = useState<AdminQuery | null>(null);
  const [showQueryDialog, setShowQueryDialog] = useState(false);

  const limit = 20;

  useEffect(() => {
    loadQueries();
  }, [currentPage, selectedTenant, selectedUser]);

  const loadQueries = async () => {
    try {
      setLoading(true);
      const params = new URLSearchParams({
        skip: (currentPage * limit).toString(),
        limit: limit.toString(),
      });

      if (selectedTenant) params.append('tenant_id', selectedTenant);
      if (selectedUser) params.append('user_id', selectedUser);

      const response = await adminService.getQueries(params.toString());
      setQueries(response.items);
      setTotalQueries(response.total);
    } catch (error) {
      console.error('Error loading queries:', error);
    } finally {
      setLoading(false);
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status.toLowerCase()) {
      case 'completed':
        return <CheckCircle className="h-4 w-4 text-green-600" />;
      case 'failed':
        return <XCircle className="h-4 w-4 text-red-600" />;
      case 'running':
        return <Zap className="h-4 w-4 text-blue-600" />;
      case 'pending':
        return <Clock className="h-4 w-4 text-yellow-600" />;
      default:
        return <Activity className="h-4 w-4 text-gray-600" />;
    }
  };

  const getStatusBadgeVariant = (status: string) => {
    switch (status.toLowerCase()) {
      case 'completed': return 'default';
      case 'failed': return 'destructive';
      case 'running': return 'secondary';
      case 'pending': return 'outline';
      default: return 'outline';
    }
  };

  const formatExecutionTime = (timeMs: number | null): string => {
    if (!timeMs) return '-';
    if (timeMs < 1000) return `${timeMs}ms`;
    return `${(timeMs / 1000).toFixed(2)}s`;
  };

  const openQueryDialog = (query: AdminQuery) => {
    setSelectedQuery(query);
    setShowQueryDialog(true);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold tracking-tight">Query History</h2>
          <p className="text-muted-foreground">
            Monitor SQL queries executed across all tenants
          </p>
        </div>
        <Button variant="outline" size="sm" onClick={loadQueries}>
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
            <Select value={selectedUser} onValueChange={setSelectedUser}>
              <SelectTrigger className="w-[200px]">
                <SelectValue placeholder="All users" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="">All users</SelectItem>
                {/* Note: In a real implementation, you'd load users from an API */}
              </SelectContent>
            </Select>
          </div>
        </CardContent>
      </Card>

      {/* Query Statistics */}
      <div className="grid gap-4 md:grid-cols-4">
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center space-x-2">
              <CheckCircle className="h-4 w-4 text-green-600" />
              <div className="space-y-1">
                <p className="text-sm font-medium">Completed</p>
                <p className="text-2xl font-bold">
                  {queries.filter(q => q.status === 'completed').length}
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center space-x-2">
              <XCircle className="h-4 w-4 text-red-600" />
              <div className="space-y-1">
                <p className="text-sm font-medium">Failed</p>
                <p className="text-2xl font-bold">
                  {queries.filter(q => q.status === 'failed').length}
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center space-x-2">
              <Zap className="h-4 w-4 text-blue-600" />
              <div className="space-y-1">
                <p className="text-sm font-medium">Running</p>
                <p className="text-2xl font-bold">
                  {queries.filter(q => q.status === 'running').length}
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center space-x-2">
              <Activity className="h-4 w-4 text-purple-600" />
              <div className="space-y-1">
                <p className="text-sm font-medium">Total</p>
                <p className="text-2xl font-bold">{totalQueries}</p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Queries Table */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Activity className="h-5 w-5" />
            Query History ({totalQueries})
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
                  <TableHead>User</TableHead>
                  <TableHead>Tenant</TableHead>
                  <TableHead>Query</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Execution Time</TableHead>
                  <TableHead>Created</TableHead>
                  <TableHead>Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {queries.map((query) => (
                  <TableRow key={query.id}>
                    <TableCell>
                      {query.user ? (
                        <div>
                          <div className="font-medium">{query.user.email}</div>
                          {query.user.full_name && (
                            <div className="text-sm text-muted-foreground">
                              {query.user.full_name}
                            </div>
                          )}
                        </div>
                      ) : '-'}
                    </TableCell>
                    <TableCell>
                      {query.tenant ? (
                        <div className="flex items-center gap-2">
                          <span>{query.tenant.name}</span>
                          {!query.tenant.is_active && (
                            <Badge variant="outline" className="text-xs">Inactive</Badge>
                          )}
                        </div>
                      ) : '-'}
                    </TableCell>
                    <TableCell>
                      <div 
                        className="max-w-[300px] truncate font-mono text-sm cursor-pointer hover:text-blue-600"
                        onClick={() => openQueryDialog(query)}
                        title="Click to view full query"
                      >
                        {query.query_text}
                      </div>
                    </TableCell>
                    <TableCell>
                      <div className="flex items-center gap-2">
                        {getStatusIcon(query.status)}
                        <Badge variant={getStatusBadgeVariant(query.status)}>
                          {query.status}
                        </Badge>
                      </div>
                      {query.error_message && (
                        <div className="text-xs text-red-600 mt-1 max-w-[200px] truncate">
                          {query.error_message}
                        </div>
                      )}
                    </TableCell>
                    <TableCell>
                      <span className="font-mono text-sm">
                        {formatExecutionTime(query.execution_time)}
                      </span>
                    </TableCell>
                    <TableCell>
                      <div className="text-sm">
                        {format(new Date(query.created_at), 'MMM dd, HH:mm:ss')}
                      </div>
                    </TableCell>
                    <TableCell>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => openQueryDialog(query)}
                      >
                        <Eye className="h-4 w-4" />
                      </Button>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>

      {/* Query Details Dialog */}
      <Dialog open={showQueryDialog} onOpenChange={setShowQueryDialog}>
        <DialogContent className="sm:max-w-[700px] max-h-[80vh] overflow-hidden">
          <DialogHeader>
            <DialogTitle>Query Details</DialogTitle>
            <DialogDescription>
              Detailed information about the executed query
            </DialogDescription>
          </DialogHeader>
          {selectedQuery && (
            <div className="grid gap-4 py-4 overflow-y-auto">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <h4 className="font-semibold text-sm">User</h4>
                  <p className="text-sm">
                    {selectedQuery.user?.email || 'Unknown'}
                    {selectedQuery.user?.full_name && (
                      <span className="text-muted-foreground"> ({selectedQuery.user.full_name})</span>
                    )}
                  </p>
                </div>
                <div>
                  <h4 className="font-semibold text-sm">Tenant</h4>
                  <p className="text-sm">{selectedQuery.tenant?.name || 'Unknown'}</p>
                </div>
                <div>
                  <h4 className="font-semibold text-sm">Status</h4>
                  <div className="flex items-center gap-2">
                    {getStatusIcon(selectedQuery.status)}
                    <Badge variant={getStatusBadgeVariant(selectedQuery.status)}>
                      {selectedQuery.status}
                    </Badge>
                  </div>
                </div>
                <div>
                  <h4 className="font-semibold text-sm">Execution Time</h4>
                  <p className="text-sm font-mono">
                    {formatExecutionTime(selectedQuery.execution_time)}
                  </p>
                </div>
                <div>
                  <h4 className="font-semibold text-sm">Created</h4>
                  <p className="text-sm">
                    {format(new Date(selectedQuery.created_at), 'MMM dd, yyyy HH:mm:ss')}
                  </p>
                </div>
                <div>
                  <h4 className="font-semibold text-sm">Updated</h4>
                  <p className="text-sm">
                    {format(new Date(selectedQuery.updated_at), 'MMM dd, yyyy HH:mm:ss')}
                  </p>
                </div>
              </div>
              
              <div>
                <h4 className="font-semibold text-sm mb-2">SQL Query</h4>
                <pre className="bg-gray-50 p-3 rounded-md text-sm font-mono overflow-x-auto whitespace-pre-wrap">
                  {selectedQuery.query_text}
                </pre>
              </div>

              {selectedQuery.error_message && (
                <div>
                  <h4 className="font-semibold text-sm mb-2 text-red-600">Error Message</h4>
                  <div className="bg-red-50 border border-red-200 p-3 rounded-md text-sm text-red-800">
                    {selectedQuery.error_message}
                  </div>
                </div>
              )}
            </div>
          )}
        </DialogContent>
      </Dialog>

      {/* Pagination */}
      {totalQueries > limit && (
        <div className="flex items-center justify-between">
          <p className="text-sm text-muted-foreground">
            Showing {currentPage * limit + 1} to {Math.min((currentPage + 1) * limit, totalQueries)} of {totalQueries} queries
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
              disabled={(currentPage + 1) * limit >= totalQueries}
            >
              Next
            </Button>
          </div>
        </div>
      )}
    </div>
  );
};