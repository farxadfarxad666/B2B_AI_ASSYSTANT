import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Calendar, Search, Filter, MessageSquare, BarChart3, FileText, Clock, Trash2, X, AlertTriangle, Eye, Code, Database, Activity, CheckCircle, XCircle, Zap, RefreshCw, ArrowRight } from 'lucide-react';
import api from '../services/api';
import { useLanguage } from '../contexts/LanguageContext';
import { useTheme } from '../contexts/ThemeContext';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';

interface HistoryMessage {
  id: string;
  question: string;
  status: string;
  created_at: string;
  generated_sql?: string;
  row_count?: number;
  execution_time_ms?: number;
  error_message?: string;
  completed_at?: string;
}

interface ConversationMessage {
  id: string;
  type: string;
  content: string;
  timestamp: Date;
  status: string;
  queryId?: string;
  queryResponse?: any;
}

const MessageHistory = () => {
  const navigate = useNavigate();
  const { t } = useLanguage();
  const { resolvedTheme } = useTheme();
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedFilter, setSelectedFilter] = useState('all');
  const [typeFilter, setTypeFilter] = useState('all');
  const [timeFilter, setTimeFilter] = useState('all');
  
  // Helper functions to get display labels
  const getStatusLabel = (value: string) => {
    const labels: Record<string, string> = {
      all: t('messageHistory.allStatus'),
      completed: t('messageHistory.completed'),
      pending: t('messageHistory.pending'),
      failed: t('messageHistory.failed')
    };
    return labels[value] || value;
  };
  
  const getTypeLabel = (value: string) => {
    const labels: Record<string, string> = {
      all: t('messageHistory.allTypes'),
      analysis: t('messageHistory.analysis'),
      report: t('messageHistory.reports'),
      query: t('messageHistory.query')
    };
    return labels[value] || value;
  };
  
  const getTimeLabel = (value: string) => {
    const labels: Record<string, string> = {
      all: t('messageHistory.allTime'),
      today: t('messageHistory.today'),
      week: t('messageHistory.last7Days'),
      month: t('messageHistory.lastMonth'),
      quarter: t('messageHistory.last3Months')
    };
    return labels[value] || value;
  };
  const [historyMessages, setHistoryMessages] = useState<HistoryMessage[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [deleteModalOpen, setDeleteModalOpen] = useState(false);
  const [viewModalOpen, setViewModalOpen] = useState(false);
  const [selectedMessage, setSelectedMessage] = useState<HistoryMessage | null>(null);
  const [isDeleting, setIsDeleting] = useState(false);
  const [isRegenerating, setIsRegenerating] = useState<string | null>(null);
  const [currentPage, setCurrentPage] = useState(0);
  const [pageSize, setPageSize] = useState(5);

  useEffect(() => {
    fetchQueryHistory();
  }, []);

  const fetchQueryHistory = async () => {
    try {
      const response = await api.get('/queries');
      setHistoryMessages(response.data.queries || []);
    } catch (error) {
      console.error('Failed to fetch query history:', error);
      setError('Failed to load query history');
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async () => {
    if (!selectedMessage) return;
    
    setIsDeleting(true);
    try {
      await api.delete(`/queries/${selectedMessage.id}`);
      setDeleteModalOpen(false);
      setSelectedMessage(null);
      await fetchQueryHistory();
    } catch (error) {
      console.error('Failed to delete query:', error);
      alert('Failed to delete query. Please try again.');
    } finally {
      setIsDeleting(false);
    }
  };

  const openDeleteModal = (message: HistoryMessage) => {
    setSelectedMessage(message);
    setDeleteModalOpen(true);
  };

  const openViewModal = async (message: HistoryMessage) => {
    try {
      const response = await api.get(`/queries/${message.id}`);
      setSelectedMessage(response.data);
      setViewModalOpen(true);
    } catch (error) {
      console.error('Failed to fetch query details:', error);
    }
  };

  const handleRegenerate = async (message: HistoryMessage) => {
    try {
      // Fetch the full query details including conversation history
      const response = await api.get(`/queries/${message.id}`);
      const queryDetails = response.data;
      
      // Build conversation history from the query
      const conversationHistory: ConversationMessage[] = [
        {
          id: '1',
          type: 'user',
          content: message.question,
          timestamp: new Date(message.created_at),
          status: 'sent'
        }
      ];
      
      // Add the assistant's response based on status
      if (message.status === 'completed') {
        conversationHistory.push({
          id: '2',
          type: 'assistant',
          content: formatQueryResponseForChat(queryDetails),
          timestamp: queryDetails.completed_at ? new Date(queryDetails.completed_at) : new Date(message.created_at),
          status: 'completed',
          queryId: message.id,
          queryResponse: queryDetails
        });
      } else if (message.status === 'failed') {
        conversationHistory.push({
          id: '2',
          type: 'assistant',
          content: formatQueryResponseForChat(queryDetails),
          timestamp: new Date(message.created_at),
          status: 'failed',
          queryId: message.id,
          queryResponse: queryDetails
        });
      } else if (message.status === 'pending') {
        conversationHistory.push({
          id: '2',
          type: 'assistant',
          content: `I'm still working on analyzing your request. Let me continue processing this query for you...`,
          timestamp: new Date(message.created_at),
          status: 'processing',
          queryId: message.id,
          queryResponse: queryDetails
        });
      }
      
      // Store the complete conversation context
      sessionStorage.setItem('continueConversation', JSON.stringify({
        queryId: message.id,
        messages: conversationHistory,
        queryDetails: queryDetails
      }));
      
      // Navigate to AI Assistant page
      navigate('/assistant');
    } catch (error) {
      console.error('Failed to load conversation history:', error);
      // Fallback to basic regenerate
      sessionStorage.setItem('regenerateQuery', JSON.stringify({
        id: message.id,
        question: message.question,
        status: message.status,
        previousSql: message.generated_sql,
        errorMessage: message.error_message
      }));
      navigate('/assistant');
    }
  };

  const formatQueryResponseForChat = (queryResponse: { status: string; row_count?: number; error_message?: string; question?: string }): string => {
    const { status, row_count, error_message, question } = queryResponse;
    
    if (status === 'failed') {
      return `I apologize, but I ran into some trouble analyzing your data. 😔\n\nThe issue seems to be: ${error_message || 'Unknown error'}\n\nLet me try a different approach, or you can rephrase your question to help me understand better. I'm here to help! 💪`;
    }
    
    if (status === 'completed') {
      // Generate human-friendly responses based on the question context
      const questionLower = (question || '').toLowerCase();
      const rowText = row_count === 1 ? 'record' : 'records';
      
      if (questionLower.includes('sales') || questionLower.includes('revenue')) {
        return `Fantastic! 📊 I've successfully analyzed your sales data and found some interesting insights!\n\nI discovered ${row_count || 0} ${rowText} that match your criteria. The data shows valuable patterns in your sales performance that could help drive your business decisions.\n\n🚀 Ready to dive deeper? I can help you create interactive dashboards, identify trends, or explore specific metrics that matter most to your business!`;
      } else if (questionLower.includes('customer') || questionLower.includes('client')) {
        return `Excellent! 👥 I've completed the customer data analysis successfully!\n\nFound ${row_count || 0} customer ${rowText} with valuable insights about your customer base. This data reveals important patterns in customer behavior, preferences, and engagement that can help you build stronger relationships.\n\n💡 Want to explore further? I can help you segment customers, analyze their journey, or create personalized strategies based on these insights!`;
      } else if (questionLower.includes('product') || questionLower.includes('inventory')) {
        return `Perfect! 📦 Your product analysis is complete and the results are impressive!\n\nI analyzed ${row_count || 0} product ${rowText} and uncovered key insights about your inventory performance, popular items, and market trends. This information can help optimize your product strategy and inventory management.\n\n🎯 Let's take this further! I can help you identify top performers, seasonal trends, or create product recommendations based on this data.`;
      } else {
        return `Amazing! ✅ I've successfully processed your request and the analysis is complete!\n\nI found ${row_count || 0} relevant ${rowText} that provide valuable insights into your data. The analysis reveals important patterns and trends that can support your business decisions.\n\n🔍 Ready for more insights? I can help you visualize this data, explore specific aspects, or answer follow-up questions to get even deeper insights!`;
      }
    }
    
    return `Processing your question...`;
  };

  const filteredMessages = historyMessages.filter(message => {
    const matchesSearch = message.question.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesStatus = selectedFilter === 'all' || message.status === selectedFilter;
    // Since all messages in history are queries, only show them when "all" or "query" is selected
    const matchesType = typeFilter === 'all' || typeFilter === 'query';
    
    // Time filtering
    let matchesTime = true;
    if (timeFilter !== 'all') {
      const messageDate = new Date(message.created_at);
      const now = new Date();
      
      switch (timeFilter) {
        case 'today':
          const today = new Date();
          today.setHours(0, 0, 0, 0);
          matchesTime = messageDate >= today;
          break;
        case 'week':
          const weekAgo = new Date();
          weekAgo.setDate(now.getDate() - 7);
          matchesTime = messageDate >= weekAgo;
          break;
        case 'month':
          const monthAgo = new Date();
          monthAgo.setMonth(now.getMonth() - 1);
          matchesTime = messageDate >= monthAgo;
          break;
        case 'quarter':
          const quarterAgo = new Date();
          quarterAgo.setMonth(now.getMonth() - 3);
          matchesTime = messageDate >= quarterAgo;
          break;
      }
    }
    
    return matchesSearch && matchesStatus && matchesType && matchesTime;
  });
  
  // Pagination
  const totalMessages = filteredMessages.length;
  const totalPages = Math.ceil(totalMessages / pageSize);
  const paginatedMessages = filteredMessages.slice(
    currentPage * pageSize,
    (currentPage + 1) * pageSize
  );
  
  // Reset to first page when search or filter changes
  useEffect(() => {
    setCurrentPage(0);
  }, [searchTerm, selectedFilter, typeFilter, timeFilter, pageSize]);

  const getTypeIcon = (type: string) => {
    switch (type) {
      case 'analysis':
        return <BarChart3 className="w-4 h-4" />;
      case 'report':
        return <FileText className="w-4 h-4" />;
      default:
        return <MessageSquare className="w-4 h-4" />;
    }
  };

  const getTypeColor = (type: string) => {
    switch (type) {
      case 'analysis':
        return 'text-blue-600 bg-blue-100';
      case 'report':
        return 'text-green-600 bg-green-100';
      default:
        return 'text-purple-600 bg-purple-100';
    }
  };

  return (
    <>
      <style>
        {resolvedTheme !== 'cosmic' && `
          .message-card-dark {
            background-color: #111827 !important;
            border-color: #374151 !important;
            color: #f3f4f6 !important;
          }
          .message-card-dark * {
            color: #f3f4f6 !important;
          }
          .search-filter-dark {
            background-color: #111827 !important;
            border-color: #374151 !important;
            color: #f3f4f6 !important;
          }
          .search-filter-dark * {
            color: #f3f4f6 !important;
          }
          .pagination-dark {
            background-color: #111827 !important;
            border-top-color: #1f2937 !important;
            color: #f3f4f6 !important;
          }
          .pagination-dark * {
            color: #f3f4f6 !important;
          }
          /* Force all message cards to be dark */
          .message-history-card {
            background-color: #111827 !important;
            border-color: #374151 !important;
            color: #f3f4f6 !important;
          }
          .message-history-card * {
            color: #f3f4f6 !important;
          }
          /* Target by data attribute */
          [data-theme="dark"] {
            background-color: #111827 !important;
            border-color: #374151 !important;
            color: #f3f4f6 !important;
          }
          [data-theme="dark"] * {
            color: #f3f4f6 !important;
          }
        `}
      </style>
      <div className={`flex-1 flex flex-col h-screen ${
        resolvedTheme === 'cosmic'
          ? 'bg-gradient-to-br from-black via-purple-900/20 to-cyan-900/20 relative overflow-hidden'
          : resolvedTheme === 'dark'
          ? 'bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900'
          : 'bg-gradient-to-br from-slate-50 to-blue-50'
      }`}>
      {/* Cosmic Background Effects */}
      {resolvedTheme === 'cosmic' && (
        <>
          <div className="absolute inset-0 bg-gradient-to-r from-purple-500/5 via-transparent to-cyan-500/5 animate-pulse"></div>
          <div className="absolute top-0 left-1/4 w-96 h-96 bg-purple-500/10 rounded-full blur-3xl animate-float"></div>
          <div className="absolute bottom-0 right-1/4 w-96 h-96 bg-cyan-500/10 rounded-full blur-3xl animate-float" style={{animationDelay: '2s'}}></div>
          <div className="absolute top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2 w-64 h-64 bg-indigo-500/5 rounded-full blur-2xl animate-pulse" style={{animationDelay: '4s'}}></div>
        </>
      )}
      {/* Fixed Header - removed overflow-hidden to allow dropdowns to overflow */}
      <div className="px-8 pt-8 pb-4 relative z-10">
        <div className="mb-6">
          <h1 className={`text-3xl font-bold mb-2 ${
            resolvedTheme === 'cosmic'
              ? 'text-cyan-200 cosmic-text-glow'
              : resolvedTheme === 'dark'
              ? 'text-gray-100'
              : 'text-gray-900'
          }`}>{t('messageHistory.title')}</h1>
          <p className={`${
            resolvedTheme === 'cosmic'
              ? 'text-cyan-300'
              : resolvedTheme === 'dark'
              ? 'text-gray-300'
              : 'text-gray-600'
          }`}>{t('messageHistory.subtitle')}</p>
        </div>

        {/* Search and Filter - Fixed at top with higher z-index */}
        <div 
          className={`backdrop-blur-sm rounded-xl p-6 shadow-lg relative z-50 ${
            resolvedTheme === 'cosmic'
              ? 'bg-black/30 border-cyan-500/30 cosmic-glow'
              : 'shadow-2xl search-filter-dark'
          }`}
          data-theme={resolvedTheme}
          style={{
            backgroundColor: resolvedTheme !== 'cosmic' ? '#111827' : undefined,
            borderColor: resolvedTheme !== 'cosmic' ? '#374151' : undefined,
            color: resolvedTheme !== 'cosmic' ? '#f3f4f6' : undefined
          }}
        >
          <div className="flex flex-col lg:flex-row gap-4">
            <div className="flex-1 relative">
              <Search className={`absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-400'
                  : resolvedTheme === 'dark'
                  ? 'text-gray-400'
                  : 'text-gray-400'
              }`} />
              <input
                type="text"
                placeholder={t('messageHistory.searchPlaceholder')}
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className={`w-full pl-10 pr-4 py-3 rounded-lg focus:outline-none focus:ring-2 ${
                  resolvedTheme === 'cosmic'
                    ? 'cosmic-input border-cyan-500/30 focus:ring-cyan-500'
                    : resolvedTheme === 'dark'
                    ? 'bg-gray-800 border-gray-600 text-gray-200 focus:border-purple-500 focus:ring-purple-500'
                    : 'border border-gray-300 focus:border-blue-500 focus:ring-blue-200'
                }`}
              />
            </div>
            
            {/* Filter Dropdowns */}
            <div className="flex flex-wrap gap-3">
              {/* Status Filter */}
              <Select value={selectedFilter} onValueChange={setSelectedFilter}>
                <SelectTrigger className={`w-[180px] ${
                  resolvedTheme === 'cosmic' ? 'cosmic-input' : ''
                }`}>
                  <div className="flex items-center gap-2">
                    <Filter className={`w-4 h-4 ${
                      resolvedTheme === 'cosmic'
                        ? 'text-cyan-400'
                        : resolvedTheme === 'dark'
                        ? 'text-purple-400'
                        : 'text-purple-500'
                    }`} />
                    <span className={`${
                      resolvedTheme === 'cosmic'
                        ? 'text-cyan-200'
                        : resolvedTheme === 'dark'
                        ? 'text-gray-200'
                        : 'text-gray-700'
                    }`}>{getStatusLabel(selectedFilter)}</span>
                  </div>
                </SelectTrigger>
                <SelectContent className={`${
                  resolvedTheme === 'cosmic'
                    ? 'bg-gray-800 border-cyan-500/30'
                    : resolvedTheme === 'dark'
                    ? 'bg-gray-800 border-gray-600'
                    : 'bg-white border-gray-200'
                }`}>
                  <SelectItem value="all">
                    <div className="flex items-center gap-2">
                      <Activity className="w-4 h-4" />
                      {t('messageHistory.allStatus')}
                    </div>
                  </SelectItem>
                  <SelectItem value="completed">
                    <div className="flex items-center gap-2">
                      <CheckCircle className="w-4 h-4 text-green-500" />
                      {t('messageHistory.completed')}
                    </div>
                  </SelectItem>
                  <SelectItem value="pending">
                    <div className="flex items-center gap-2">
                      <Clock className="w-4 h-4 text-amber-500" />
                      {t('messageHistory.pending')}
                    </div>
                  </SelectItem>
                  <SelectItem value="failed">
                    <div className="flex items-center gap-2">
                      <XCircle className="w-4 h-4 text-red-500" />
                      {t('messageHistory.failed')}
                    </div>
                  </SelectItem>
                </SelectContent>
              </Select>

              {/* Type Filter */}
              <Select value={typeFilter} onValueChange={setTypeFilter}>
                <SelectTrigger className={`w-[180px] ${
                  resolvedTheme === 'cosmic' ? 'cosmic-input' : ''
                }`}>
                  <div className="flex items-center gap-2">
                    <BarChart3 className={`w-4 h-4 ${
                      resolvedTheme === 'cosmic'
                        ? 'text-cyan-400'
                        : resolvedTheme === 'dark'
                        ? 'text-blue-400'
                        : 'text-blue-500'
                    }`} />
                    <span className={`${
                      resolvedTheme === 'cosmic'
                        ? 'text-cyan-200'
                        : resolvedTheme === 'dark'
                        ? 'text-gray-200'
                        : 'text-gray-700'
                    }`}>{getTypeLabel(typeFilter)}</span>
                  </div>
                </SelectTrigger>
                <SelectContent className={`${
                  resolvedTheme === 'cosmic'
                    ? 'bg-gray-800 border-cyan-500/30'
                    : resolvedTheme === 'dark'
                    ? 'bg-gray-800 border-gray-600'
                    : 'bg-white border-gray-200'
                }`}>
                  <SelectItem value="all">{t('messageHistory.allTypes')}</SelectItem>
                  <SelectItem value="analysis">
                    <div className="flex items-center gap-2">
                      <BarChart3 className="w-4 h-4 text-purple-500" />
                      {t('messageHistory.analysis')}
                    </div>
                  </SelectItem>
                  <SelectItem value="report">
                    <div className="flex items-center gap-2">
                      <FileText className="w-4 h-4 text-blue-500" />
                      {t('messageHistory.reports')}
                    </div>
                  </SelectItem>
                  <SelectItem value="query">
                    <div className="flex items-center gap-2">
                      <Database className="w-4 h-4 text-indigo-500" />
                      {t('messageHistory.queries')}
                    </div>
                  </SelectItem>
                </SelectContent>
              </Select>

              {/* Time Filter */}
              <Select value={timeFilter} onValueChange={setTimeFilter}>
                <SelectTrigger className={`w-[180px] ${
                  resolvedTheme === 'cosmic' ? 'cosmic-input' : ''
                }`}>
                  <div className="flex items-center gap-2">
                    <Calendar className={`w-4 h-4 ${
                      resolvedTheme === 'cosmic'
                        ? 'text-cyan-400'
                        : resolvedTheme === 'dark'
                        ? 'text-pink-400'
                        : 'text-pink-500'
                    }`} />
                    <span className={`${
                      resolvedTheme === 'cosmic'
                        ? 'text-cyan-200'
                        : resolvedTheme === 'dark'
                        ? 'text-gray-200'
                        : 'text-gray-700'
                    }`}>{getTimeLabel(timeFilter)}</span>
                  </div>
                </SelectTrigger>
                <SelectContent className={`${
                  resolvedTheme === 'cosmic'
                    ? 'bg-gray-800 border-cyan-500/30'
                    : resolvedTheme === 'dark'
                    ? 'bg-gray-800 border-gray-600'
                    : 'bg-white border-gray-200'
                }`}>
                  <SelectItem value="all">{t('messageHistory.allTime')}</SelectItem>
                  <SelectItem value="today">{t('messageHistory.today')}</SelectItem>
                  <SelectItem value="week">{t('messageHistory.last7Days')}</SelectItem>
                  <SelectItem value="month">{t('messageHistory.lastMonth')}</SelectItem>
                  <SelectItem value="quarter">{t('messageHistory.last3Months')}</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>
        </div>
      </div>

      {/* Scrollable Message List */}
      <div className="flex-1 overflow-y-auto px-8 pb-4 relative z-10">
        <div className="space-y-4">
        {paginatedMessages.map((message) => (
          <div 
            key={message.id} 
            className={`backdrop-blur-sm rounded-xl p-6 shadow-lg hover:shadow-xl transition-all duration-300 ${
              resolvedTheme === 'cosmic'
                ? 'bg-black/30 border-cyan-500/30 cosmic-glow hover:bg-black/40'
                : 'border-gray-700 hover:bg-gray-800 message-card-dark message-history-card'
            }`}
            data-theme={resolvedTheme}
            style={{
              backgroundColor: resolvedTheme !== 'cosmic' ? '#111827' : undefined,
              borderColor: resolvedTheme !== 'cosmic' ? '#374151' : undefined,
              color: resolvedTheme !== 'cosmic' ? '#f3f4f6' : undefined
            }}
          >
            <div className="flex items-start justify-between mb-4">
              <div className="flex items-center space-x-3">
                <div className={`w-8 h-8 rounded-lg flex items-center justify-center ${
                  resolvedTheme === 'cosmic'
                    ? 'bg-gradient-to-r from-purple-500 to-violet-600 cosmic-glow'
                    : resolvedTheme === 'dark'
                    ? 'bg-gradient-to-r from-gray-800 to-gray-700 shadow-lg'
                    : 'bg-purple-100 text-purple-600'
                }`}>
                  {getTypeIcon('query')}
                </div>
                <div>
                  <span className={`px-2 py-1 rounded-full text-xs font-medium ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-200 bg-cyan-900/30 border border-cyan-500/30'
                      : resolvedTheme === 'dark'
                      ? 'text-purple-200 bg-purple-900/30 border border-purple-500/30'
                      : 'text-purple-600 bg-purple-100'
                  }`}>
                    {t('messageHistory.query')}
                  </span>
                </div>
              </div>
              <div className="flex items-center space-x-4 text-sm">
                <div className={`flex items-center space-x-1 px-2 py-1 rounded-full ${
                  message.status === 'completed'
                    ? resolvedTheme === 'cosmic'
                      ? 'text-green-200 bg-green-900/30 border border-green-500/30'
                      : resolvedTheme === 'dark'
                      ? 'text-green-200 bg-green-900/30 border border-green-500/30'
                      : 'text-green-600 bg-green-100'
                    : message.status === 'failed'
                    ? resolvedTheme === 'cosmic'
                      ? 'text-red-200 bg-red-900/30 border border-red-500/30'
                      : resolvedTheme === 'dark'
                      ? 'text-red-200 bg-red-900/30 border border-red-500/30'
                      : 'text-red-600 bg-red-100'
                    : resolvedTheme === 'cosmic'
                    ? 'text-yellow-200 bg-yellow-900/30 border border-yellow-500/30'
                    : resolvedTheme === 'dark'
                    ? 'text-yellow-200 bg-yellow-900/30 border border-yellow-500/30'
                    : 'text-yellow-600 bg-yellow-100'
                }`}>
                  {message.status === 'completed' ? (
                    <CheckCircle className="w-4 h-4" />
                  ) : message.status === 'failed' ? (
                    <XCircle className="w-4 h-4" />
                  ) : (
                    <Clock className="w-4 h-4" />
                  )}
                  <span className="capitalize">{message.status}</span>
                </div>
                <div className={`flex items-center space-x-1 ${
                  resolvedTheme === 'cosmic'
                    ? 'text-cyan-300'
                    : resolvedTheme === 'dark'
                    ? 'text-gray-400'
                    : 'text-gray-500'
                }`}>
                  <Clock className="w-4 h-4" />
                  <span>{new Date(message.created_at).toLocaleDateString()}</span>
                </div>
              </div>
            </div>
            
            <h3 
              className={`text-lg font-semibold mb-2 ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-100'
                  : resolvedTheme === 'dark'
                  ? 'text-gray-100'
                  : 'text-gray-900'
              }`}
              style={{
                color: resolvedTheme === 'dark' ? '#f3f4f6' : undefined
              }}
            >{message.question}</h3>
            <p 
              className={`mb-4 ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-300'
                  : resolvedTheme === 'dark'
                  ? 'text-gray-300'
                  : 'text-gray-600'
              }`}
              style={{
                color: resolvedTheme === 'dark' ? '#d1d5db' : undefined
              }}
            >{t('messageHistory.status')}: {message.status}</p>
            
            <div className={`flex items-center justify-between pt-4 ${
              resolvedTheme === 'cosmic'
                ? 'border-t border-cyan-500/30'
                : resolvedTheme === 'dark'
                ? 'border-t border-gray-600'
                : 'border-t border-gray-200'
            }`}>
              <span className={`text-sm ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-300'
                  : resolvedTheme === 'dark'
                  ? 'text-gray-400'
                  : 'text-gray-500'
              }`}>
                {new Date(message.created_at).toLocaleString()}
              </span>
              <div className="flex space-x-2">
                <button 
                  onClick={() => openViewModal(message)}
                  className={`px-4 py-2 text-sm rounded-lg transition-all duration-200 flex items-center space-x-1 border ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-300 border-cyan-500/30 hover:bg-cyan-900/30 hover:text-cyan-200 cosmic-glow'
                      : resolvedTheme === 'dark'
                      ? 'text-blue-400 border-blue-500/30 hover:bg-blue-900/30 hover:text-blue-300 bg-gray-800/50'
                      : 'text-blue-600 border-blue-200 hover:bg-blue-50 bg-white'
                  }`}
                >
                  <Eye className="w-4 h-4" />
                  <span>{t('messageHistory.viewDetails')}</span>
                </button>
                <button 
                  onClick={() => handleRegenerate(message)}
                  className={`px-4 py-2 text-sm rounded-lg transition-all duration-200 flex items-center space-x-1 group border ${
                    resolvedTheme === 'cosmic'
                      ? 'text-purple-300 border-purple-500/30 hover:bg-purple-900/30 hover:text-purple-200 cosmic-glow'
                      : resolvedTheme === 'dark'
                      ? 'text-purple-400 border-purple-500/30 hover:bg-purple-900/30 hover:text-purple-300 bg-gray-800/50'
                      : 'text-purple-600 border-purple-200 hover:bg-purple-50 bg-white'
                  }`}
                  title={message.status === 'failed' ? t('messageHistory.fixRetryTooltip') : t('messageHistory.continueTooltip')}
                >
                  {message.status === 'failed' ? (
                    <>
                      <RefreshCw className="w-4 h-4 group-hover:animate-spin" />
                      <span>{t('messageHistory.fixRetry')}</span>
                    </>
                  ) : (
                    <>
                      <ArrowRight className="w-4 h-4 group-hover:translate-x-0.5 transition-transform" />
                      <span>{t('messageHistory.continue')}</span>
                    </>
                  )}
                </button>
                <button 
                  onClick={() => openDeleteModal(message)}
                  className={`px-4 py-2 text-sm rounded-lg transition-all duration-200 flex items-center space-x-1 border ${
                    resolvedTheme === 'cosmic'
                      ? 'text-red-400 border-red-500/30 hover:bg-red-900/30 hover:text-red-300 cosmic-glow'
                      : resolvedTheme === 'dark'
                      ? 'text-red-400 border-red-500/30 hover:bg-red-900/30 hover:text-red-300 bg-gray-800/50'
                      : 'text-red-600 border-red-200 hover:bg-red-50 bg-white'
                  }`}
                >
                  <Trash2 className="w-4 h-4" />
                  <span>{t('messageHistory.delete')}</span>
                </button>
              </div>
            </div>
          </div>
        ))}
        </div>

        {paginatedMessages.length === 0 && !loading && (
          <div className="text-center py-12">
            <MessageSquare className={`w-12 h-12 mx-auto mb-4 ${
              resolvedTheme === 'cosmic'
                ? 'text-cyan-300'
                : resolvedTheme === 'dark'
                ? 'text-gray-400'
                : 'text-gray-400'
            }`} />
            <h3 className={`text-xl font-semibold mb-2 ${
              resolvedTheme === 'cosmic'
                ? 'text-cyan-200'
                : resolvedTheme === 'dark'
                ? 'text-gray-300'
                : 'text-gray-600'
            }`}>{t('messageHistory.noMessagesFound')}</h3>
            <p className={`${
              resolvedTheme === 'cosmic'
                ? 'text-cyan-300'
                : resolvedTheme === 'dark'
                ? 'text-gray-400'
                : 'text-gray-500'
            }`}>{t('messageHistory.adjustFilters')}</p>
          </div>
        )}
      </div>

      {/* Fixed Pagination Controls at Bottom */}
      {totalMessages > pageSize && (
        <div 
          className={`px-8 py-4 backdrop-blur-sm shadow-lg relative z-10 ${
            resolvedTheme === 'cosmic'
              ? 'bg-black/30 border-t border-cyan-500/30 cosmic-glow'
              : 'shadow-2xl pagination-dark'
          }`}
          data-theme={resolvedTheme}
          style={{
            backgroundColor: resolvedTheme !== 'cosmic' ? '#111827' : undefined,
            borderTopColor: resolvedTheme !== 'cosmic' ? '#1f2937' : undefined,
            color: resolvedTheme !== 'cosmic' ? '#f3f4f6' : undefined
          }}
        >
          <div className="flex items-center justify-between">
            <p className={`text-sm font-medium ${
              resolvedTheme === 'cosmic'
                ? 'text-cyan-100'
                : resolvedTheme === 'dark'
                ? 'text-gray-100'
                : 'text-gray-600'
            }`}>
              {t('messageHistory.showing')} <span className={`font-bold ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-300'
                  : resolvedTheme === 'dark'
                  ? 'text-purple-300'
                  : 'text-purple-600'
              }`}>{currentPage * pageSize + 1}</span> {t('messageHistory.to')}{' '}
              <span className={`font-bold ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-300'
                  : resolvedTheme === 'dark'
                  ? 'text-purple-300'
                  : 'text-purple-600'
              }`}>{Math.min((currentPage + 1) * pageSize, totalMessages)}</span> {t('messageHistory.of')}{' '}
              <span className={`font-bold ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-300'
                  : resolvedTheme === 'dark'
                  ? 'text-purple-300'
                  : 'text-purple-600'
              }`}>{totalMessages}</span> {t('messageHistory.queries')}
            </p>
            
            <div className="flex items-center gap-2">
              <button
                onClick={() => setCurrentPage(0)}
                disabled={currentPage === 0}
                className={`px-3 py-2 text-sm rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed ${
                  resolvedTheme === 'cosmic'
                    ? 'cosmic-button cosmic-button-glow border-cyan-500/30 text-cyan-300 hover:bg-cyan-900/30'
                    : resolvedTheme === 'dark'
                    ? 'border-gray-700 text-gray-200 hover:bg-gray-800 bg-gray-900/50'
                    : 'bg-white hover:bg-purple-50 border border-gray-300'
                }`}
              >
                {t('messageHistory.first')}
              </button>
              
              <button
                onClick={() => setCurrentPage(Math.max(0, currentPage - 1))}
                disabled={currentPage === 0}
                className={`px-3 py-2 text-sm rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed ${
                  resolvedTheme === 'cosmic'
                    ? 'cosmic-button cosmic-button-glow border-cyan-500/30 text-cyan-300 hover:bg-cyan-900/30'
                    : resolvedTheme === 'dark'
                    ? 'border-gray-700 text-gray-200 hover:bg-gray-800 bg-gray-900/50'
                    : 'bg-white hover:bg-purple-50 border border-gray-300'
                }`}
              >
                {t('messageHistory.previous')}
              </button>
              
              {/* Page Numbers */}
              <div className="flex items-center gap-1">
                {(() => {
                  const pages = [];
                  const showPages = 5; // Show up to 5 page buttons
                  let startPage = Math.max(0, currentPage - Math.floor(showPages / 2));
                  let endPage = Math.min(totalPages - 1, startPage + showPages - 1);
                  
                  // Adjust start if we're near the end
                  if (endPage - startPage < showPages - 1) {
                    startPage = Math.max(0, endPage - showPages + 1);
                  }
                  
                  // Add first page if not visible
                  if (startPage > 0) {
                    pages.push(
                      <button
                        key={0}
                        onClick={() => setCurrentPage(0)}
                        className={`min-w-[40px] px-3 py-2 text-sm border rounded-lg transition-colors ${
                          resolvedTheme === 'cosmic'
                            ? 'cosmic-button cosmic-button-glow border-cyan-500/30 text-cyan-300 hover:bg-cyan-900/30'
                            : resolvedTheme === 'dark'
                            ? 'border-gray-700 text-gray-200 hover:bg-gray-800 bg-gray-900/50'
                            : 'bg-white hover:bg-purple-50 border-gray-300'
                        }`}
                      >
                        1
                      </button>
                    );
                    if (startPage > 1) {
                      pages.push(<span key="dots-1" className={`px-2 ${
                        resolvedTheme === 'cosmic'
                          ? 'text-cyan-400'
                          : resolvedTheme === 'dark'
                          ? 'text-gray-400'
                          : 'text-gray-400'
                      }`}>...</span>);
                    }
                  }
                  
                  // Add visible page numbers
                  for (let i = startPage; i <= endPage; i++) {
                    pages.push(
                      <button
                        key={i}
                        onClick={() => setCurrentPage(i)}
                        className={`min-w-[40px] px-3 py-2 text-sm border rounded-lg transition-colors ${
                          currentPage === i
                            ? resolvedTheme === 'cosmic'
                              ? 'bg-cyan-600 hover:bg-cyan-700 text-white border-cyan-600'
                              : resolvedTheme === 'dark'
                              ? 'bg-gray-800 text-white border-gray-600'
                              : 'bg-purple-600 hover:bg-purple-700 text-white border-purple-600'
                            : resolvedTheme === 'cosmic'
                            ? 'cosmic-button cosmic-button-glow border-cyan-500/30 text-cyan-300 hover:bg-cyan-900/30'
                            : resolvedTheme === 'dark'
                            ? 'border-gray-700 text-gray-200 hover:bg-gray-800 bg-gray-900/50'
                            : 'bg-white hover:bg-purple-50 border-gray-300'
                        }`}
                      >
                        {i + 1}
                      </button>
                    );
                  }
                  
                  // Add last page if not visible
                  if (endPage < totalPages - 1) {
                    if (endPage < totalPages - 2) {
                      pages.push(<span key="dots-2" className={`px-2 ${
                        resolvedTheme === 'cosmic'
                          ? 'text-cyan-400'
                          : resolvedTheme === 'dark'
                          ? 'text-gray-400'
                          : 'text-gray-400'
                      }`}>...</span>);
                    }
                    pages.push(
                      <button
                        key={totalPages - 1}
                        onClick={() => setCurrentPage(totalPages - 1)}
                        className={`min-w-[40px] px-3 py-2 text-sm border rounded-lg transition-colors ${
                          resolvedTheme === 'cosmic'
                            ? 'cosmic-button cosmic-button-glow border-cyan-500/30 text-cyan-300 hover:bg-cyan-900/30'
                            : resolvedTheme === 'dark'
                            ? 'border-gray-700 text-gray-200 hover:bg-gray-800 bg-gray-900/50'
                            : 'bg-white hover:bg-purple-50 border-gray-300'
                        }`}
                      >
                        {totalPages}
                      </button>
                    );
                  }
                  
                  return pages;
                })()}
              </div>
              
              <button
                onClick={() => setCurrentPage(Math.min(totalPages - 1, currentPage + 1))}
                disabled={currentPage >= totalPages - 1}
                className={`px-3 py-2 text-sm rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed ${
                  resolvedTheme === 'cosmic'
                    ? 'cosmic-button cosmic-button-glow border-cyan-500/30 text-cyan-300 hover:bg-cyan-900/30'
                    : resolvedTheme === 'dark'
                    ? 'border-gray-700 text-gray-200 hover:bg-gray-800 bg-gray-900/50'
                    : 'bg-white hover:bg-purple-50 border border-gray-300'
                }`}
              >
                {t('messageHistory.next')}
              </button>
              
              <button
                onClick={() => setCurrentPage(totalPages - 1)}
                disabled={currentPage >= totalPages - 1}
                className={`px-3 py-2 text-sm rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed ${
                  resolvedTheme === 'cosmic'
                    ? 'cosmic-button cosmic-button-glow border-cyan-500/30 text-cyan-300 hover:bg-cyan-900/30'
                    : resolvedTheme === 'dark'
                    ? 'border-gray-700 text-gray-200 hover:bg-gray-800 bg-gray-900/50'
                    : 'bg-white hover:bg-purple-50 border border-gray-300'
                }`}
              >
                {t('messageHistory.last')}
              </button>
            </div>
          </div>
          
          {/* Page Size Selector and Jump to Page */}
          <div className={`flex items-center justify-between mt-4 pt-4 ${
            resolvedTheme === 'cosmic'
              ? 'border-t border-cyan-500/30'
              : resolvedTheme === 'dark'
              ? 'border-t border-gray-700'
              : 'border-t border-gray-200'
          }`}>
            <div className="flex items-center gap-2">
              <span className={`text-sm ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-200'
                  : resolvedTheme === 'dark'
                  ? 'text-gray-200'
                  : 'text-gray-600'
              }`}>{t('messageHistory.show')}:</span>
              <select
                value={pageSize}
                onChange={(e) => setPageSize(parseInt(e.target.value))}
                className={`px-3 py-2 text-sm rounded-lg focus:outline-none focus:ring-2 ${
                  resolvedTheme === 'cosmic'
                    ? 'bg-cyan-900/30 border border-cyan-500/30 text-cyan-200 focus:border-cyan-500 focus:ring-cyan-500'
                    : resolvedTheme === 'dark'
                    ? 'bg-gray-800 border border-gray-600 text-gray-200 focus:border-purple-500 focus:ring-purple-500'
                    : 'border border-gray-300 focus:border-purple-500 focus:ring-purple-200'
                }`}
              >
                <option value="5">5 {t('messageHistory.perPage')}</option>
                <option value="10">10 {t('messageHistory.perPage')}</option>
                <option value="20">20 {t('messageHistory.perPage')}</option>
                <option value="50">50 {t('messageHistory.perPage')}</option>
              </select>
            </div>
            
            <div className="flex items-center gap-2">
              <span className={`text-sm ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-200'
                  : resolvedTheme === 'dark'
                  ? 'text-gray-200'
                  : 'text-gray-600'
              }`}>{t('messageHistory.goToPage')}:</span>
              <input
                type="number"
                min="1"
                max={totalPages}
                value={currentPage + 1}
                onChange={(e) => {
                  const page = parseInt(e.target.value) - 1;
                  if (page >= 0 && page < totalPages) {
                    setCurrentPage(page);
                  }
                }}
                className={`w-16 px-2 py-2 text-sm rounded-lg focus:outline-none focus:ring-2 ${
                  resolvedTheme === 'cosmic'
                    ? 'bg-cyan-900/30 border border-cyan-500/30 text-cyan-200 focus:border-cyan-500 focus:ring-cyan-500'
                    : resolvedTheme === 'dark'
                    ? 'bg-gray-800 border border-gray-600 text-gray-200 focus:border-purple-500 focus:ring-purple-500'
                    : 'border border-gray-300 focus:border-purple-500 focus:ring-purple-200'
                }`}
              />
              <span className={`text-sm ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-200'
                  : resolvedTheme === 'dark'
                  ? 'text-gray-200'
                  : 'text-gray-600'
              }`}>of {totalPages}</span>
            </div>
          </div>
        </div>
      )}

      {/* Delete Confirmation Modal */}
      {deleteModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 animate-fadeIn">
          <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" onClick={() => setDeleteModalOpen(false)} />
          <div className={`relative backdrop-blur-xl rounded-2xl shadow-2xl max-w-md w-full transform transition-all animate-slideUp ${
            resolvedTheme === 'cosmic'
              ? 'bg-black/80 border border-cyan-500/30 cosmic-glow'
              : resolvedTheme === 'dark'
              ? 'bg-gray-900/95 border border-gray-700'
              : 'bg-white/95'
          }`}>
            <div className="relative overflow-hidden rounded-2xl">
              {/* Gradient Header */}
              <div className={`p-6 text-white ${
                resolvedTheme === 'cosmic'
                  ? 'bg-gradient-to-br from-red-500 via-red-600 to-pink-600 cosmic-glow'
                  : resolvedTheme === 'dark'
                  ? 'bg-gradient-to-br from-red-600 via-red-700 to-pink-700'
                  : 'bg-gradient-to-br from-red-500 via-red-600 to-pink-600'
              }`}>
                <div className="flex items-center justify-between mb-4">
                  <div className="flex items-center space-x-3">
                    <div className={`w-12 h-12 backdrop-blur-xl rounded-xl flex items-center justify-center ${
                      resolvedTheme === 'cosmic'
                        ? 'bg-white/20 cosmic-glow'
                        : resolvedTheme === 'dark'
                        ? 'bg-white/20'
                        : 'bg-white/20'
                    }`}>
                      <AlertTriangle className="w-6 h-6" />
                    </div>
                    <h3 className="text-xl font-bold">Delete Query</h3>
                  </div>
                  <button
                    onClick={() => setDeleteModalOpen(false)}
                    className={`w-8 h-8 rounded-lg flex items-center justify-center transition-colors ${
                      resolvedTheme === 'cosmic'
                        ? 'bg-white/20 hover:bg-white/30 cosmic-glow'
                        : resolvedTheme === 'dark'
                        ? 'bg-white/20 hover:bg-white/30'
                        : 'bg-white/20 hover:bg-white/30'
                    }`}
                  >
                    <X className="w-5 h-5" />
                  </button>
                </div>
                <p className="text-white/90 text-sm">This action cannot be undone</p>
              </div>

              {/* Content */}
              <div className="p-6">
                <div className="mb-6">
                  <p className={`mb-4 ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-200'
                      : resolvedTheme === 'dark'
                      ? 'text-gray-300'
                      : 'text-gray-700'
                  }`}>Are you sure you want to delete this query?</p>
                  {selectedMessage && (
                    <div className={`rounded-xl p-4 border ${
                      resolvedTheme === 'cosmic'
                        ? 'bg-cyan-900/30 border-cyan-500/30'
                        : resolvedTheme === 'dark'
                        ? 'bg-gray-800 border-gray-600'
                        : 'bg-gray-50 border-gray-200'
                    }`}>
                      <p className={`font-medium mb-2 ${
                        resolvedTheme === 'cosmic'
                          ? 'text-cyan-100'
                          : resolvedTheme === 'dark'
                          ? 'text-gray-100'
                          : 'text-gray-900'
                      }`}>{selectedMessage.question}</p>
                      <div className={`flex items-center space-x-4 text-sm ${
                        resolvedTheme === 'cosmic'
                          ? 'text-cyan-300'
                          : resolvedTheme === 'dark'
                          ? 'text-gray-400'
                          : 'text-gray-500'
                      }`}>
                        <span className="flex items-center space-x-1">
                          <Calendar className="w-4 h-4" />
                          <span>{new Date(selectedMessage.created_at).toLocaleDateString()}</span>
                        </span>
                        <span className="flex items-center space-x-1">
                          <Clock className="w-4 h-4" />
                          <span>{new Date(selectedMessage.created_at).toLocaleTimeString()}</span>
                        </span>
                      </div>
                    </div>
                  )}
                </div>

                {/* Actions */}
                <div className="flex space-x-3">
                  <button
                    onClick={() => setDeleteModalOpen(false)}
                    className={`flex-1 px-4 py-3 font-medium rounded-xl transition-all duration-200 ${
                      resolvedTheme === 'cosmic'
                        ? 'bg-cyan-900/30 hover:bg-cyan-800/30 text-cyan-200 border border-cyan-500/30 cosmic-glow'
                        : resolvedTheme === 'dark'
                        ? 'bg-gray-700 hover:bg-gray-600 text-gray-200 border border-gray-600'
                        : 'bg-gray-100 hover:bg-gray-200 text-gray-700'
                    }`}
                    disabled={isDeleting}
                  >
                    Cancel
                  </button>
                  <button
                    onClick={handleDelete}
                    disabled={isDeleting}
                    className={`flex-1 px-4 py-3 text-white font-medium rounded-xl transition-all duration-200 flex items-center justify-center space-x-2 disabled:opacity-50 disabled:cursor-not-allowed ${
                      resolvedTheme === 'cosmic'
                        ? 'bg-gradient-to-r from-red-500 to-pink-600 hover:from-red-600 hover:to-pink-700 cosmic-glow'
                        : resolvedTheme === 'dark'
                        ? 'bg-gradient-to-r from-red-600 to-pink-700 hover:from-red-700 hover:to-pink-800'
                        : 'bg-gradient-to-r from-red-500 to-pink-600 hover:from-red-600 hover:to-pink-700'
                    }`}
                  >
                    {isDeleting ? (
                      <>
                        <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                        <span>Deleting...</span>
                      </>
                    ) : (
                      <>
                        <Trash2 className="w-4 h-4" />
                        <span>Delete Query</span>
                      </>
                    )}
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* View Details Modal */}
      {viewModalOpen && selectedMessage && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 animate-fadeIn">
          <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" onClick={() => setViewModalOpen(false)} />
          <div className={`relative backdrop-blur-xl rounded-2xl shadow-2xl max-w-4xl w-full max-h-[90vh] overflow-hidden transform transition-all animate-slideUp ${
            resolvedTheme === 'cosmic'
              ? 'bg-black/80 border border-cyan-500/30 cosmic-glow'
              : resolvedTheme === 'dark'
              ? 'bg-gray-900/95 border border-gray-700'
              : 'bg-white/95'
          }`}>
            {/* Header */}
            <div className={`p-6 text-white ${
              resolvedTheme === 'cosmic'
                ? 'bg-gradient-to-br from-blue-500 via-blue-600 to-purple-600 cosmic-glow'
                : resolvedTheme === 'dark'
                ? 'bg-gradient-to-br from-blue-600 via-blue-700 to-purple-700'
                : 'bg-gradient-to-br from-blue-500 via-blue-600 to-purple-600'
            }`}>
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-3">
                  <div className={`w-12 h-12 backdrop-blur-xl rounded-xl flex items-center justify-center ${
                    resolvedTheme === 'cosmic'
                      ? 'bg-white/20 cosmic-glow'
                      : resolvedTheme === 'dark'
                      ? 'bg-white/20'
                      : 'bg-white/20'
                  }`}>
                    <Eye className="w-6 h-6" />
                  </div>
                  <div>
                    <h3 className="text-xl font-bold">Query Details</h3>
                    <p className="text-white/80 text-sm mt-1">Complete information about your query</p>
                  </div>
                </div>
                <button
                  onClick={() => setViewModalOpen(false)}
                  className="w-10 h-10 bg-white/20 hover:bg-white/30 rounded-xl flex items-center justify-center transition-colors"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>
            </div>

            {/* Content */}
            <div className="overflow-y-auto max-h-[calc(90vh-120px)]">
              <div className="p-6 space-y-6">
                {/* Query Question */}
                <div className="bg-gradient-to-r from-blue-50 to-purple-50 rounded-xl p-5 border border-blue-200">
                  <div className="flex items-center space-x-2 mb-3">
                    <MessageSquare className="w-5 h-5 text-blue-600" />
                    <h4 className="font-semibold text-gray-900">Query Question</h4>
                  </div>
                  <p className="text-gray-700 text-lg">{selectedMessage.question}</p>
                </div>

                {/* Status and Metrics */}
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <div className="bg-white rounded-xl p-4 border border-gray-200 shadow-sm">
                    <div className="flex items-center space-x-3">
                      <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${
                        selectedMessage.status === 'completed' 
                          ? 'bg-green-100 text-green-600' 
                          : selectedMessage.status === 'failed'
                          ? 'bg-red-100 text-red-600'
                          : 'bg-yellow-100 text-yellow-600'
                      }`}>
                        {selectedMessage.status === 'completed' ? (
                          <CheckCircle className="w-5 h-5" />
                        ) : selectedMessage.status === 'failed' ? (
                          <XCircle className="w-5 h-5" />
                        ) : (
                          <Clock className="w-5 h-5" />
                        )}
                      </div>
                      <div>
                        <p className="text-sm text-gray-500">Status</p>
                        <p className="font-semibold capitalize">{selectedMessage.status}</p>
                      </div>
                    </div>
                  </div>

                  {selectedMessage.row_count !== undefined && (
                    <div className="bg-white rounded-xl p-4 border border-gray-200 shadow-sm">
                      <div className="flex items-center space-x-3">
                        <div className="w-10 h-10 bg-purple-100 rounded-lg flex items-center justify-center">
                          <Database className="w-5 h-5 text-purple-600" />
                        </div>
                        <div>
                          <p className="text-sm text-gray-500">Rows Returned</p>
                          <p className="font-semibold">{selectedMessage.row_count.toLocaleString()}</p>
                        </div>
                      </div>
                    </div>
                  )}

                  {selectedMessage.execution_time_ms !== undefined && (
                    <div className="bg-white rounded-xl p-4 border border-gray-200 shadow-sm">
                      <div className="flex items-center space-x-3">
                        <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
                          <Zap className="w-5 h-5 text-blue-600" />
                        </div>
                        <div>
                          <p className="text-sm text-gray-500">Execution Time</p>
                          <p className="font-semibold">{selectedMessage.execution_time_ms}ms</p>
                        </div>
                      </div>
                    </div>
                  )}
                </div>

                {/* Generated SQL */}
                {selectedMessage.generated_sql && (
                  <div className="bg-gray-900 rounded-xl p-5 shadow-lg">
                    <div className="flex items-center justify-between mb-3">
                      <div className="flex items-center space-x-2">
                        <Code className="w-5 h-5 text-gray-400" />
                        <h4 className="font-semibold text-gray-200">Generated SQL</h4>
                      </div>
                      <button
                        onClick={() => navigator.clipboard.writeText(selectedMessage.generated_sql || '')}
                        className="px-3 py-1 bg-gray-800 hover:bg-gray-700 text-gray-300 text-sm rounded-lg transition-colors"
                      >
                        Copy
                      </button>
                    </div>
                    <pre className="text-gray-300 text-sm overflow-x-auto">
                      <code>{selectedMessage.generated_sql}</code>
                    </pre>
                  </div>
                )}

                {/* Error Message */}
                {selectedMessage.error_message && (
                  <div className="bg-red-50 border border-red-200 rounded-xl p-5">
                    <div className="flex items-center space-x-2 mb-3">
                      <AlertTriangle className="w-5 h-5 text-red-600" />
                      <h4 className="font-semibold text-red-900">Error Details</h4>
                    </div>
                    <p className="text-red-700">{selectedMessage.error_message}</p>
                  </div>
                )}

                {/* Timestamps */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="bg-gray-50 rounded-xl p-4">
                    <div className="flex items-center space-x-2 mb-2">
                      <Calendar className="w-4 h-4 text-gray-500" />
                      <p className="text-sm text-gray-500">Created At</p>
                    </div>
                    <p className="font-medium text-gray-900">
                      {new Date(selectedMessage.created_at).toLocaleString()}
                    </p>
                  </div>

                  {selectedMessage.completed_at && (
                    <div className="bg-gray-50 rounded-xl p-4">
                      <div className="flex items-center space-x-2 mb-2">
                        <CheckCircle className="w-4 h-4 text-gray-500" />
                        <p className="text-sm text-gray-500">Completed At</p>
                      </div>
                      <p className="font-medium text-gray-900">
                        {new Date(selectedMessage.completed_at).toLocaleString()}
                      </p>
                    </div>
                  )}
                </div>

                {/* Action Buttons */}
                <div className="border-t pt-6 flex justify-end space-x-3">
                  <button
                    onClick={() => setViewModalOpen(false)}
                    className="px-6 py-3 bg-gray-100 hover:bg-gray-200 text-gray-700 font-medium rounded-xl transition-all duration-200"
                  >
                    Close
                  </button>
                  <button
                    onClick={() => {
                      setViewModalOpen(false);
                      handleRegenerate(selectedMessage);
                    }}
                    className="px-6 py-3 bg-gradient-to-r from-purple-500 to-indigo-600 hover:from-purple-600 hover:to-indigo-700 text-white font-medium rounded-xl transition-all duration-200 flex items-center space-x-2 shadow-lg"
                  >
                    {selectedMessage.status === 'failed' ? (
                      <>
                        <RefreshCw className="w-5 h-5" />
                        <span>Fix & Retry in Chat</span>
                      </>
                    ) : (
                      <>
                        <ArrowRight className="w-5 h-5" />
                        <span>Continue in Chat</span>
                      </>
                    )}
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
    </>
  );
};

export default MessageHistory;