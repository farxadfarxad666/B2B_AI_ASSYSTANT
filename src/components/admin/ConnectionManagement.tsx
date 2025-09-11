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
import { useLanguage } from '../../contexts/LanguageContext';
import { useTheme } from '../../contexts/ThemeContext';

export const ConnectionManagement: React.FC = () => {
  const { t } = useLanguage();
  const { resolvedTheme } = useTheme();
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
    const getColorClass = (color: string) => {
      if (resolvedTheme === 'cosmic') {
        switch (color) {
          case 'green': return 'text-emerald-400';
          case 'red': return 'text-red-400';
          case 'yellow': return 'text-yellow-400';
          default: return 'text-cyan-400';
        }
      } else if (resolvedTheme === 'dark') {
        switch (color) {
          case 'green': return 'text-green-400';
          case 'red': return 'text-red-400';
          case 'yellow': return 'text-yellow-400';
          default: return 'text-gray-400';
        }
      } else {
        switch (color) {
          case 'green': return 'text-green-600';
          case 'red': return 'text-red-600';
          case 'yellow': return 'text-yellow-600';
          default: return 'text-gray-600';
        }
      }
    };

    switch (status.toLowerCase()) {
      case 'active':
        return <CheckCircle className={`h-4 w-4 ${getColorClass('green')}`} />;
      case 'error':
        return <AlertCircle className={`h-4 w-4 ${getColorClass('red')}`} />;
      case 'pending':
        return <Clock className={`h-4 w-4 ${getColorClass('yellow')}`} />;
      default:
        return <Wifi className={`h-4 w-4 ${getColorClass('default')}`} />;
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
    const getColorClass = (color: string) => {
      if (resolvedTheme === 'cosmic') {
        switch (color) {
          case 'blue': return 'text-cyan-400';
          case 'orange': return 'text-orange-400';
          case 'red': return 'text-red-400';
          case 'purple': return 'text-purple-400';
          case 'green': return 'text-emerald-400';
          default: return 'text-cyan-300';
        }
      } else if (resolvedTheme === 'dark') {
        switch (color) {
          case 'blue': return 'text-blue-400';
          case 'orange': return 'text-orange-400';
          case 'red': return 'text-red-400';
          case 'purple': return 'text-purple-400';
          case 'green': return 'text-green-400';
          default: return 'text-gray-400';
        }
      } else {
        switch (color) {
          case 'blue': return 'text-blue-600';
          case 'orange': return 'text-orange-600';
          case 'red': return 'text-red-600';
          case 'purple': return 'text-purple-600';
          case 'green': return 'text-green-600';
          default: return 'text-gray-600';
        }
      }
    };

    switch (type.toLowerCase()) {
      case 'postgresql': return getColorClass('blue');
      case 'mysql': return getColorClass('orange');
      case 'sqlserver': return getColorClass('red');
      case 'oracle': return getColorClass('purple');
      case 'sqlite': return getColorClass('green');
      default: return getColorClass('default');
    }
  };

  const getDatabaseIcon = (type: string) => {
    const getColorClass = (color: string) => {
      if (resolvedTheme === 'cosmic') {
        switch (color) {
          case 'blue': return 'text-cyan-400';
          case 'orange': return 'text-orange-400';
          case 'red': return 'text-red-400';
          default: return 'text-cyan-300';
        }
      } else if (resolvedTheme === 'dark') {
        switch (color) {
          case 'blue': return 'text-blue-400';
          case 'orange': return 'text-orange-400';
          case 'red': return 'text-red-400';
          default: return 'text-gray-400';
        }
      } else {
        switch (color) {
          case 'blue': return 'text-blue-600';
          case 'orange': return 'text-orange-600';
          case 'red': return 'text-red-600';
          default: return 'text-gray-600';
        }
      }
    };

    switch (type.toLowerCase()) {
      case 'postgresql': return <Database className={`h-4 w-4 ${getColorClass('blue')}`} />;
      case 'mysql': return <HardDrive className={`h-4 w-4 ${getColorClass('orange')}`} />;
      case 'sqlserver': return <Server className={`h-4 w-4 ${getColorClass('red')}`} />;
      default: return <Database className={`h-4 w-4 ${getColorClass('default')}`} />;
    }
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
              ? 'bg-gradient-to-r from-orange-500 to-amber-600 cosmic-glow'
              : resolvedTheme === 'dark'
              ? 'bg-gradient-to-r from-gray-700 to-gray-600'
              : 'bg-gradient-to-r from-orange-500 to-amber-600'
          }`}>
            <Database className="h-6 w-6 text-white" />
          </div>
          <div>
            <h2 className={`text-2xl font-bold tracking-tight ${
              resolvedTheme === 'cosmic'
                ? 'text-cyan-200 cosmic-text-glow'
                : resolvedTheme === 'dark'
                ? 'text-gray-100'
                : 'text-gray-900'
            }`}>{t('connections.title')}</h2>
            <p className={`font-medium ${
              resolvedTheme === 'cosmic'
                ? 'text-cyan-300'
                : resolvedTheme === 'dark'
                ? 'text-gray-200'
                : 'text-gray-600'
            }`}>
              {t('connections.subtitle')}
            </p>
          </div>
        </div>
        <Button 
          variant="outline" 
          size="sm" 
          onClick={loadConnections} 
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
          <div className="flex items-center gap-4">
            <Select value={selectedTenant} onValueChange={setSelectedTenant}>
              <SelectTrigger className={`w-[200px] ${
                resolvedTheme === 'cosmic' ? 'cosmic-input' : ''
              }`}>
                <SelectValue placeholder={t('connections.allOrganizations')} />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="">{t('connections.allOrganizations')}</SelectItem>
                {/* Note: In a real implementation, you'd load tenants from an API */}
              </SelectContent>
            </Select>
          </div>
        </CardContent>
      </Card>

      {/* Enhanced Connections Summary */}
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
                }`}>{t('connections.active')}</p>
                <p className={`text-2xl font-bold ${
                  resolvedTheme === 'cosmic'
                    ? 'text-emerald-200'
                    : resolvedTheme === 'dark'
                    ? 'text-green-200'
                    : 'text-green-900'
                }`}>
                  {connections.filter(c => c.status === 'active').length}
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
                <AlertCircle className="h-5 w-5 text-white" />
              </div>
              <div className="space-y-1">
                <p className={`text-sm font-medium ${
                  resolvedTheme === 'cosmic'
                    ? 'text-red-300'
                    : resolvedTheme === 'dark'
                    ? 'text-red-300'
                    : 'text-red-800'
                }`}>{t('connections.error')}</p>
                <p className={`text-2xl font-bold ${
                  resolvedTheme === 'cosmic'
                    ? 'text-red-200'
                    : resolvedTheme === 'dark'
                    ? 'text-red-200'
                    : 'text-red-900'
                }`}>
                  {connections.filter(c => c.status === 'error').length}
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
        <Card className={`${
          resolvedTheme === 'cosmic'
            ? 'bg-gradient-to-r from-gray-900/30 to-slate-900/30 border-gray-500/30 cosmic-glow'
            : resolvedTheme === 'dark'
            ? 'bg-gradient-to-r from-gray-800/30 to-slate-800/30 border-gray-600/30'
            : 'bg-gradient-to-r from-gray-50 to-slate-50 border-gray-200'
        }`}>
          <CardContent className="pt-6">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-gray-500 rounded-xl flex items-center justify-center">
                <WifiOff className="h-5 w-5 text-white" />
              </div>
              <div className="space-y-1">
                <p className={`text-sm font-medium ${
                  resolvedTheme === 'cosmic'
                    ? 'text-gray-300'
                    : resolvedTheme === 'dark'
                    ? 'text-gray-300'
                    : 'text-gray-800'
                }`}>{t('connections.inactive')}</p>
                <p className={`text-2xl font-bold ${
                  resolvedTheme === 'cosmic'
                    ? 'text-gray-200'
                    : resolvedTheme === 'dark'
                    ? 'text-gray-200'
                    : 'text-gray-900'
                }`}>
                  {connections.filter(c => !c.is_active).length}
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
                <Database className="h-5 w-5 text-white" />
              </div>
              <div className="space-y-1">
                <p className={`text-sm font-medium ${
                  resolvedTheme === 'cosmic'
                    ? 'text-cyan-300'
                    : resolvedTheme === 'dark'
                    ? 'text-blue-300'
                    : 'text-blue-800'
                }`}>{t('connections.total')}</p>
                <p className={`text-2xl font-bold ${
                  resolvedTheme === 'cosmic'
                    ? 'text-cyan-200'
                    : resolvedTheme === 'dark'
                    ? 'text-blue-200'
                    : 'text-blue-900'
                }`}>{totalConnections}</p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Enhanced Connections Table */}
      <Card className={`backdrop-blur-sm shadow-xl ${
        resolvedTheme === 'cosmic'
          ? 'bg-black/30 border-cyan-500/30 cosmic-glow'
          : resolvedTheme === 'dark'
          ? 'bg-black/95 border-gray-800 shadow-2xl'
          : 'bg-white/90 border-gray-200/50'
      }`}>
        <CardHeader className={`border-b ${
          resolvedTheme === 'cosmic'
            ? 'bg-gradient-to-r from-orange-900/30 to-amber-900/30 border-cyan-500/30'
            : resolvedTheme === 'dark'
            ? 'bg-gradient-to-r from-gray-950/80 to-gray-900/80 border-gray-800'
            : 'bg-gradient-to-r from-orange-50 to-amber-50 border-gray-200/50'
        }`}>
          <CardTitle className={`flex items-center gap-3 text-xl font-bold ${
            resolvedTheme === 'cosmic'
              ? 'text-cyan-200 cosmic-text-glow'
              : resolvedTheme === 'dark'
              ? 'text-gray-100'
              : 'text-gray-900'
          }`}>
            <Database className={`h-6 w-6 ${
              resolvedTheme === 'cosmic'
                ? 'text-orange-400'
                : resolvedTheme === 'dark'
                ? 'text-orange-400'
                : 'text-orange-600'
            }`} />
            {t('connections.databaseConnections')} ({totalConnections})
          </CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          {loading ? (
            <div className="flex items-center justify-center h-64">
              <div className="text-center">
                <div className="w-12 h-12 border-4 border-orange-200 border-t-orange-600 rounded-full animate-spin mx-auto mb-4"></div>
                <p className={`font-medium ${
                  resolvedTheme === 'cosmic'
                    ? 'text-cyan-200'
                    : resolvedTheme === 'dark'
                    ? 'text-gray-300'
                    : 'text-gray-600'
                }`}>{t('connections.loadingConnections')}</p>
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
                  }`}>{t('connections.connection')}</TableHead>
                  <TableHead className={`font-bold text-sm ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-200'
                      : resolvedTheme === 'dark'
                      ? 'text-gray-100'
                      : 'text-gray-700'
                  }`}>{t('connections.organization')}</TableHead>
                  <TableHead className={`font-bold text-sm ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-200'
                      : resolvedTheme === 'dark'
                      ? 'text-gray-100'
                      : 'text-gray-700'
                  }`}>{t('connections.database')}</TableHead>
                  <TableHead className={`font-bold text-sm ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-200'
                      : resolvedTheme === 'dark'
                      ? 'text-gray-100'
                      : 'text-gray-700'
                  }`}>{t('connections.status')}</TableHead>
                  <TableHead className={`font-bold text-sm ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-200'
                      : resolvedTheme === 'dark'
                      ? 'text-gray-100'
                      : 'text-gray-700'
                  }`}>{t('connections.active')}</TableHead>
                  <TableHead className={`font-bold text-sm ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-200'
                      : resolvedTheme === 'dark'
                      ? 'text-gray-100'
                      : 'text-gray-700'
                  }`}>{t('connections.lastScan')}</TableHead>
                  <TableHead className={`font-bold text-sm ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-200'
                      : resolvedTheme === 'dark'
                      ? 'text-gray-100'
                      : 'text-gray-700'
                  }`}>{t('connections.created')}</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {connections.map((connection) => (
                  <TableRow key={connection.id} className={`${
                    resolvedTheme === 'cosmic'
                      ? 'cosmic-table-row hover:bg-cyan-900/20 border-cyan-500/20 bg-gray-800/30'
                      : resolvedTheme === 'dark'
                      ? 'hover:bg-gray-900/90 border-gray-800 bg-black/60'
                      : 'hover:bg-orange-50/50 border-gray-200 bg-white'
                  }`}>
                    <TableCell>
                      <div className="flex items-center gap-3">
                        <div className={`w-10 h-10 rounded-full flex items-center justify-center ${
                          resolvedTheme === 'cosmic'
                            ? 'bg-gradient-to-r from-orange-500 to-amber-600 cosmic-glow'
                            : resolvedTheme === 'dark'
                            ? 'bg-gradient-to-r from-gray-700 to-gray-600 shadow-lg'
                            : 'bg-gradient-to-r from-orange-500 to-amber-600'
                        }`}>
                          {getDatabaseIcon(connection.database_type)}
                        </div>
                        <div>
                          <div className={`font-semibold text-sm ${
                            resolvedTheme === 'cosmic'
                              ? 'text-cyan-100'
                              : resolvedTheme === 'dark'
                              ? 'text-white'
                              : 'text-gray-900'
                          }`}>{connection.name}</div>
                          <div className={`text-sm font-medium ${
                            resolvedTheme === 'cosmic'
                              ? 'text-cyan-200'
                              : resolvedTheme === 'dark'
                              ? 'text-gray-200'
                              : 'text-gray-600'
                          }`}>
                            {connection.host}:{connection.port}
                          </div>
                        </div>
                      </div>
                    </TableCell>
                    <TableCell>
                      {connection.tenant ? (
                        <div className="flex items-center gap-2">
                          <span className={`font-semibold text-sm ${
                            resolvedTheme === 'cosmic'
                              ? 'text-cyan-100'
                              : resolvedTheme === 'dark'
                              ? 'text-white'
                              : 'text-gray-900'
                          }`}>{connection.tenant.name}</span>
                          {!connection.tenant.is_active && (
                            <Badge variant="outline" className="text-xs">{t('connections.inactive')}</Badge>
                          )}
                        </div>
                      ) : (
                        <span className={`${
                          resolvedTheme === 'cosmic'
                            ? 'text-cyan-400/70'
                            : resolvedTheme === 'dark'
                            ? 'text-gray-400'
                            : 'text-gray-400'
                        }`}>{t('connections.noOrganization')}</span>
                      )}
                    </TableCell>
                    <TableCell>
                      <div className="space-y-1">
                        <div className="flex items-center gap-2">
                          <Badge variant="outline" className={`${getDatabaseTypeColor(connection.database_type)} border-current`}>
                            {connection.database_type.toUpperCase()}
                          </Badge>
                        </div>
                        <div className={`text-sm font-mono font-medium ${
                          resolvedTheme === 'cosmic'
                            ? 'text-cyan-200'
                            : resolvedTheme === 'dark'
                            ? 'text-gray-200'
                            : 'text-gray-600'
                        }`}>
                          {connection.database_name}
                          {connection.schema_name && (
                            <div className={`text-xs font-medium ${
                              resolvedTheme === 'cosmic'
                                ? 'text-cyan-300/70'
                                : resolvedTheme === 'dark'
                                ? 'text-gray-300'
                                : 'text-gray-500'
                            }`}>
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
                        <div className={`text-xs mt-1 max-w-[200px] truncate px-2 py-1 rounded ${
                          resolvedTheme === 'cosmic'
                            ? 'text-red-300 bg-red-900/30 border border-red-500/30'
                            : resolvedTheme === 'dark'
                            ? 'text-red-300 bg-red-900/30'
                            : 'text-red-600 bg-red-50'
                        }`}>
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
                        {connection.is_active ? t('common.yes') : t('common.no')}
                      </Badge>
                    </TableCell>
                    <TableCell>
                      {connection.last_scan_at ? (
                        <div className="text-sm flex items-center gap-2">
                          <Clock className={`h-4 w-4 ${
                            resolvedTheme === 'cosmic'
                              ? 'text-cyan-400'
                              : resolvedTheme === 'dark'
                              ? 'text-gray-400'
                              : 'text-gray-400'
                          }`} />
                          <span className={`font-medium ${
                            resolvedTheme === 'cosmic'
                              ? 'text-cyan-200'
                              : resolvedTheme === 'dark'
                              ? 'text-gray-200'
                              : 'text-gray-700'
                          }`}>
                            {format(new Date(connection.last_scan_at), 'MMM dd, HH:mm')}
                          </span>
                        </div>
                      ) : (
                        <span className={`text-sm ${
                          resolvedTheme === 'cosmic'
                            ? 'text-cyan-400/70'
                            : resolvedTheme === 'dark'
                            ? 'text-gray-400'
                            : 'text-gray-400'
                        }`}>{t('connections.neverScanned')}</span>
                      )}
                    </TableCell>
                    <TableCell>
                        <span className={`text-sm font-medium ${
                          resolvedTheme === 'cosmic'
                            ? 'text-cyan-200'
                            : resolvedTheme === 'dark'
                            ? 'text-gray-200'
                            : 'text-gray-600'
                        }`}>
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
                {t('connections.showing')} {currentPage * limit + 1} {t('connections.to')} {Math.min((currentPage + 1) * limit, totalConnections)} {t('connections.of')} {totalConnections} {t('connections.connectionsCount')}
              </p>
              <div className="flex items-center gap-2">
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
                      : 'border-gray-300 text-gray-700 hover:bg-gray-100 disabled:opacity-50'
                  }`}
                >
                  {t('common.previous')}
                </Button>
                <div className={`px-3 py-1 rounded-lg text-sm font-semibold ${
                  resolvedTheme === 'cosmic'
                    ? 'bg-cyan-900/50 text-cyan-300 border border-cyan-500/30'
                    : resolvedTheme === 'dark'
                    ? 'bg-gray-800/80 text-gray-200 border border-gray-600'
                    : 'bg-orange-100 text-orange-800'
                }`}>
                  {t('common.page')} {currentPage + 1}
                </div>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCurrentPage(currentPage + 1)}
                  disabled={(currentPage + 1) * limit >= totalConnections}
                  className={`shadow-md ${
                    resolvedTheme === 'cosmic'
                      ? 'cosmic-button cosmic-button-glow border-cyan-500/30 text-cyan-300 hover:bg-cyan-900/30 disabled:opacity-50'
                      : resolvedTheme === 'dark'
                      ? 'border-gray-700 text-gray-200 hover:bg-gray-800 disabled:opacity-50 bg-gray-900/50'
                      : 'border-gray-300 text-gray-700 hover:bg-gray-100 disabled:opacity-50'
                  }`}
                >
                  {t('common.next')}
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
};