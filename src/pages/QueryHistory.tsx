import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { format } from 'date-fns';
import api from '@/services/api';
import { useLanguage } from '@/contexts/LanguageContext';
import { useTheme } from '@/contexts/ThemeContext';
import {
  Search,
  Filter,
  ChevronRight,
  Eye,
  Trash2,
  Play,
  Clock,
  CheckCircle,
  XCircle,
  AlertCircle,
  Database,
  Calendar,
  ChevronDown,
  MoreHorizontal,
  RefreshCw,
  Download,
  Copy,
  ExternalLink,
  Sparkles,
  TrendingUp,
  Zap,
  Activity,
  FileText,
  Share2,
  Loader2,
  BarChart3,
  MessageCircle
} from 'lucide-react';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import { Separator } from '@/components/ui/separator';
import { Skeleton } from '@/components/ui/skeleton';
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog';
import {
  Pagination,
  PaginationContent,
  PaginationEllipsis,
  PaginationItem,
  PaginationLink,
  PaginationNext,
  PaginationPrevious,
  PaginationFirst,
  PaginationLast,
} from '@/components/ui/pagination';

interface Query {
  id: string;
  question: string;
  status: 'pending' | 'in_progress' | 'completed' | 'failed' | 'cancelled';
  query_type?: string;
  created_at: string;
  completed_at?: string;
  user_email?: string;
  connection_name?: string;
  generated_sql?: string;
  result?: any;
  result_preview?: string;
  row_count?: number;
  execution_time?: number;
  execution_time_ms?: number;
  error_message?: string;
  data?: any[];
}

