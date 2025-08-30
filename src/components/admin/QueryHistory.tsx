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
} from '../ui/dialog';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../ui/select';
import { 
  Activity, 
  RefreshCw,
  Eye,
  CheckCircle,
  XCircle,
  Clock,
  Zap,
  BarChart3,
  Timer,
  Code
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
  const [pageSize, setPageSize] = useState(5); // Dynamic page size

  const limit = pageSize; // Use dynamic page size

  useEffect(() => {
    loadQueries();
  }, [currentPage, selectedTenant, selectedUser, pageSize]);
  
  useEffect(() => {
    // Reset to first page when page size changes
    setCurrentPage(0);
  }, [pageSize]);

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
      case 'completed': return 'success';
      case 'failed': return 'destructive';
      case 'running': return 'default';
      case 'pending': return 'secondary';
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
      {/* Enhanced Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <div className="w-12 h-12 bg-gradient-to-r from-purple-500 to-violet-600 rounded-xl flex items-center justify-center shadow-lg">
            <BarChart3 className="h-6 w-6 text-white" />
          </div>
          <div>
            <h2 className="text-2xl font-bold tracking-tight text-gray-900">Query Analytics</h2>
            <p className="text-gray-600">
              Monitor SQL queries executed across all organizations
            </p>
          </div>
        </div>
        <Button variant="outline" size="sm" onClick={loadQueries} className="shadow-lg">
          <RefreshCw className="h-4 w-4 mr-2" />
          Refresh
        </Button>
      </div>

      {/* Filters */}
      <Card className="bg-white/90 backdrop-blur-sm shadow-lg border border-gray-200/50">
        <CardContent className="pt-6">
          <div className="flex items-center justify-between">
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
            
            {/* Page Size Selector */}
            <div className="flex items-center gap-2">
              <span className="text-sm text-gray-600 font-medium">Show:</span>
              <Select value={pageSize.toString()} onValueChange={(value) => setPageSize(parseInt(value))}>
                <SelectTrigger className="w-[100px]">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="5">5 queries</SelectItem>
                  <SelectItem value="10">10 queries</SelectItem>
                  <SelectItem value="20">20 queries</SelectItem>
                  <SelectItem value="50">50 queries</SelectItem>
                </SelectContent>
              </Select>
              <span className="text-sm text-gray-600">per page</span>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Enhanced Query Statistics */}
      <div className="grid gap-4 md:grid-cols-4">
        <Card className="bg-gradient-to-r from-green-50 to-emerald-50 border-green-200">
          <CardContent className="pt-6">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-green-500 rounded-xl flex items-center justify-center">
                <CheckCircle className="h-5 w-5 text-white" />
              </div>
              <div className="space-y-1">
                <p className="text-sm font-medium text-green-800">Completed</p>
                <p className="text-2xl font-bold text-green-900">
                  {queries.filter(q => q.status === 'completed').length}
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
        <Card className="bg-gradient-to-r from-red-50 to-rose-50 border-red-200">
          <CardContent className="pt-6">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-red-500 rounded-xl flex items-center justify-center">
                <XCircle className="h-5 w-5 text-white" />
              </div>
              <div className="space-y-1">
                <p className="text-sm font-medium text-red-800">Failed</p>
                <p className="text-2xl font-bold text-red-900">
                  {queries.filter(q => q.status === 'failed').length}
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
        <Card className="bg-gradient-to-r from-blue-50 to-indigo-50 border-blue-200">
          <CardContent className="pt-6">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-blue-500 rounded-xl flex items-center justify-center">
                <Zap className="h-5 w-5 text-white" />
              </div>
              <div className="space-y-1">
                <p className="text-sm font-medium text-blue-800">Running</p>
                <p className="text-2xl font-bold text-blue-900">
                  {queries.filter(q => q.status === 'running').length}
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
        <Card className="bg-gradient-to-r from-purple-50 to-violet-50 border-purple-200">
          <CardContent className="pt-6">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-purple-500 rounded-xl flex items-center justify-center">
                <Activity className="h-5 w-5 text-white" />
              </div>
              <div className="space-y-1">
                <p className="text-sm font-medium text-purple-800">Total</p>
                <p className="text-2xl font-bold text-purple-900">{totalQueries}</p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Enhanced Queries Table */}
      <Card className="bg-white/90 backdrop-blur-sm shadow-xl border border-gray-200/50">
        <CardHeader className="bg-gradient-to-r from-purple-50 to-violet-50 border-b border-gray-200/50">
          <CardTitle className="flex items-center gap-3 text-xl">
            <BarChart3 className="h-6 w-6 text-purple-600" />
            Query History ({totalQueries})
          </CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          {loading ? (
            <div className="flex items-center justify-center h-64">
              <div className="text-center">
                <div className="w-12 h-12 border-4 border-purple-200 border-t-purple-600 rounded-full animate-spin mx-auto mb-4"></div>
                <p className="text-gray-600 font-medium">Loading queries...</p>
              </div>
            </div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead className="font-semibold">User</TableHead>
                  <TableHead className="font-semibold">Organization</TableHead>
                  <TableHead className="font-semibold">Query</TableHead>
                  <TableHead className="font-semibold">Status</TableHead>
                  <TableHead className="font-semibold">Execution Time</TableHead>
                  <TableHead className="font-semibold">Created</TableHead>
                  <TableHead className="font-semibold text-center">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {queries.map((query) => (
                  <TableRow key={query.id} className="hover:bg-purple-50/50">
                    <TableCell>
                      {query.user ? (
                        <div className="flex items-center gap-3">
                          <div className="w-8 h-8 bg-gradient-to-r from-purple-500 to-violet-600 rounded-full flex items-center justify-center text-white font-semibold text-xs">
                            {query.user.email.charAt(0).toUpperCase()}
                          </div>
                          <div>
                            <div className="font-medium text-gray-900">{query.user.email}</div>
                            {query.user.full_name && (
                              <div className="text-sm text-gray-600">{query.user.full_name}</div>
                            )}
                          </div>
                        </div>
                      ) : (
                        <span className="text-gray-400">Unknown user</span>
                      )}
                    </TableCell>
                    <TableCell>
                      {query.tenant ? (
                        <div className="flex items-center gap-2">
                          <span className="font-medium">{query.tenant.name}</span>
                          {!query.tenant.is_active && (
                            <Badge variant="outline" className="text-xs">Inactive</Badge>
                          )}
                        </div>
                      ) : (
                        <span className="text-gray-400">No organization</span>
                      )}
                    </TableCell>
                    <TableCell>
                      <div 
                        className="max-w-[300px] truncate font-mono text-sm cursor-pointer hover:text-purple-600 transition-colors duration-200 bg-gray-50 px-2 py-1 rounded"
                        onClick={() => openQueryDialog(query)}
                        title="Click to view full query"
                      >
                        {query.query_text}
                      </div>
                    </TableCell>
                    <TableCell>
                      <div className="flex items-center gap-2">
                        {getStatusIcon(query.status)}
                        <Badge variant={getStatusBadgeVariant(query.status)} className="flex items-center gap-1">
                          {query.status}
                        </Badge>
                      </div>
                      {query.error_message && (
                        <div className="text-xs text-red-600 mt-1 max-w-[200px] truncate bg-red-50 px-2 py-1 rounded">
                          {query.error_message}
                        </div>
                      )}
                    </TableCell>
                    <TableCell>
                      <div className="flex items-center gap-2">
                        <Timer className="h-4 w-4 text-gray-400" />
                        <span className="font-mono text-sm">
                          {formatExecutionTime(query.execution_time_ms)}
                        </span>
                      </div>
                    </TableCell>
                    <TableCell>
                      <div className="text-sm text-gray-600">
                        {format(new Date(query.created_at), 'MMM dd, HH:mm:ss')}
                      </div>
                    </TableCell>
                    <TableCell>
                      <div className="flex items-center justify-center">
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => openQueryDialog(query)}
                          className="hover:bg-purple-100 hover:text-purple-700"
                        >
                          <Eye className="h-4 w-4" />
                        </Button>
                      </div>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>

      {/* Enhanced Query Details Dialog */}
      <Dialog open={showQueryDialog} onOpenChange={setShowQueryDialog}>
        <DialogContent className="sm:max-w-[800px] max-h-[80vh] overflow-hidden">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Code className="h-5 w-5 text-purple-600" />
              Query Details
            </DialogTitle>
            <DialogDescription>
              Detailed information about the executed query
            </DialogDescription>
          </DialogHeader>
          {selectedQuery && (
            <div className="grid gap-6 py-4 overflow-y-auto">
              <div className="grid grid-cols-2 gap-6">
                <div className="space-y-4">
                  <div className="p-4 bg-blue-50 rounded-xl border border-blue-200">
                    <h4 className="font-semibold text-sm text-blue-800 mb-2">User Information</h4>
                    <p className="text-sm text-blue-700">
                      {selectedQuery.user?.email || 'Unknown'}
                      {selectedQuery.user?.full_name && (
                        <span className="block text-blue-600">({selectedQuery.user.full_name})</span>
                      )}
                    </p>
                  </div>
                  <div className="p-4 bg-green-50 rounded-xl border border-green-200">
                    <h4 className="font-semibold text-sm text-green-800 mb-2">Organization</h4>
                    <p className="text-sm text-green-700">{selectedQuery.tenant?.name || 'Unknown'}</p>
                  </div>
                </div>
                <div className="space-y-4">
                  <div className="p-4 bg-purple-50 rounded-xl border border-purple-200">
                    <h4 className="font-semibold text-sm text-purple-800 mb-2">Status</h4>
                    <div className="flex items-center gap-2">
                      {getStatusIcon(selectedQuery.status)}
                      <Badge variant={getStatusBadgeVariant(selectedQuery.status)}>
                        {selectedQuery.status}
                      </Badge>
                    </div>
                  </div>
                  <div className="p-4 bg-orange-50 rounded-xl border border-orange-200">
                    <h4 className="font-semibold text-sm text-orange-800 mb-2">Execution Time</h4>
                    <p className="text-sm font-mono text-orange-700">
                      {formatExecutionTime(selectedQuery.execution_time_ms)}
                    </p>
                  </div>
                </div>
              </div>
              
              <div className="grid grid-cols-2 gap-6">
                <div className="p-4 bg-gray-50 rounded-xl border border-gray-200">
                  <h4 className="font-semibold text-sm text-gray-800 mb-2">Created</h4>
                  <p className="text-sm text-gray-700">
                    {format(new Date(selectedQuery.created_at), 'MMM dd, yyyy HH:mm:ss')}
                  </p>
                </div>
                <div className="p-4 bg-gray-50 rounded-xl border border-gray-200">
                  <h4 className="font-semibold text-sm text-gray-800 mb-2">Updated</h4>
                  <p className="text-sm text-gray-700">
                    {format(new Date(selectedQuery.updated_at), 'MMM dd, yyyy HH:mm:ss')}
                  </p>
                </div>
              </div>
              
              <div className="space-y-3">
                <h4 className="font-semibold text-sm text-gray-800 flex items-center gap-2">
                  <Code className="h-4 w-4" />
                  SQL Query
                </h4>
                <div className="bg-gray-900 rounded-xl p-4 border border-gray-700">
                  <pre className="text-sm font-mono text-gray-100 overflow-x-auto whitespace-pre-wrap">
                    {selectedQuery.query_text}
                  </pre>
                </div>
              </div>

              {selectedQuery.error_message && (
                <div className="space-y-3">
                  <h4 className="font-semibold text-sm text-red-800 flex items-center gap-2">
                    <XCircle className="h-4 w-4" />
                    Error Message
                  </h4>
                  <div className="bg-red-50 border-2 border-red-200 p-4 rounded-xl">
                    <p className="text-sm text-red-800 font-mono">{selectedQuery.error_message}</p>
                  </div>
                </div>
              )}
            </div>
          )}
        </DialogContent>
      </Dialog>

      {/* Enhanced Pagination with Page Numbers */}
      {totalQueries > limit && (
        <Card className="bg-white/90 backdrop-blur-sm shadow-lg border border-gray-200/50">
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <p className="text-sm text-gray-600 font-medium">
                Showing <span className="font-bold text-purple-600">{currentPage * limit + 1}</span> to{' '}
                <span className="font-bold text-purple-600">{Math.min((currentPage + 1) * limit, totalQueries)}</span> of{' '}
                <span className="font-bold text-purple-600">{totalQueries}</span> queries
              </p>
              <div className="flex items-center gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCurrentPage(0)}
                  disabled={currentPage === 0}
                  className="shadow-md hover:bg-purple-50"
                >
                  First
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCurrentPage(Math.max(0, currentPage - 1))}
                  disabled={currentPage === 0}
                  className="shadow-md hover:bg-purple-50"
                >
                  Previous
                </Button>
                
                {/* Page Numbers */}
                <div className="flex items-center gap-1">
                  {(() => {
                    const totalPages = Math.ceil(totalQueries / limit);
                    const pages = [];
                    
                    // Always show first page
                    if (totalPages > 0) {
                      pages.push(
                        <Button
                          key={0}
                          variant={currentPage === 0 ? "default" : "outline"}
                          size="sm"
                          onClick={() => setCurrentPage(0)}
                          className={`min-w-[40px] shadow-md ${
                            currentPage === 0
                              ? 'bg-purple-600 hover:bg-purple-700 text-white' 
                              : 'hover:bg-purple-50'
                          }`}
                        >
                          1
                        </Button>
                      );
                    }
                    
                    // Show ellipsis if needed
                    if (currentPage > 2) {
                      pages.push(<span key="dots-1" className="px-2 text-gray-400">...</span>);
                    }
                    
                    // Show pages around current page
                    for (let i = Math.max(1, currentPage - 1); i <= Math.min(totalPages - 2, currentPage + 1); i++) {
                      if (i !== 0 && i !== totalPages - 1) {
                        pages.push(
                          <Button
                            key={i}
                            variant={currentPage === i ? "default" : "outline"}
                            size="sm"
                            onClick={() => setCurrentPage(i)}
                            className={`min-w-[40px] shadow-md ${
                              currentPage === i
                                ? 'bg-purple-600 hover:bg-purple-700 text-white' 
                                : 'hover:bg-purple-50'
                            }`}
                          >
                            {i + 1}
                          </Button>
                        );
                      }
                    }
                    
                    // Show ellipsis if needed
                    if (currentPage < totalPages - 3) {
                      pages.push(<span key="dots-2" className="px-2 text-gray-400">...</span>);
                    }
                    
                    // Always show last page
                    if (totalPages > 1) {
                      pages.push(
                        <Button
                          key={totalPages - 1}
                          variant={currentPage === totalPages - 1 ? "default" : "outline"}
                          size="sm"
                          onClick={() => setCurrentPage(totalPages - 1)}
                          className={`min-w-[40px] shadow-md ${
                            currentPage === totalPages - 1
                              ? 'bg-purple-600 hover:bg-purple-700 text-white' 
                              : 'hover:bg-purple-50'
                          }`}
                        >
                          {totalPages}
                        </Button>
                      );
                    }
                    
                    return pages;
                  })()}
                </div>
                
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCurrentPage(currentPage + 1)}
                  disabled={(currentPage + 1) * limit >= totalQueries}
                  className="shadow-md hover:bg-purple-50"
                >
                  Next
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCurrentPage(Math.ceil(totalQueries / limit) - 1)}
                  disabled={(currentPage + 1) * limit >= totalQueries}
                  className="shadow-md hover:bg-purple-50"
                >
                  Last
                </Button>
              </div>
            </div>
            
            {/* Page Jump */}
            <div className="flex items-center justify-center mt-4 gap-2">
              <span className="text-sm text-gray-600">Go to page:</span>
              <input
                type="number"
                min="1"
                max={Math.ceil(totalQueries / limit)}
                value={currentPage + 1}
                onChange={(e) => {
                  const page = parseInt(e.target.value) - 1;
                  if (page >= 0 && page < Math.ceil(totalQueries / limit)) {
                    setCurrentPage(page);
                  }
                }}
                className="w-16 px-2 py-1 text-sm border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-purple-500"
              />
              <span className="text-sm text-gray-600">of {Math.ceil(totalQueries / limit)}</span>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
};