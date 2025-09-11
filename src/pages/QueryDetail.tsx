import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { format } from 'date-fns';
import api from '@/services/api';
import { useLanguage } from '@/contexts/LanguageContext';
import { useTheme } from '@/contexts/ThemeContext';
import {
  ArrowLeft,
  Clock,
  Database,
  CheckCircle,
  XCircle,
  AlertCircle,
  RefreshCw,
  Copy,
  Download,
  Share2,
  Trash2,
  ChevronRight,
  Code2,
  Table2,
  BarChart3,
  MessageSquare,
  User,
  Bot,
  ExternalLink,
  Play,
  Maximize2
} from 'lucide-react';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import {
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
} from '@/components/ui/tabs';
import { Separator } from '@/components/ui/separator';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Skeleton } from '@/components/ui/skeleton';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
import { IntelligentChartRenderer } from '@/components/charts/IntelligentChartRenderer';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { oneDark } from 'react-syntax-highlighter/dist/esm/styles/prism';

interface QueryDetails {
  id: string;
  question: string;
  status: 'pending' | 'in_progress' | 'completed' | 'failed' | 'cancelled';
  query_type?: string;
  created_at: string;
  completed_at?: string;
  user_email?: string;
  connection_name?: string;
  connection_id?: string;
  generated_sql?: string;
  result?: any;
  result_preview?: string;
  row_count?: number;
  execution_time?: number;
  execution_time_ms?: number;
  error_message?: string;
  llm_tokens_used?: number;
  llm_cost?: number;
  cached?: boolean;
  metadata?: any;
}

interface Message {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  created_at: string;
  metadata?: any;
}