const QueryHistory: React.FC = () => {
  const navigate = useNavigate();
  const { t } = useLanguage();
  const { theme: resolvedTheme } = useTheme();
  const [queries, setQueries] = useState<Query[]>([]);
  const [filteredQueries, setFilteredQueries] = useState<Query[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [typeFilter, setTypeFilter] = useState<string>('all');
  const [dateFilter, setDateFilter] = useState<string>('all');
  const [selectedQuery, setSelectedQuery] = useState<Query | null>(null);
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [queryToDelete, setQueryToDelete] = useState<string | null>(null);
  const [exportingQuery, setExportingQuery] = useState<string | null>(null);
  const [sharingQuery, setSharingQuery] = useState<string | null>(null);
  const [currentPage, setCurrentPage] = useState(1);
  const itemsPerPage = 10;

  useEffect(() => {
    fetchQueries();
  }, []);

  useEffect(() => {
    filterQueries();
  }, [queries, searchTerm, statusFilter, typeFilter, dateFilter]);

  const fetchQueries = async () => {
    try {
      setLoading(true);
      const response = await api.get('/queries');
      console.log('Fetched queries:', response.data);
      const queriesData = response.data.queries || response.data || [];
      setQueries(Array.isArray(queriesData) ? queriesData : []);
    } catch (error) {
      console.error('Error fetching queries:', error);
      setQueries([]);
    } finally {
      setLoading(false);
    }
  };

  const filterQueries = () => {
    let filtered = [...queries];
    
    console.log('Filtering with:', { searchTerm, statusFilter, typeFilter, dateFilter });
    console.log('Total queries before filter:', filtered.length);

    if (searchTerm) {
      filtered = filtered.filter(
        q => q.question.toLowerCase().includes(searchTerm.toLowerCase()) ||
             q.connection_name?.toLowerCase().includes(searchTerm.toLowerCase())
      );
    }

    if (statusFilter !== 'all') {
      filtered = filtered.filter(q => q.status === statusFilter);
    }

    if (typeFilter !== 'all') {
      // If query_type is not set in the data, default to 'query' type
      filtered = filtered.filter(q => {
        const queryType = q.query_type || 'query';
        console.log(`Query type for "${q.question}": ${q.query_type} -> defaulted to: ${queryType}`);
        return queryType === typeFilter;
      });
    }

    if (dateFilter !== 'all') {
      const now = new Date();
      const filterDate = new Date();
      
      switch (dateFilter) {
        case 'today':
          filterDate.setHours(0, 0, 0, 0);
          break;
        case 'week':
          filterDate.setDate(now.getDate() - 7);
          break;
        case 'month':
          filterDate.setMonth(now.getMonth() - 1);
          break;
        case 'quarter':
          filterDate.setMonth(now.getMonth() - 3);
          break;
      }
      
      filtered = filtered.filter(q => new Date(q.created_at) >= filterDate);
    }
    
    console.log('Total queries after filter:', filtered.length);
    setFilteredQueries(filtered);
  };

  const handleDelete = async (id: string) => {
    try {
      await api.delete(`/queries/${id}`);
      setQueries(queries.filter(q => q.id !== id));
      setDeleteDialogOpen(false);
      setQueryToDelete(null);
    } catch (error) {
      console.error('Error deleting query:', error);
      alert('Failed to delete query. Please try again.');
    }
  };

  const handleContinue = (query: Query) => {
    navigate(`/assistant?queryId=${query.id}`);
  };

  const handleExport = async (query: Query) => {
    try {
      setExportingQuery(query.id);
      
      // Fetch full query details with results
      const response = await api.get(`/queries/${query.id}`);
      const queryData = response.data;
      
      // Prepare export data
      const exportData = {
        query: query.question,
        status: query.status,
        created_at: query.created_at,
        generated_sql: queryData.generated_sql || query.generated_sql,
        row_count: queryData.row_count || query.row_count,
        execution_time: queryData.execution_time_ms || query.execution_time_ms,
        data: queryData.data || queryData.result || []
      };
      
      // Convert to CSV
      let csv = `Query: ${exportData.query}\n`;
      csv += `Status: ${exportData.status}\n`;
      csv += `Date: ${new Date(exportData.created_at).toLocaleString()}\n`;
      csv += `Rows: ${exportData.row_count || 0}\n`;
      csv += `Execution Time: ${exportData.execution_time || 0}ms\n\n`;
      
      if (exportData.generated_sql) {
        csv += `SQL Query:\n${exportData.generated_sql}\n\n`;
      }
      
      // Add data if available
      if (exportData.data && Array.isArray(exportData.data) && exportData.data.length > 0) {
        const headers = Object.keys(exportData.data[0]);
        csv += headers.join(',') + '\n';
        exportData.data.forEach(row => {
          csv += headers.map(h => JSON.stringify(row[h] || '')).join(',') + '\n';
        });
      }
      
      // Download file
      const blob = new Blob([csv], { type: 'text/csv' });
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `query_${query.id}_${new Date().getTime()}.csv`;
      a.click();
      window.URL.revokeObjectURL(url);
      
    } catch (error) {
      console.error('Error exporting query:', error);
      alert('Failed to export query results. Please try again.');
    } finally {
      setExportingQuery(null);
    }
  };

  const handleShare = async (query: Query) => {
    try {
      setSharingQuery(query.id);
      
      // Create shareable link
      const shareUrl = `${window.location.origin}/query/${query.id}`;
      
      // Try to use native share API if available
      if (navigator.share) {
        await navigator.share({
          title: `Query: ${query.question}`,
          text: `Check out this query result: ${query.question}`,
          url: shareUrl
        });
      } else {
        // Fallback to copying to clipboard
        await navigator.clipboard.writeText(shareUrl);
        alert('Share link copied to clipboard!');
      }
    } catch (error) {
      console.error('Error sharing query:', error);
    } finally {
      setSharingQuery(null);
    }
  };

  const handleCopyQuery = async (query: Query) => {
    try {
      const textToCopy = query.generated_sql || query.question;
      await navigator.clipboard.writeText(textToCopy);
      // You could add a toast notification here
      console.log('Query copied to clipboard');
    } catch (error) {
      console.error('Error copying query:', error);
      alert('Failed to copy query to clipboard');
    }
  };

  // Helper functions to get display labels
  const getStatusLabel = (value: string) => {
    const statusLabels: Record<string, string> = {
      all: t('messageHistory.allStatus'),
      completed: t('messageHistory.completed'),
      pending: t('messageHistory.pending'),
      in_progress: t('messageHistory.inProgress'),
      failed: t('messageHistory.failed'),
      cancelled: t('messageHistory.cancelled')
    };
    return statusLabels[value] || t('messageHistory.allStatus');
  };

  const getTypeLabel = (value: string) => {
    const typeLabels: Record<string, string> = {
      all: t('messageHistory.allTypes'),
      query: t('messageHistory.query'),
      analysis: t('messageHistory.analysis'),
      insight: t('messageHistory.insight')
    };
    return typeLabels[value] || t('messageHistory.allTypes');
  };

  const getDateLabel = (value: string) => {
    const dateLabels: Record<string, string> = {
      all: t('messageHistory.allTime'),
      today: t('messageHistory.today'),
      week: t('messageHistory.last7Days'),
      month: t('messageHistory.lastMonth'),
      quarter: t('messageHistory.last3Months')
    };
    return dateLabels[value] || t('messageHistory.allTime');
  };

  // Pagination logic
  const totalPages = Math.ceil(filteredQueries.length / itemsPerPage);
  const startIndex = (currentPage - 1) * itemsPerPage;
  const endIndex = startIndex + itemsPerPage;
  const paginatedQueries = filteredQueries.slice(startIndex, endIndex);

  // Reset to first page when filters change
  useEffect(() => {
    setCurrentPage(1);
  }, [searchTerm, statusFilter, typeFilter, dateFilter]);

  const handlePageChange = (page: number) => {
    setCurrentPage(page);
    // Scroll to top of list
    window.scrollTo({ top: 200, behavior: 'smooth' });
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'completed':
        return <CheckCircle className={resolvedTheme === 'cosmic' ? "h-4 w-4 text-cyan-400 drop-shadow-[0_0_6px_rgba(6,182,212,0.8)]" : "h-4 w-4 text-emerald-500"} />;
      case 'failed':
        return <XCircle className={resolvedTheme === 'cosmic' ? "h-4 w-4 text-pink-400 drop-shadow-[0_0_6px_rgba(236,72,153,0.8)]" : "h-4 w-4 text-rose-500"} />;
      case 'in_progress':
        return <RefreshCw className={resolvedTheme === 'cosmic' ? "h-4 w-4 text-blue-400 animate-spin drop-shadow-[0_0_6px_rgba(59,130,246,0.8)]" : "h-4 w-4 text-blue-500 animate-spin"} />;
      case 'pending':
        return <Clock className={resolvedTheme === 'cosmic' ? "h-4 w-4 text-yellow-400 drop-shadow-[0_0_6px_rgba(250,204,21,0.8)]" : "h-4 w-4 text-amber-500"} />;
      default:
        return <AlertCircle className={resolvedTheme === 'cosmic' ? "h-4 w-4 text-gray-400" : resolvedTheme === 'dark' ? "h-4 w-4 text-gray-400" : "h-4 w-4 text-gray-500"} />;
    }
  };

  const getStatusBadgeStyles = (status: string) => {
    if (resolvedTheme === 'cosmic') {
      switch (status) {
        case 'completed':
          return 'bg-gradient-to-r from-cyan-400 to-blue-500 text-white border-0 shadow-lg shadow-cyan-500/25';
        case 'failed':
          return 'bg-gradient-to-r from-pink-400 to-rose-500 text-white border-0 shadow-lg shadow-pink-500/25';
        case 'in_progress':
          return 'bg-gradient-to-r from-blue-400 to-indigo-500 text-white border-0 shadow-lg shadow-blue-500/25 animate-pulse';
        case 'pending':
          return 'bg-gradient-to-r from-yellow-400 to-orange-500 text-white border-0 shadow-lg shadow-yellow-500/25';
        default:
          return 'bg-gradient-to-r from-gray-400 to-slate-500 text-white border-0 shadow-lg';
      }
    }
    switch (status) {
      case 'completed':
        return 'bg-gradient-to-r from-emerald-400 to-green-500 text-white border-0 shadow-sm';
      case 'failed':
        return 'bg-gradient-to-r from-rose-400 to-red-500 text-white border-0 shadow-sm';
      case 'in_progress':
        return 'bg-gradient-to-r from-blue-400 to-indigo-500 text-white border-0 shadow-sm animate-pulse';
      case 'pending':
        return 'bg-gradient-to-r from-amber-400 to-orange-500 text-white border-0 shadow-sm';
      default:
        return 'bg-gradient-to-r from-gray-400 to-slate-500 text-white border-0 shadow-sm';
    }
  };

  const getQueryTypeIcon = (type?: string) => {
    switch (type) {
      case 'analysis':
        return <BarChart3 className="h-4 w-4 text-purple-500" />;
      case 'report':
        return <FileText className="h-4 w-4 text-blue-500" />;
      case 'insight':
        return <Sparkles className="h-4 w-4 text-yellow-500" />;
      case 'chat':
        return <MessageCircle className="h-4 w-4 text-green-500" />;
      default:
        return <Database className="h-4 w-4 text-indigo-500" />;
    }
  };

  const formatDate = (date: string) => {
    return format(new Date(date), 'MMM d, yyyy, h:mm a');
  };

  if (loading) {
    return (
      <div className="container mx-auto p-6 space-y-6">
        <div className="flex items-center gap-3">
          <Loader2 className="h-8 w-8 animate-spin text-indigo-500" />
          <div>
            <Skeleton className="h-8 w-48 mb-2" />
            <Skeleton className="h-4 w-64" />
          </div>
        </div>
        <div className="flex gap-4">
          <Skeleton className="h-10 w-96" />
          <Skeleton className="h-10 w-32" />
          <Skeleton className="h-10 w-32" />
        </div>
        <div className="space-y-4">
          {[1, 2, 3, 4, 5].map(i => (
            <Skeleton key={i} className="h-32 w-full rounded-xl" />
          ))}
        </div>
      </div>
    );
  }

  return (
    <TooltipProvider>
      <div className="container mx-auto p-6 max-w-7xl">
        {/* Header with gradient background */}
        <div className="mb-8 relative">
          <div className="absolute inset-0 bg-gradient-to-r from-indigo-500/10 via-purple-500/10 to-pink-500/10 rounded-3xl blur-3xl" />
          <div className="relative">
            <div className="flex items-center gap-3 mb-2">
              <div className={cn(
                "p-3 rounded-2xl shadow-lg",
                resolvedTheme === 'cosmic' 
                  ? "bg-gradient-to-br from-cyan-500 to-blue-600 shadow-cyan-500/25" 
                  : "bg-gradient-to-br from-indigo-500 to-purple-600"
              )}>
                <Activity className={resolvedTheme === 'cosmic' ? "h-6 w-6 text-white drop-shadow-[0_0_8px_rgba(255,255,255,0.8)]" : "h-6 w-6 text-white"} />
              </div>
              <div>
                <h1 className={cn(
                  "text-3xl font-bold tracking-tight",
                  resolvedTheme === 'cosmic' 
                    ? "cosmic-text" 
                    : resolvedTheme === 'dark'
                    ? "text-white"
                    : "bg-gradient-to-r from-indigo-600 to-purple-600 bg-clip-text text-transparent"
                )}>
                  {t('messageHistory.title')}
                </h1>
                <p className={cn(
                  "mt-1",
                  resolvedTheme === 'cosmic' ? "text-cyan-200" : "text-muted-foreground"
                )}>
                  {t('messageHistory.subtitle')}
                </p>
              </div>
            </div>
          </div>
        </div>

        {/* Filters with colorful design */}
        <Card className={cn(
          "mb-6 border-0 shadow-lg",
          resolvedTheme === 'cosmic' 
            ? "bg-gray-900/50 border border-cyan-500/20" 
            : resolvedTheme === 'dark'
            ? "bg-gray-800"
            : "bg-gradient-to-br from-white to-gray-50"
        )}>
          <CardContent className="p-4">
            <div className="flex flex-col lg:flex-row gap-4">
              <div className="relative flex-1 group">
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-muted-foreground group-focus-within:text-indigo-500 transition-colors" />
                <Input
                  placeholder={t('messageHistory.searchPlaceholder')}
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="pl-10 border-2 focus:border-indigo-500 transition-all"
                />
              </div>

              <Select value={statusFilter} onValueChange={setStatusFilter}>
                <SelectTrigger className="w-full lg:w-48 border-2 hover:border-indigo-300 transition-colors">
                  <div className="flex items-center gap-2">
                    <Filter className="h-4 w-4 text-indigo-500" />
                    <span>{getStatusLabel(statusFilter)}</span>
                  </div>
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">
                    <div className="flex items-center gap-2">
                      <Activity className="h-4 w-4" />
                      {t('messageHistory.allStatus')}
                    </div>
                  </SelectItem>
                  <SelectItem value="completed">
                    <div className="flex items-center gap-2">
                      <CheckCircle className="h-4 w-4 text-emerald-500" />
                      {t('messageHistory.completed')}
                    </div>
                  </SelectItem>
                  <SelectItem value="pending">
                    <div className="flex items-center gap-2">
                      <Clock className="h-4 w-4 text-amber-500" />
                      {t('messageHistory.pending')}
                    </div>
                  </SelectItem>
                  <SelectItem value="in_progress">
                    <div className="flex items-center gap-2">
                      <RefreshCw className="h-4 w-4 text-blue-500" />
                      {t('messageHistory.inProgress')}
                    </div>
                  </SelectItem>
                  <SelectItem value="failed">
                    <div className="flex items-center gap-2">
                      <XCircle className="h-4 w-4 text-rose-500" />
                      {t('messageHistory.failed')}
                    </div>
                  </SelectItem>
                </SelectContent>
              </Select>

              <Select value={typeFilter} onValueChange={setTypeFilter}>
                <SelectTrigger className="w-full lg:w-48 border-2 hover:border-purple-300 transition-colors">
                  <div className="flex items-center gap-2">
                    <BarChart3 className="h-4 w-4 text-purple-500" />
                    <span>{getTypeLabel(typeFilter)}</span>
                  </div>
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">{t('messageHistory.allTypes')}</SelectItem>
                  <SelectItem value="query">
                    <div className="flex items-center gap-2">
                      <Database className="h-4 w-4 text-indigo-500" />
                      {t('messageHistory.query')}
                    </div>
                  </SelectItem>
                  <SelectItem value="analysis">
                    <div className="flex items-center gap-2">
                      <BarChart3 className="h-4 w-4 text-purple-500" />
                      {t('messageHistory.analysis')}
                    </div>
                  </SelectItem>
                  <SelectItem value="insight">
                    <div className="flex items-center gap-2">
                      <Sparkles className="h-4 w-4 text-yellow-500" />
                      {t('messageHistory.insight')}
                    </div>
                  </SelectItem>
                </SelectContent>
              </Select>

              <Select value={dateFilter} onValueChange={setDateFilter}>
                <SelectTrigger className="w-full lg:w-48 border-2 hover:border-pink-300 transition-colors">
                  <div className="flex items-center gap-2">
                    <Calendar className="h-4 w-4 text-pink-500" />
                    <span>{getDateLabel(dateFilter)}</span>
                  </div>
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">{t('messageHistory.allTime')}</SelectItem>
                  <SelectItem value="today">{t('messageHistory.today')}</SelectItem>
                  <SelectItem value="week">{t('messageHistory.last7Days')}</SelectItem>
                  <SelectItem value="month">{t('messageHistory.lastMonth')}</SelectItem>
                  <SelectItem value="quarter">{t('messageHistory.last3Months')}</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </CardContent>
        </Card>

        {/* Query List with colorful cards */}
        <div className="h-[calc(100vh-320px)] overflow-y-auto custom-scrollbar">
          <div className="space-y-4 pr-2 pb-4">
            {filteredQueries.length === 0 ? (
              <Card className={cn(
                "border-0 shadow-lg",
                resolvedTheme === 'cosmic' 
                  ? "bg-gray-900/50 border border-cyan-500/20" 
                  : resolvedTheme === 'dark'
                  ? "bg-gray-800"
                  : "bg-gradient-to-br from-gray-50 to-gray-100"
              )}>
                <CardContent className="flex flex-col items-center justify-center py-16">
                  <div className={cn(
                    "p-4 rounded-full mb-4",
                    resolvedTheme === 'cosmic' 
                      ? "bg-gradient-to-br from-cyan-500 to-blue-600 shadow-lg shadow-cyan-500/25" 
                      : "bg-gradient-to-br from-indigo-500 to-purple-600"
                  )}>
                    <Database className={resolvedTheme === 'cosmic' ? "h-12 w-12 text-white drop-shadow-[0_0_10px_rgba(255,255,255,0.8)]" : "h-12 w-12 text-white"} />
                  </div>
                  <h3 className={cn(
                    "text-lg font-semibold mb-2",
                    resolvedTheme === 'cosmic' ? "cosmic-text" : resolvedTheme === 'dark' ? "text-white" : "text-gray-900"
                  )}>No queries found</h3>
                  <p className={cn(
                    "text-center max-w-sm",
                    resolvedTheme === 'cosmic' ? "text-cyan-200" : "text-muted-foreground"
                  )}>
                    {searchTerm || statusFilter !== 'all' || typeFilter !== 'all' || dateFilter !== 'all'
                      ? 'Try adjusting your filters to see more results.'
                      : 'Start by asking a question about your data.'}
                  </p>
                  <Button 
                    onClick={() => navigate('/assistant')}
                    className="mt-4 bg-gradient-to-r from-indigo-500 to-purple-600 hover:from-indigo-600 hover:to-purple-700"
                  >
                    <Sparkles className="h-4 w-4 mr-2" />
                    Start New Query
                  </Button>
                </CardContent>
              </Card>
            ) : (
              paginatedQueries.map((query) => (
                <Card
                  key={query.id}
                  className={cn(
                    "hover:shadow-xl transition-all duration-300 border-0 group overflow-hidden",
                    resolvedTheme === 'cosmic' 
                      ? "bg-gray-900/50 border border-cyan-500/20 hover:border-cyan-400/40" 
                      : resolvedTheme === 'dark'
                      ? "bg-gray-800 hover:bg-gray-750"
                      : "bg-gradient-to-br from-white to-gray-50"
                  )}
                >
                  <div className="absolute inset-0 bg-gradient-to-r from-indigo-500/5 via-purple-500/5 to-pink-500/5 opacity-0 group-hover:opacity-100 transition-opacity pointer-events-none" />
                  <CardContent className="p-6 relative">
                    <div className="flex items-start justify-between">
                      <div className="flex-1 space-y-3">
                        {/* Query Header with colorful badges */}
                        <div className="flex items-center gap-3">
                          <div className="flex items-center gap-2">
                            {getQueryTypeIcon(query.query_type)}
                            <Badge 
                              className={cn(
                                "text-xs font-medium px-2.5 py-0.5",
                                query.query_type === 'analysis' && "bg-gradient-to-r from-purple-400 to-purple-600 text-white",
                                query.query_type === 'insight' && "bg-gradient-to-r from-yellow-400 to-orange-500 text-white",
                                (!query.query_type || query.query_type === 'query') && "bg-gradient-to-r from-indigo-400 to-blue-500 text-white"
                              )}
                            >
                              {getTypeLabel(query.query_type || 'query')}
                            </Badge>
                          </div>
                          <h3 
                            className={cn(
                              "text-lg font-semibold line-clamp-1 transition-colors cursor-pointer",
                              resolvedTheme === 'cosmic' 
                                ? "text-cyan-100 hover:text-cyan-300" 
                                : resolvedTheme === 'dark'
                                ? "text-gray-100 hover:text-blue-400"
                                : "text-gray-900 hover:text-indigo-600"
                            )}
                            onClick={() => navigate(`/query/${query.id}`)}
                          >
                            {query.question}
                          </h3>
                        </div>

                        {/* Status and Meta with colorful elements */}
                        <div className="flex items-center gap-4 text-sm">
                          <div className="flex items-center gap-1.5">
                            {getStatusIcon(query.status)}
                            <Badge className={cn("text-xs", getStatusBadgeStyles(query.status))}>
                              {getStatusLabel(query.status)}
                            </Badge>
                          </div>
                          <Separator orientation="vertical" className="h-4 bg-gradient-to-b from-transparent via-gray-300 to-transparent" />
                          <div className="flex items-center gap-1.5 text-muted-foreground">
                            <Database className="h-3 w-3 text-indigo-500" />
                            <span>{query.connection_name || 'Default'}</span>
                          </div>
                          {query.row_count !== undefined && (
                            <>
                              <Separator orientation="vertical" className="h-4 bg-gradient-to-b from-transparent via-gray-300 to-transparent" />
                              <div className="flex items-center gap-1.5 text-muted-foreground">
                                <TrendingUp className="h-3 w-3 text-emerald-500" />
                                <span className="font-medium">{query.row_count}</span> rows
                              </div>
                            </>
                          )}
                          {query.execution_time_ms !== undefined && (
                            <>
                              <Separator orientation="vertical" className="h-4 bg-gradient-to-b from-transparent via-gray-300 to-transparent" />
                              <div className="flex items-center gap-1.5 text-muted-foreground">
                                <Zap className="h-3 w-3 text-yellow-500" />
                                <span className="font-medium">{query.execution_time_ms}</span>ms
                              </div>
                            </>
                          )}
                        </div>

                        {/* Timestamp with gradient */}
                        <div className="text-sm text-muted-foreground flex items-center gap-1.5">
                          <Clock className="h-3 w-3 text-purple-500" />
                          {formatDate(query.created_at)}
                        </div>
                      </div>

                      {/* Actions with colorful buttons */}
                      <div className="flex items-center gap-2 ml-4">
                        <Tooltip>
                          <TooltipTrigger asChild>
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => navigate(`/query/${query.id}`)}
                              className="border-2 hover:border-indigo-500 hover:bg-indigo-50 transition-all"
                            >
                              <Eye className="h-4 w-4 text-indigo-500" />
                              <span className="ml-2">{t('messageHistory.viewDetails')}</span>
                            </Button>
                          </TooltipTrigger>
                          <TooltipContent>View query details</TooltipContent>
                        </Tooltip>

                        <Tooltip>
                          <TooltipTrigger asChild>
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => handleContinue(query)}
                              className="border-2 hover:border-purple-500 hover:bg-purple-50 transition-all"
                            >
                              <ChevronRight className="h-4 w-4 text-purple-500" />
                              <span className="ml-2">{t('messageHistory.continue')}</span>
                            </Button>
                          </TooltipTrigger>
                          <TooltipContent>Continue this conversation</TooltipContent>
                        </Tooltip>

                        <DropdownMenu>
                          <DropdownMenuTrigger asChild>
                            <Button
                              variant="ghost"
                              size="sm"
                              className="hover:bg-gradient-to-r hover:from-indigo-50 hover:to-purple-50"
                            >
                              <MoreHorizontal className="h-4 w-4" />
                            </Button>
                          </DropdownMenuTrigger>
                          <DropdownMenuContent align="end" className="w-48">
                            <DropdownMenuLabel className="text-sm font-semibold bg-gradient-to-r from-indigo-500 to-purple-600 bg-clip-text text-transparent">
                              {t('messageHistory.actions')}
                            </DropdownMenuLabel>
                            <DropdownMenuSeparator />
                            <DropdownMenuItem
                              onClick={() => handleCopyQuery(query)}
                              className="hover:bg-indigo-50"
                            >
                              <Copy className="h-4 w-4 mr-2 text-indigo-500" />
                              {t('messageHistory.copyQuery')}
                            </DropdownMenuItem>
                            <DropdownMenuItem
                              onClick={() => handleExport(query)}
                              disabled={exportingQuery === query.id}
                              className="hover:bg-emerald-50"
                            >
                              {exportingQuery === query.id ? (
                                <Loader2 className="h-4 w-4 mr-2 animate-spin text-emerald-500" />
                              ) : (
                                <Download className="h-4 w-4 mr-2 text-emerald-500" />
                              )}
                              {t('messageHistory.exportResults')}
                            </DropdownMenuItem>
                            <DropdownMenuItem
                              onClick={() => handleShare(query)}
                              disabled={sharingQuery === query.id}
                              className="hover:bg-purple-50"
                            >
                              {sharingQuery === query.id ? (
                                <Loader2 className="h-4 w-4 mr-2 animate-spin text-purple-500" />
                              ) : (
                                <Share2 className="h-4 w-4 mr-2 text-purple-500" />
                              )}
                              {t('messageHistory.share')}
                            </DropdownMenuItem>
                            <DropdownMenuSeparator />
                            <DropdownMenuItem
                              className="text-rose-600 hover:bg-rose-50 hover:text-rose-700"
                              onClick={() => {
                                setQueryToDelete(query.id);
                                setDeleteDialogOpen(true);
                              }}
                            >
                              <Trash2 className="h-4 w-4 mr-2" />
                              {t('messageHistory.delete')}
                            </DropdownMenuItem>
                          </DropdownMenuContent>
                        </DropdownMenu>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              ))
            )}
          </div>
        </div>

        {/* Pagination with colorful gradient */}
        {totalPages > 1 && (
          <div className="mt-6">
            <Pagination>
              <PaginationContent>
                {currentPage > 1 && (
                  <>
                    <PaginationItem>
                      <PaginationFirst onClick={() => handlePageChange(1)} />
                    </PaginationItem>
                    <PaginationItem>
                      <PaginationPrevious onClick={() => handlePageChange(currentPage - 1)} />
                    </PaginationItem>
                  </>
                )}

                {/* Page numbers */}
                {(() => {
                  const pages = [];
                  const showEllipsisStart = currentPage > 3;
                  const showEllipsisEnd = currentPage < totalPages - 2;

                  if (totalPages <= 7) {
                    // Show all pages if total is 7 or less
                    for (let i = 1; i <= totalPages; i++) {
                      pages.push(i);
                    }
                  } else {
                    // Always show first page
                    pages.push(1);

                    if (showEllipsisStart && currentPage > 4) {
                      pages.push('ellipsis-start');
                    }

                    // Show pages around current page
                    const start = Math.max(2, currentPage - 1);
                    const end = Math.min(totalPages - 1, currentPage + 1);
                    
                    for (let i = start; i <= end; i++) {
                      if (!pages.includes(i)) {
                        pages.push(i);
                      }
                    }

                    if (showEllipsisEnd && currentPage < totalPages - 3) {
                      pages.push('ellipsis-end');
                    }

                    // Always show last page
                    if (!pages.includes(totalPages)) {
                      pages.push(totalPages);
                    }
                  }

                  return pages.map((page, index) => {
                    if (page === 'ellipsis-start' || page === 'ellipsis-end') {
                      return (
                        <PaginationItem key={`ellipsis-${index}`}>
                          <PaginationEllipsis />
                        </PaginationItem>
                      );
                    }

                    return (
                      <PaginationItem key={page}>
                        <PaginationLink
                          onClick={() => handlePageChange(page as number)}
                          isActive={currentPage === page}
                        >
                          {page}
                        </PaginationLink>
                      </PaginationItem>
                    );
                  });
                })()}

                {currentPage < totalPages && (
                  <>
                    <PaginationItem>
                      <PaginationNext onClick={() => handlePageChange(currentPage + 1)} />
                    </PaginationItem>
                    <PaginationItem>
                      <PaginationLast onClick={() => handlePageChange(totalPages)} />
                    </PaginationItem>
                  </>
                )}
              </PaginationContent>
            </Pagination>
          </div>
        )}

        {/* Delete Confirmation Dialog with gradient */}
        <AlertDialog open={deleteDialogOpen} onOpenChange={setDeleteDialogOpen}>
          <AlertDialogContent className="border-0 shadow-2xl">
            <div className="absolute inset-0 bg-gradient-to-br from-rose-500/10 to-red-500/10 rounded-lg" />
            <AlertDialogHeader className="relative">
              <AlertDialogTitle className="flex items-center gap-2">
                <div className="p-2 bg-gradient-to-br from-rose-500 to-red-600 rounded-lg">
                  <AlertCircle className="h-5 w-5 text-white" />
                </div>
                Are you sure?
              </AlertDialogTitle>
              <AlertDialogDescription>
                This action cannot be undone. This will permanently delete the query
                and all associated data from our servers.
              </AlertDialogDescription>
            </AlertDialogHeader>
            <AlertDialogFooter className="relative">
              <AlertDialogCancel className={cn(
                "border-2",
                resolvedTheme === 'cosmic' 
                  ? "border-cyan-500/50 hover:bg-cyan-500/10 text-cyan-300" 
                  : resolvedTheme === 'dark'
                  ? "border-gray-600 hover:bg-gray-700 text-gray-200"
                  : "hover:bg-gray-50"
              )}>Cancel</AlertDialogCancel>
              <AlertDialogAction
                onClick={() => queryToDelete && handleDelete(queryToDelete)}
                className={cn(
                  "text-white",
                  resolvedTheme === 'cosmic' 
                    ? "bg-gradient-to-r from-pink-500 to-rose-600 hover:from-pink-600 hover:to-rose-700 shadow-lg shadow-pink-500/25" 
                    : "bg-gradient-to-r from-rose-500 to-red-600 hover:from-rose-600 hover:to-red-700"
                )}
              >
                Delete Query
              </AlertDialogAction>
            </AlertDialogFooter>
          </AlertDialogContent>
        </AlertDialog>
      </div>
    </TooltipProvider>
  );
};

export default QueryHistory;