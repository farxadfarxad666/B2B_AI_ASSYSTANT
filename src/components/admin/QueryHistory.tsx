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
import { useLanguage } from '../../contexts/LanguageContext';
import { useTheme } from '../../contexts/ThemeContext';

export const QueryHistory: React.FC = () => {
  const { t } = useLanguage();
  const { resolvedTheme } = useTheme();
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
    const getColorClass = (color: string) => {
      if (resolvedTheme === 'cosmic') {
        switch (color) {
          case 'green': return 'text-emerald-400';
          case 'red': return 'text-red-400';
          case 'blue': return 'text-cyan-400';
          case 'yellow': return 'text-yellow-400';
          default: return 'text-cyan-300';
        }
      } else if (resolvedTheme === 'dark') {
        switch (color) {
          case 'green': return 'text-green-400';
          case 'red': return 'text-red-400';
          case 'blue': return 'text-blue-400';
          case 'yellow': return 'text-yellow-400';
          default: return 'text-gray-400';
        }
      } else {
        switch (color) {
          case 'green': return 'text-green-600';
          case 'red': return 'text-red-600';
          case 'blue': return 'text-blue-600';
          case 'yellow': return 'text-yellow-600';
          default: return 'text-gray-600';
        }
      }
    };

    switch (status.toLowerCase()) {
      case 'completed':
        return <CheckCircle className={`h-4 w-4 ${getColorClass('green')}`} />;
      case 'failed':
        return <XCircle className={`h-4 w-4 ${getColorClass('red')}`} />;
      case 'running':
        return <Zap className={`h-4 w-4 ${getColorClass('blue')}`} />;
      case 'pending':
        return <Clock className={`h-4 w-4 ${getColorClass('yellow')}`} />;
      default:
        return <Activity className={`h-4 w-4 ${getColorClass('default')}`} />;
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
    <div className={`space-y-6 p-6 ${
      resolvedTheme === 'cosmic'
        ? 'bg-gradient-to-br from-black via-purple-900/20 to-cyan-900/20 min-h-screen'
        : resolvedTheme === 'dark'
        ? 'bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 min-h-screen'
        : 'bg-gradient-to-br from-slate-50 to-blue-50 min-h-screen'
    }`}>
      {/* Enhanced Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <div className={`w-12 h-12 rounded-xl flex items-center justify-center shadow-lg ${
            resolvedTheme === 'cosmic'
              ? 'bg-gradient-to-r from-purple-500 to-violet-600 cosmic-glow'
              : resolvedTheme === 'dark'
              ? 'bg-gradient-to-r from-gray-700 to-gray-600'
              : 'bg-gradient-to-r from-purple-500 to-violet-600'
          }`}>
            <BarChart3 className="h-6 w-6 text-white" />
          </div>
          <div>
            <h2 className={`text-2xl font-bold tracking-tight ${
              resolvedTheme === 'cosmic'
                ? 'text-cyan-200 cosmic-text-glow'
                : resolvedTheme === 'dark'
                ? 'text-gray-100'
                : 'text-gray-900'
            }`}>{t('queryHistory.title')}</h2>
            <p className={`font-medium ${
              resolvedTheme === 'cosmic'
                ? 'text-cyan-300'
                : resolvedTheme === 'dark'
                ? 'text-gray-200'
                : 'text-gray-600'
            }`}>
              {t('queryHistory.subtitle')}
            </p>
          </div>
        </div>
        <Button 
          variant="outline" 
          size="sm" 
          onClick={loadQueries} 
          className={`shadow-lg transition-all duration-200 ${
            resolvedTheme === 'cosmic'
              ? 'cosmic-button cosmic-button-glow border-cyan-500/50 text-cyan-200 hover:bg-cyan-900/40 hover:border-cyan-400/70'
              : resolvedTheme === 'dark'
              ? 'border-gray-500 text-gray-200 hover:bg-gray-700/80 hover:border-gray-400 bg-gray-800/50'
              : 'border-gray-400 text-gray-700 hover:bg-gray-100 hover:border-gray-500 bg-white'
          }`}
        >
          <RefreshCw className="h-4 w-4 mr-2" />
          {t('common.refresh')}
        </Button>
      </div>

      {/* Filters */}
      <Card className={`backdrop-blur-sm shadow-lg ${
        resolvedTheme === 'cosmic'
          ? 'bg-black/30 border-cyan-500/30 cosmic-glow'
          : resolvedTheme === 'dark'
          ? 'bg-gray-900/90 border-gray-600 shadow-2xl'
          : 'bg-white/90 border-gray-200/50'
      }`}>
        <CardContent className="pt-6">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              <Select value={selectedTenant} onValueChange={setSelectedTenant}>
                <SelectTrigger className={`w-[200px] ${
                  resolvedTheme === 'cosmic' ? 'cosmic-input' : ''
                }`}>
                  <SelectValue placeholder={t('queryHistory.allOrganizations')} />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="">{t('queryHistory.allOrganizations')}</SelectItem>
                  {/* Note: In a real implementation, you'd load tenants from an API */}
                </SelectContent>
              </Select>
              <Select value={selectedUser} onValueChange={setSelectedUser}>
                <SelectTrigger className={`w-[200px] ${
                  resolvedTheme === 'cosmic' ? 'cosmic-input' : ''
                }`}>
                  <SelectValue placeholder={t('queryHistory.allUsers')} />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="">{t('queryHistory.allUsers')}</SelectItem>
                  {/* Note: In a real implementation, you'd load users from an API */}
                </SelectContent>
              </Select>
            </div>
            
            {/* Page Size Selector */}
            <div className="flex items-center gap-2">
              <span className={`text-sm font-medium ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-200'
                  : resolvedTheme === 'dark'
                  ? 'text-gray-300'
                  : 'text-gray-600'
              }`}>{t('queryHistory.show')}:</span>
              <Select value={pageSize.toString()} onValueChange={(value) => setPageSize(parseInt(value))}>
                <SelectTrigger className={`w-[100px] ${
                  resolvedTheme === 'cosmic' ? 'cosmic-input' : ''
                }`}>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="5">5 {t('queryHistory.queries')}</SelectItem>
                  <SelectItem value="10">10 {t('queryHistory.queries')}</SelectItem>
                  <SelectItem value="20">20 {t('queryHistory.queries')}</SelectItem>
                  <SelectItem value="50">50 {t('queryHistory.queries')}</SelectItem>
                </SelectContent>
              </Select>
              <span className={`text-sm ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-200'
                  : resolvedTheme === 'dark'
                  ? 'text-gray-300'
                  : 'text-gray-600'
              }`}>{t('queryHistory.perPage')}</span>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Enhanced Query Statistics */}
      <div className="grid gap-4 md:grid-cols-4">
        <Card className={`${
          resolvedTheme === 'cosmic'
            ? 'bg-gradient-to-r from-emerald-900/30 to-green-900/30 border-emerald-500/30 cosmic-glow'
            : resolvedTheme === 'dark'
            ? 'bg-gradient-to-r from-green-900/30 to-emerald-900/30 border-green-500/30'
            : 'bg-gradient-to-r from-green-50 to-emerald-50 border-green-200'
        }`}>
          <CardContent className="pt-6">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-green-500 rounded-xl flex items-center justify-center">
                <CheckCircle className="h-5 w-5 text-white" />
              </div>
              <div className="space-y-1">
                <p className={`text-sm font-medium ${
                  resolvedTheme === 'cosmic'
                    ? 'text-emerald-300'
                    : resolvedTheme === 'dark'
                    ? 'text-green-300'
                    : 'text-green-800'
                }`}>{t('queryHistory.completed')}</p>
                <p className={`text-2xl font-bold ${
                  resolvedTheme === 'cosmic'
                    ? 'text-emerald-200'
                    : resolvedTheme === 'dark'
                    ? 'text-green-200'
                    : 'text-green-900'
                }`}>
                  {queries.filter(q => q.status === 'completed').length}
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
        <Card className={`${
          resolvedTheme === 'cosmic'
            ? 'bg-gradient-to-r from-red-900/30 to-rose-900/30 border-red-500/30 cosmic-glow'
            : resolvedTheme === 'dark'
            ? 'bg-gradient-to-r from-red-900/30 to-rose-900/30 border-red-500/30'
            : 'bg-gradient-to-r from-red-50 to-rose-50 border-red-200'
        }`}>
          <CardContent className="pt-6">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-red-500 rounded-xl flex items-center justify-center">
                <XCircle className="h-5 w-5 text-white" />
              </div>
              <div className="space-y-1">
                <p className={`text-sm font-medium ${
                  resolvedTheme === 'cosmic'
                    ? 'text-red-300'
                    : resolvedTheme === 'dark'
                    ? 'text-red-300'
                    : 'text-red-800'
                }`}>{t('queryHistory.failed')}</p>
                <p className={`text-2xl font-bold ${
                  resolvedTheme === 'cosmic'
                    ? 'text-red-200'
                    : resolvedTheme === 'dark'
                    ? 'text-red-200'
                    : 'text-red-900'
                }`}>
                  {queries.filter(q => q.status === 'failed').length}
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
        <Card className={`${
          resolvedTheme === 'cosmic'
            ? 'bg-gradient-to-r from-cyan-900/30 to-indigo-900/30 border-cyan-500/30 cosmic-glow'
            : resolvedTheme === 'dark'
            ? 'bg-gradient-to-r from-blue-900/30 to-indigo-900/30 border-blue-500/30'
            : 'bg-gradient-to-r from-blue-50 to-indigo-50 border-blue-200'
        }`}>
          <CardContent className="pt-6">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-blue-500 rounded-xl flex items-center justify-center">
                <Zap className="h-5 w-5 text-white" />
              </div>
              <div className="space-y-1">
                <p className={`text-sm font-medium ${
                  resolvedTheme === 'cosmic'
                    ? 'text-cyan-300'
                    : resolvedTheme === 'dark'
                    ? 'text-blue-300'
                    : 'text-blue-800'
                }`}>{t('queryHistory.running')}</p>
                <p className={`text-2xl font-bold ${
                  resolvedTheme === 'cosmic'
                    ? 'text-cyan-200'
                    : resolvedTheme === 'dark'
                    ? 'text-blue-200'
                    : 'text-blue-900'
                }`}>
                  {queries.filter(q => q.status === 'running').length}
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
        <Card className={`${
          resolvedTheme === 'cosmic'
            ? 'bg-gradient-to-r from-purple-900/30 to-violet-900/30 border-purple-500/30 cosmic-glow'
            : resolvedTheme === 'dark'
            ? 'bg-gradient-to-r from-purple-900/30 to-violet-900/30 border-purple-500/30'
            : 'bg-gradient-to-r from-purple-50 to-violet-50 border-purple-200'
        }`}>
          <CardContent className="pt-6">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-purple-500 rounded-xl flex items-center justify-center">
                <Activity className="h-5 w-5 text-white" />
              </div>
              <div className="space-y-1">
                <p className={`text-sm font-medium ${
                  resolvedTheme === 'cosmic'
                    ? 'text-purple-300'
                    : resolvedTheme === 'dark'
                    ? 'text-purple-300'
                    : 'text-purple-800'
                }`}>{t('queryHistory.total')}</p>
                <p className={`text-2xl font-bold ${
                  resolvedTheme === 'cosmic'
                    ? 'text-purple-200'
                    : resolvedTheme === 'dark'
                    ? 'text-purple-200'
                    : 'text-purple-900'
                }`}>{totalQueries}</p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Enhanced Queries Table */}
      <Card className={`backdrop-blur-sm shadow-xl ${
        resolvedTheme === 'cosmic'
          ? 'bg-black/30 border-cyan-500/30 cosmic-glow'
          : resolvedTheme === 'dark'
          ? 'bg-black/95 border-gray-800 shadow-2xl'
          : 'bg-white/90 border-gray-200/50'
      }`}>
        <CardHeader className={`border-b ${
          resolvedTheme === 'cosmic'
            ? 'bg-gradient-to-r from-cyan-900/30 to-purple-900/30 border-cyan-500/30'
            : resolvedTheme === 'dark'
            ? 'bg-gradient-to-r from-gray-950/80 to-gray-900/80 border-gray-800'
            : 'bg-gradient-to-r from-purple-50 to-violet-50 border-gray-200/50'
        }`}>
          <CardTitle className={`flex items-center gap-3 text-xl font-bold ${
            resolvedTheme === 'cosmic'
              ? 'text-cyan-200 cosmic-text-glow'
              : resolvedTheme === 'dark'
              ? 'text-gray-100'
              : 'text-gray-900'
          }`}>
            <BarChart3 className={`h-6 w-6 ${
              resolvedTheme === 'cosmic'
                ? 'text-cyan-400'
                : resolvedTheme === 'dark'
                ? 'text-purple-400'
                : 'text-purple-600'
            }`} />
            {t('queryHistory.queryHistory')} ({totalQueries})
          </CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          {loading ? (
            <div className="flex items-center justify-center h-64">
              <div className="text-center">
                <div className={`w-12 h-12 border-4 rounded-full animate-spin mx-auto mb-4 ${
                  resolvedTheme === 'cosmic'
                    ? 'border-cyan-200 border-t-cyan-400'
                    : resolvedTheme === 'dark'
                    ? 'border-purple-200 border-t-purple-600'
                    : 'border-purple-200 border-t-purple-600'
                }`}></div>
                <p className={`font-medium ${
                  resolvedTheme === 'cosmic'
                    ? 'text-cyan-200'
                    : resolvedTheme === 'dark'
                    ? 'text-gray-300'
                    : 'text-gray-600'
                }`}>{t('queryHistory.loadingQueries')}</p>
              </div>
            </div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow className={`${
                  resolvedTheme === 'cosmic'
                    ? 'bg-cyan-900/20 border-cyan-500/30'
                    : resolvedTheme === 'dark'
                    ? 'bg-gray-950/90 border-gray-800'
                    : 'bg-gray-50 border-gray-200'
                }`}>
                  <TableHead className={`font-bold text-sm ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-200'
                      : resolvedTheme === 'dark'
                      ? 'text-gray-100'
                      : 'text-gray-700'
                  }`}>{t('queryHistory.user')}</TableHead>
                  <TableHead className={`font-bold text-sm ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-200'
                      : resolvedTheme === 'dark'
                      ? 'text-gray-100'
                      : 'text-gray-700'
                  }`}>{t('queryHistory.organization')}</TableHead>
                  <TableHead className={`font-bold text-sm ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-200'
                      : resolvedTheme === 'dark'
                      ? 'text-gray-100'
                      : 'text-gray-700'
                  }`}>{t('queryHistory.query')}</TableHead>
                  <TableHead className={`font-bold text-sm ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-200'
                      : resolvedTheme === 'dark'
                      ? 'text-gray-100'
                      : 'text-gray-700'
                  }`}>{t('queryHistory.status')}</TableHead>
                  <TableHead className={`font-bold text-sm ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-200'
                      : resolvedTheme === 'dark'
                      ? 'text-gray-100'
                      : 'text-gray-700'
                  }`}>{t('queryHistory.executionTime')}</TableHead>
                  <TableHead className={`font-bold text-sm ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-200'
                      : resolvedTheme === 'dark'
                      ? 'text-gray-100'
                      : 'text-gray-700'
                  }`}>{t('queryHistory.created')}</TableHead>
                  <TableHead className={`font-bold text-sm text-center ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-200'
                      : resolvedTheme === 'dark'
                      ? 'text-gray-100'
                      : 'text-gray-700'
                  }`}>{t('queryHistory.actions')}</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {queries.map((query) => (
                  <TableRow key={query.id} className={`${
                    resolvedTheme === 'cosmic'
                      ? 'cosmic-table-row hover:bg-cyan-900/20 border-cyan-500/20 bg-gray-800/30'
                      : resolvedTheme === 'dark'
                      ? 'hover:bg-gray-900/90 border-gray-800 bg-black/60'
                      : 'hover:bg-purple-50/50 border-gray-200 bg-white'
                  }`}>
                    <TableCell>
                      {query.user ? (
                        <div className="flex items-center gap-3">
                          <div className={`w-8 h-8 rounded-full flex items-center justify-center text-white font-semibold text-xs ${
                            resolvedTheme === 'cosmic'
                              ? 'bg-gradient-to-r from-purple-500 to-violet-600 cosmic-glow'
                              : resolvedTheme === 'dark'
                              ? 'bg-gradient-to-r from-gray-700 to-gray-600 shadow-lg'
                              : 'bg-gradient-to-r from-purple-500 to-violet-600'
                          }`}>
                            {query.user.email.charAt(0).toUpperCase()}
                          </div>
                          <div>
                            <div className={`font-semibold text-sm ${
                              resolvedTheme === 'cosmic'
                                ? 'text-cyan-100'
                                : resolvedTheme === 'dark'
                                ? 'text-white'
                                : 'text-gray-900'
                            }`}>{query.user.email}</div>
                            {query.user.full_name && (
                              <div className={`text-sm font-medium ${
                                resolvedTheme === 'cosmic'
                                  ? 'text-cyan-300'
                                  : resolvedTheme === 'dark'
                                  ? 'text-gray-200'
                                  : 'text-gray-600'
                              }`}>{query.user.full_name}</div>
                            )}
                          </div>
                        </div>
                      ) : (
                        <span className={`${
                          resolvedTheme === 'cosmic'
                            ? 'text-cyan-300'
                            : resolvedTheme === 'dark'
                            ? 'text-gray-300'
                            : 'text-gray-400'
                        }`}>{t('queryHistory.unknownUser')}</span>
                      )}
                    </TableCell>
                    <TableCell>
                      {query.tenant ? (
                        <div className="flex items-center gap-2">
                          <span className={`font-semibold text-sm ${
                            resolvedTheme === 'cosmic'
                              ? 'text-cyan-100'
                              : resolvedTheme === 'dark'
                              ? 'text-white'
                              : 'text-gray-900'
                          }`}>{query.tenant.name}</span>
                          {!query.tenant.is_active && (
                            <Badge variant="outline" className="text-xs">{t('queryHistory.inactive')}</Badge>
                          )}
                        </div>
                      ) : (
                        <span className={`${
                          resolvedTheme === 'cosmic'
                            ? 'text-cyan-300'
                            : resolvedTheme === 'dark'
                            ? 'text-gray-300'
                            : 'text-gray-400'
                        }`}>{t('queryHistory.noOrganization')}</span>
                      )}
                    </TableCell>
                    <TableCell>
                      <div 
                        className={`max-w-[300px] truncate font-mono text-sm cursor-pointer transition-colors duration-200 px-2 py-1 rounded ${
                          resolvedTheme === 'cosmic'
                            ? 'bg-cyan-900/30 text-cyan-200 hover:text-cyan-100 border border-cyan-500/30'
                            : resolvedTheme === 'dark'
                            ? 'bg-gray-700/50 text-gray-200 hover:text-white border border-gray-600'
                            : 'bg-gray-50 text-gray-900 hover:text-purple-600 border border-gray-200'
                        }`}
                        onClick={() => openQueryDialog(query)}
                        title={t('queryHistory.clickToViewFullQuery')}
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
                        <Timer className={`h-4 w-4 ${
                          resolvedTheme === 'cosmic'
                            ? 'text-cyan-400'
                            : resolvedTheme === 'dark'
                            ? 'text-gray-400'
                            : 'text-gray-400'
                        }`} />
                        <span className={`font-mono text-sm font-medium ${
                          resolvedTheme === 'cosmic'
                            ? 'text-cyan-200'
                            : resolvedTheme === 'dark'
                            ? 'text-gray-200'
                            : 'text-gray-700'
                        }`}>
                          {formatExecutionTime(query.execution_time_ms)}
                        </span>
                      </div>
                    </TableCell>
                    <TableCell>
                      <div className={`text-sm font-medium ${
                        resolvedTheme === 'cosmic'
                          ? 'text-cyan-200'
                          : resolvedTheme === 'dark'
                          ? 'text-gray-200'
                          : 'text-gray-600'
                      }`}>
                        {format(new Date(query.created_at), 'MMM dd, HH:mm:ss')}
                      </div>
                    </TableCell>
                    <TableCell>
                      <div className="flex items-center justify-center">
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => openQueryDialog(query)}
                          className={`${
                            resolvedTheme === 'cosmic'
                              ? 'hover:bg-cyan-900/30 hover:text-cyan-300 text-cyan-400'
                              : resolvedTheme === 'dark'
                              ? 'hover:bg-gray-800 hover:text-white text-gray-200'
                              : 'hover:bg-purple-100 hover:text-purple-700 text-gray-600'
                          }`}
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
              {t('queryHistory.queryDetails')}
            </DialogTitle>
            <DialogDescription>
              {t('queryHistory.queryDetailsDescription')}
            </DialogDescription>
          </DialogHeader>
          {selectedQuery && (
            <div className="grid gap-6 py-4 overflow-y-auto">
              <div className="grid grid-cols-2 gap-6">
                <div className="space-y-4">
                  <div className="p-4 bg-blue-50 rounded-xl border border-blue-200">
                    <h4 className="font-semibold text-sm text-blue-800 mb-2">{t('queryHistory.userInformation')}</h4>
                    <p className="text-sm text-blue-700">
                      {selectedQuery.user?.email || t('queryHistory.unknown')}
                      {selectedQuery.user?.full_name && (
                        <span className="block text-blue-600">({selectedQuery.user.full_name})</span>
                      )}
                    </p>
                  </div>
                  <div className="p-4 bg-green-50 rounded-xl border border-green-200">
                    <h4 className="font-semibold text-sm text-green-800 mb-2">{t('queryHistory.organization')}</h4>
                    <p className="text-sm text-green-700">{selectedQuery.tenant?.name || t('queryHistory.unknown')}</p>
                  </div>
                </div>
                <div className="space-y-4">
                  <div className="p-4 bg-purple-50 rounded-xl border border-purple-200">
                    <h4 className="font-semibold text-sm text-purple-800 mb-2">{t('queryHistory.status')}</h4>
                    <div className="flex items-center gap-2">
                      {getStatusIcon(selectedQuery.status)}
                      <Badge variant={getStatusBadgeVariant(selectedQuery.status)}>
                        {selectedQuery.status}
                      </Badge>
                    </div>
                  </div>
                  <div className="p-4 bg-orange-50 rounded-xl border border-orange-200">
                    <h4 className="font-semibold text-sm text-orange-800 mb-2">{t('queryHistory.executionTime')}</h4>
                    <p className="text-sm font-mono text-orange-700">
                      {formatExecutionTime(selectedQuery.execution_time_ms)}
                    </p>
                  </div>
                </div>
              </div>
              
              <div className="grid grid-cols-2 gap-6">
                <div className="p-4 bg-gray-50 rounded-xl border border-gray-200">
                  <h4 className="font-semibold text-sm text-gray-800 mb-2">{t('queryHistory.created')}</h4>
                  <p className="text-sm text-gray-700">
                    {format(new Date(selectedQuery.created_at), 'MMM dd, yyyy HH:mm:ss')}
                  </p>
                </div>
                <div className="p-4 bg-gray-50 rounded-xl border border-gray-200">
                  <h4 className="font-semibold text-sm text-gray-800 mb-2">{t('queryHistory.updated')}</h4>
                  <p className="text-sm text-gray-700">
                    {format(new Date(selectedQuery.updated_at), 'MMM dd, yyyy HH:mm:ss')}
                  </p>
                </div>
              </div>
              
              <div className="space-y-3">
                <h4 className="font-semibold text-sm text-gray-800 flex items-center gap-2">
                  <Code className="h-4 w-4" />
                  {t('queryHistory.sqlQuery')}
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
                    {t('queryHistory.errorMessage')}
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
        <Card className={`backdrop-blur-sm shadow-lg ${
          resolvedTheme === 'cosmic'
            ? 'bg-black/30 border-cyan-500/30 cosmic-glow'
            : resolvedTheme === 'dark'
            ? 'bg-gray-950/95 border-gray-700 shadow-2xl'
            : 'bg-white/90 border-gray-200/50'
        }`}>
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <p className={`text-sm font-semibold ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-100'
                  : resolvedTheme === 'dark'
                  ? 'text-gray-100'
                  : 'text-gray-600'
              }`}>
                {t('queryHistory.showing')} <span className={`font-bold ${
                  resolvedTheme === 'cosmic'
                    ? 'text-cyan-300'
                    : resolvedTheme === 'dark'
                    ? 'text-purple-300'
                    : 'text-purple-600'
                }`}>{currentPage * limit + 1}</span> {t('queryHistory.to')}{' '}
                <span className={`font-bold ${
                  resolvedTheme === 'cosmic'
                    ? 'text-cyan-300'
                    : resolvedTheme === 'dark'
                    ? 'text-purple-300'
                    : 'text-purple-600'
                }`}>{Math.min((currentPage + 1) * limit, totalQueries)}</span> {t('queryHistory.of')}{' '}
                <span className={`font-bold ${
                  resolvedTheme === 'cosmic'
                    ? 'text-cyan-300'
                    : resolvedTheme === 'dark'
                    ? 'text-purple-300'
                    : 'text-purple-600'
                }`}>{totalQueries}</span> {t('queryHistory.queries')}
              </p>
              <div className="flex items-center gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCurrentPage(0)}
                  disabled={currentPage === 0}
                  className={`shadow-md ${
                    resolvedTheme === 'cosmic'
                      ? 'cosmic-button cosmic-button-glow border-cyan-500/30 text-cyan-300 hover:bg-cyan-900/30 disabled:opacity-50'
                      : resolvedTheme === 'dark'
                      ? 'border-gray-700 text-gray-200 hover:bg-gray-800 disabled:opacity-50 bg-gray-900/50'
                      : 'hover:bg-purple-50'
                  }`}
                >
                  {t('queryHistory.first')}
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCurrentPage(Math.max(0, currentPage - 1))}
                  disabled={currentPage === 0}
                  className={`shadow-md ${
                    resolvedTheme === 'cosmic'
                      ? 'cosmic-button cosmic-button-glow border-cyan-500/30 text-cyan-300 hover:bg-cyan-900/30 disabled:opacity-50'
                      : resolvedTheme === 'dark'
                      ? 'border-gray-700 text-gray-200 hover:bg-gray-800 disabled:opacity-50 bg-gray-900/50'
                      : 'hover:bg-purple-50'
                  }`}
                >
                  {t('queryHistory.previous')}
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
                          1
                        </Button>
                      );
                    }
                    
                    // Show ellipsis if needed
                    if (currentPage > 2) {
                      pages.push(<span key="dots-1" className={`px-2 ${
                        resolvedTheme === 'cosmic'
                          ? 'text-cyan-300'
                          : resolvedTheme === 'dark'
                          ? 'text-gray-300'
                          : 'text-gray-400'
                      }`}>...</span>);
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
                            {i + 1}
                          </Button>
                        );
                      }
                    }
                    
                    // Show ellipsis if needed
                    if (currentPage < totalPages - 3) {
                      pages.push(<span key="dots-2" className={`px-2 ${
                        resolvedTheme === 'cosmic'
                          ? 'text-cyan-300'
                          : resolvedTheme === 'dark'
                          ? 'text-gray-300'
                          : 'text-gray-400'
                      }`}>...</span>);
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
                  className={`shadow-md ${
                    resolvedTheme === 'cosmic'
                      ? 'cosmic-button cosmic-button-glow border-cyan-500/30 text-cyan-300 hover:bg-cyan-900/30 disabled:opacity-50'
                      : resolvedTheme === 'dark'
                      ? 'border-gray-700 text-gray-200 hover:bg-gray-800 disabled:opacity-50 bg-gray-900/50'
                      : 'hover:bg-purple-50'
                  }`}
                >
                  {t('queryHistory.next')}
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCurrentPage(Math.ceil(totalQueries / limit) - 1)}
                  disabled={(currentPage + 1) * limit >= totalQueries}
                  className={`shadow-md ${
                    resolvedTheme === 'cosmic'
                      ? 'cosmic-button cosmic-button-glow border-cyan-500/30 text-cyan-300 hover:bg-cyan-900/30 disabled:opacity-50'
                      : resolvedTheme === 'dark'
                      ? 'border-gray-700 text-gray-200 hover:bg-gray-800 disabled:opacity-50 bg-gray-900/50'
                      : 'hover:bg-purple-50'
                  }`}
                >
                  {t('queryHistory.last')}
                </Button>
              </div>
            </div>
            
            {/* Page Jump */}
            <div className="flex items-center justify-center mt-4 gap-2">
              <span className={`text-sm ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-200'
                  : resolvedTheme === 'dark'
                  ? 'text-gray-200'
                  : 'text-gray-600'
              }`}>{t('queryHistory.goToPage')}:</span>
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
                className={`w-16 px-2 py-1 text-sm rounded-md focus:outline-none focus:ring-2 ${
                  resolvedTheme === 'cosmic'
                    ? 'bg-cyan-900/30 border border-cyan-500/30 text-cyan-200 focus:ring-cyan-500'
                    : resolvedTheme === 'dark'
                    ? 'bg-gray-800 border border-gray-600 text-gray-200 focus:ring-purple-500'
                    : 'border border-gray-300 text-gray-900 focus:ring-purple-500'
                }`}
              />
              <span className={`text-sm ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-200'
                  : resolvedTheme === 'dark'
                  ? 'text-gray-200'
                  : 'text-gray-600'
              }`}>{t('queryHistory.of')} {Math.ceil(totalQueries / limit)}</span>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
};