const QueryDetail: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { t } = useLanguage();
  const { theme: resolvedTheme } = useTheme();
  const [query, setQuery] = useState<QueryDetails | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [loading, setLoading] = useState(true);
  const [sqlDialogOpen, setSqlDialogOpen] = useState(false);
  const [resultData, setResultData] = useState<any[]>([]);
  const [activeTab, setActiveTab] = useState('conversation');

  useEffect(() => {
    if (id) {
      fetchQueryDetails();
      fetchMessages();
    }
  }, [id]);

  const fetchQueryDetails = async () => {
    try {
      setLoading(true);
      const response = await api.get(`/queries/${id}`);
      const data = response.data;
      setQuery(data);
      
      // Parse result data if available
      if (data.result) {
        try {
          const parsedResult = typeof data.result === 'string' 
            ? JSON.parse(data.result) 
            : data.result;
          setResultData(Array.isArray(parsedResult) ? parsedResult : []);
        } catch {
          setResultData([]);
        }
      } else if (data.data) {
        // Handle data directly from response
        setResultData(Array.isArray(data.data) ? data.data : []);
      }
    } catch (error) {
      console.error('Error fetching query details:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchMessages = async () => {
    try {
      const response = await api.get(`/queries/${id}/messages`);
      setMessages(response.data || []);
    } catch (error) {
      console.error('Error fetching messages:', error);
      // Messages endpoint might not exist, which is fine
      setMessages([]);
    }
  };

  const handleContinue = () => {
    navigate(`/chat?queryId=${id}`);
  };

  const handleCopySQL = () => {
    if (query?.generated_sql) {
      navigator.clipboard.writeText(query.generated_sql);
    }
  };

  const handleExportResults = () => {
    if (resultData.length > 0) {
      const csv = convertToCSV(resultData);
      const blob = new Blob([csv], { type: 'text/csv' });
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `query_${id}_results.csv`;
      a.click();
    }
  };

  const convertToCSV = (data: any[]) => {
    if (data.length === 0) return '';
    const headers = Object.keys(data[0]);
    const csvHeaders = headers.join(',');
    const csvRows = data.map(row => 
      headers.map(header => JSON.stringify(row[header] || '')).join(',')
    );
    return [csvHeaders, ...csvRows].join('\n');
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'completed':
        return <CheckCircle className={resolvedTheme === 'cosmic' ? "h-5 w-5 text-cyan-400 drop-shadow-[0_0_8px_rgba(6,182,212,0.8)]" : "h-5 w-5 text-green-500"} />;
      case 'failed':
        return <XCircle className={resolvedTheme === 'cosmic' ? "h-5 w-5 text-pink-400 drop-shadow-[0_0_8px_rgba(236,72,153,0.8)]" : "h-5 w-5 text-red-500"} />;
      case 'in_progress':
        return <RefreshCw className={resolvedTheme === 'cosmic' ? "h-5 w-5 text-blue-400 animate-spin drop-shadow-[0_0_8px_rgba(59,130,246,0.8)]" : "h-5 w-5 text-blue-500 animate-spin"} />;
      case 'pending':
        return <Clock className={resolvedTheme === 'cosmic' ? "h-5 w-5 text-yellow-400 drop-shadow-[0_0_8px_rgba(250,204,21,0.8)]" : "h-5 w-5 text-yellow-500"} />;
      default:
        return <AlertCircle className={resolvedTheme === 'cosmic' ? "h-5 w-5 text-gray-400" : resolvedTheme === 'dark' ? "h-5 w-5 text-gray-400" : "h-5 w-5 text-gray-500"} />;
    }
  };

  const formatDate = (date: string) => {
    return format(new Date(date), 'MMM d, yyyy, h:mm:ss a');
  };

  if (loading) {
    return (
      <div className="container mx-auto p-6 space-y-6">
        <Skeleton className="h-8 w-32" />
        <Skeleton className="h-12 w-96" />
        <div className="grid grid-cols-4 gap-4">
          {[1, 2, 3, 4].map(i => (
            <Skeleton key={i} className="h-24" />
          ))}
        </div>
        <Skeleton className="h-96 w-full" />
      </div>
    );
  }

  if (!query) {
    return (
      <div className="container mx-auto p-6">
        <Alert>
          <AlertCircle className="h-4 w-4" />
          <AlertTitle>{t('queryDetail.notFound')}</AlertTitle>
          <AlertDescription>
            {t('queryDetail.notFoundDescription')}
          </AlertDescription>
        </Alert>
      </div>
    );
  }

  return (
    <TooltipProvider>
      <div className="container mx-auto p-6 max-w-7xl">
        {/* Header */}
        <div className="mb-6">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => navigate('/queries')}
            className="mb-4"
          >
            <ArrowLeft className="h-4 w-4 mr-2" />
            {t('queryDetail.backToQueries')}
          </Button>

          <div className="flex items-start justify-between">
            <div className="space-y-2">
              <h1 className={cn(
                "text-3xl font-bold tracking-tight",
                resolvedTheme === 'cosmic' ? "cosmic-text" : resolvedTheme === 'dark' ? "text-white" : "text-gray-900"
              )}>
                {query.question}
              </h1>
              <div className={cn(
                "flex items-center gap-4 text-sm",
                resolvedTheme === 'cosmic' ? "text-cyan-200" : "text-muted-foreground"
              )}>
                <div className="flex items-center gap-1">
                  {getStatusIcon(query.status)}
                  <span className="capitalize">{t(`messageHistory.${query.status}`)}</span>
                </div>
                <Separator orientation="vertical" className="h-4" />
                <div className="flex items-center gap-1">
                  <Database className="h-4 w-4" />
                  <span>{query.connection_name || t('queryDetail.defaultDatabase')}</span>
                </div>
                <Separator orientation="vertical" className="h-4" />
                <div className="flex items-center gap-1">
                  <Clock className="h-4 w-4" />
                  <span>{formatDate(query.created_at)}</span>
                </div>
              </div>
            </div>

            <div className="flex gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={handleContinue}
              >
                <ChevronRight className="h-4 w-4 mr-2" />
                {t('messageHistory.continue')}
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={handleExportResults}
                disabled={!resultData || resultData.length === 0}
              >
                <Download className="h-4 w-4 mr-2" />
                {t('queryDetail.export')}
              </Button>
            </div>
          </div>
        </div>

        {/* Metrics Cards */}
        <div className="grid gap-4 md:grid-cols-4 mb-6">
          <Card>
            <CardHeader className="pb-2">
              <CardDescription>{t('queryDetail.executionTime')}</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">
                {query.execution_time_ms ? `${query.execution_time_ms}ms` : 'N/A'}
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="pb-2">
              <CardDescription>{t('queryDetail.rowsReturned')}</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">
                {query.row_count?.toLocaleString() || '0'}
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="pb-2">
              <CardDescription>{t('queryDetail.tokensUsed')}</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">
                {query.llm_tokens_used?.toLocaleString() || 'N/A'}
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="pb-2">
              <CardDescription>{t('queryDetail.queryCost')}</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">
                {query.llm_cost ? `$${query.llm_cost.toFixed(4)}` : 'N/A'}
              </div>
              {query.cached && (
                <Badge variant="secondary" className="mt-1">
                  {t('queryDetail.cached')}
                </Badge>
              )}
            </CardContent>
          </Card>
        </div>

        {/* Main Content Tabs */}
        <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-4">
          <TabsList className="grid w-full grid-cols-4">
            <TabsTrigger value="conversation">
              <MessageSquare className="h-4 w-4 mr-2" />
              {t('queryDetail.conversation')}
            </TabsTrigger>
            <TabsTrigger value="sql">
              <Code2 className="h-4 w-4 mr-2" />
              {t('queryDetail.sqlQuery')}
            </TabsTrigger>
            <TabsTrigger value="results">
              <Table2 className="h-4 w-4 mr-2" />
              {t('queryDetail.results')}
            </TabsTrigger>
            <TabsTrigger value="visualization">
              <BarChart3 className="h-4 w-4 mr-2" />
              {t('queryDetail.visualization')}
            </TabsTrigger>
          </TabsList>

          {/* Conversation Tab */}
          <TabsContent value="conversation" className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle>{t('queryDetail.conversationHistory')}</CardTitle>
                <CardDescription>
                  {t('queryDetail.conversationHistoryDescription')}
                </CardDescription>
              </CardHeader>
              <CardContent>
                <ScrollArea className="h-[500px] pr-4">
                  <div className="space-y-4">
                    {/* Initial Question */}
                    <div className="flex gap-3">
                      <div className="flex-shrink-0 w-8 h-8 rounded-full bg-primary/10 flex items-center justify-center">
                        <User className="h-4 w-4 text-primary" />
                      </div>
                      <div className="flex-1 space-y-1">
                        <div className="flex items-center gap-2">
                          <span className="font-semibold">{t('queryDetail.you')}</span>
                          <span className="text-xs text-muted-foreground">
                            {formatDate(query.created_at)}
                          </span>
                        </div>
                        <div className="bg-muted rounded-lg p-3">
                          {query.question}
                        </div>
                      </div>
                    </div>

                    {/* Generated SQL Response */}
                    {query.generated_sql && (
                      <div className="flex gap-3">
                        <div className="flex-shrink-0 w-8 h-8 rounded-full bg-green-500/10 flex items-center justify-center">
                          <Bot className="h-4 w-4 text-green-500" />
                        </div>
                        <div className="flex-1 space-y-1">
                          <div className="flex items-center gap-2">
                            <span className="font-semibold">{t('queryDetail.assistant')}</span>
                            <span className="text-xs text-muted-foreground">
                              {query.completed_at && formatDate(query.completed_at)}
                            </span>
                          </div>
                          <div className="space-y-3">
                            <div className="bg-muted rounded-lg p-3">
                              {t('queryDetail.generatedSqlMessage')}
                            </div>
                            {query.status === 'completed' && resultData.length > 0 && (
                              <div className="bg-muted rounded-lg p-3">
                                {t('queryDetail.queryReturnedRows').replace('{{count}}', String(query.row_count))}
                                {query.execution_time_ms && (
                                  <span className="ml-1">
                                    {t('queryDetail.executionTimeMessage').replace('{{ms}}', String(query.execution_time_ms))}
                                  </span>
                                )}
                              </div>
                            )}
                            {query.error_message && (
                              <Alert variant="destructive">
                                <AlertCircle className="h-4 w-4" />
                                <AlertTitle>{t('queryDetail.error')}</AlertTitle>
                                <AlertDescription>
                                  {query.error_message}
                                </AlertDescription>
                              </Alert>
                            )}
                          </div>
                        </div>
                      </div>
                    )}

                    {/* Additional Messages */}
                    {messages.map((message) => (
                      <div key={message.id} className="flex gap-3">
                        <div className={cn(
                          "flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center",
                          message.role === 'user' 
                            ? "bg-primary/10" 
                            : "bg-green-500/10"
                        )}>
                          {message.role === 'user' 
                            ? <User className="h-4 w-4 text-primary" />
                            : <Bot className="h-4 w-4 text-green-500" />
                          }
                        </div>
                        <div className="flex-1 space-y-1">
                          <div className="flex items-center gap-2">
                            <span className="font-semibold">
                              {message.role === 'user' ? t('queryDetail.you') : t('queryDetail.assistant')}
                            </span>
                            <span className="text-xs text-muted-foreground">
                              {formatDate(message.created_at)}
                            </span>
                          </div>
                          <div className="bg-muted rounded-lg p-3">
                            {message.content}
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </ScrollArea>
              </CardContent>
            </Card>
          </TabsContent>

          {/* SQL Tab */}
          <TabsContent value="sql" className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle>{t('queryDetail.generatedSqlQuery')}</CardTitle>
                <CardDescription>
                  {t('queryDetail.generatedSqlQueryDescription')}
                </CardDescription>
                <div className="flex gap-2 mt-4">
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={handleCopySQL}
                  >
                    <Copy className="h-4 w-4 mr-2" />
                    {t('queryDetail.copySql')}
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => setSqlDialogOpen(true)}
                  >
                    <Maximize2 className="h-4 w-4 mr-2" />
                    {t('queryDetail.expand')}
                  </Button>
                </div>
              </CardHeader>
              <CardContent>
                {query.generated_sql ? (
                  <div className="rounded-lg overflow-hidden">
                    <SyntaxHighlighter
                      language="sql"
                      style={oneDark}
                      customStyle={{
                        margin: 0,
                        borderRadius: '0.5rem',
                      }}
                    >
                      {query.generated_sql}
                    </SyntaxHighlighter>
                  </div>
                ) : (
                  <Alert>
                    <AlertCircle className="h-4 w-4" />
                    <AlertTitle>{t('queryDetail.noSqlGenerated')}</AlertTitle>
                    <AlertDescription>
                      {t('queryDetail.noSqlGeneratedDescription')}
                    </AlertDescription>
                  </Alert>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          {/* Results Tab */}
          <TabsContent value="results" className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle>{t('queryDetail.queryResults')}</CardTitle>
                <CardDescription>
                  {t('queryDetail.queryResultsDescription')}
                </CardDescription>
              </CardHeader>
              <CardContent>
                {resultData && resultData.length > 0 ? (
                  <ScrollArea className="h-[500px]">
                    <Table>
                      <TableHeader>
                        <TableRow>
                          {Object.keys(resultData[0]).map((key) => (
                            <TableHead key={key}>{key}</TableHead>
                          ))}
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {resultData.slice(0, 100).map((row, idx) => (
                          <TableRow key={idx}>
                            {Object.values(row).map((value: any, cellIdx) => (
                              <TableCell key={cellIdx}>
                                {value !== null && value !== undefined
                                  ? String(value)
                                  : '-'}
                              </TableCell>
                            ))}
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                    {resultData.length > 100 && (
                      <div className="text-center py-4 text-sm text-muted-foreground">
                        {t('queryDetail.showingFirstRows')
                          .replace('{{shown}}', '100')
                          .replace('{{total}}', String(resultData.length))}
                      </div>
                    )}
                  </ScrollArea>
                ) : (
                  <Alert>
                    <AlertCircle className="h-4 w-4" />
                    <AlertTitle>{t('queryDetail.noResults')}</AlertTitle>
                    <AlertDescription>
                      {t('queryDetail.noResultsDescription')}
                    </AlertDescription>
                  </Alert>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          {/* Visualization Tab */}
          <TabsContent value="visualization" className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle>{t('queryDetail.dataVisualization')}</CardTitle>
                <CardDescription>
                  {t('queryDetail.dataVisualizationDescription')}
                </CardDescription>
              </CardHeader>
              <CardContent>
                {query.visualizations && query.visualizations.length > 0 ? (
                  <IntelligentChartRenderer
                    visualization={query.visualizations[0]}
                    data={query.data || query.result_preview || []}
                    title="Query Results Visualization"
                    description={query.question}
                  />
                ) : (
                  <div className="flex items-center justify-center h-96 bg-muted rounded-lg">
                    <div className="text-center space-y-3">
                      <BarChart3 className="h-12 w-12 mx-auto text-muted-foreground" />
                      <h3 className="font-semibold">{t('queryDetail.visualizationComingSoon')}</h3>
                      <p className="text-sm text-muted-foreground max-w-sm">
                        {t('queryDetail.visualizationComingSoonDescription')}
                      </p>
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>

        {/* SQL Dialog */}
        <Dialog open={sqlDialogOpen} onOpenChange={setSqlDialogOpen}>
          <DialogContent className="max-w-4xl max-h-[80vh] overflow-auto">
            <DialogHeader>
              <DialogTitle>{t('queryDetail.sqlQuery')}</DialogTitle>
              <DialogDescription>
                {t('queryDetail.fullSqlQueryDescription')}
              </DialogDescription>
            </DialogHeader>
            {query.generated_sql && (
              <div className="mt-4">
                <SyntaxHighlighter
                  language="sql"
                  style={oneDark}
                  customStyle={{
                    margin: 0,
                    borderRadius: '0.5rem',
                  }}
                >
                  {query.generated_sql}
                </SyntaxHighlighter>
                <div className="mt-4 flex justify-end">
                  <Button onClick={handleCopySQL}>
                    <Copy className="h-4 w-4 mr-2" />
                    {t('queryDetail.copyToClipboard')}
                  </Button>
                </div>
              </div>
            )}
          </DialogContent>
        </Dialog>
      </div>
    </TooltipProvider>
  );
};

export default QueryDetail;