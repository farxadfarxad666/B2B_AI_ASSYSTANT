import React, { useState, useEffect, useRef } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { useLanguage } from '../contexts/LanguageContext';
import { useTheme } from '../contexts/ThemeContext';
import { queryService, QueryResponse } from '../services/query';
import DynamicInsightsDashboard from './DynamicInsightsDashboard';
import ChatDataPreview from './chat/ChatDataPreview';
import SchemaDiscoveryProgress from './SchemaDiscoveryProgress';
import { MiniChartRenderer } from './charts/MiniChartRenderer';
import { queryCache } from '../services/queryCache';
import { 
  PaperAirplaneIcon, 
  MicrophoneIcon, 
  DocumentTextIcon, 
  SparklesIcon,
  ClockIcon,
  CheckCircleIcon,
  ExclamationTriangleIcon,
  PresentationChartBarIcon
} from '@heroicons/react/24/outline';

interface Message {
  id: string;
  type: 'user' | 'assistant';
  content: string;
  timestamp: Date;
  status?: 'sending' | 'sent' | 'error' | 'processing' | 'completed' | 'failed' | 'pending' | 'discovering_schema';
  queryId?: string;
  queryResponse?: QueryResponse;
  queryResult?: unknown;
  showDataPreview?: boolean;
  cachedData?: unknown[];
  suggestions?: string[];
  isConversational?: boolean;
  visualizations?: any;  // Visualization data from backend
}

const AIAssistant: React.FC = () => {
  const { user } = useAuth();
  const { t } = useLanguage();
  const { resolvedTheme } = useTheme();
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [showDashboard, setShowDashboard] = useState(false);
  const [showSchemaDiscovery, setShowSchemaDiscovery] = useState(false);
  const [currentUserQuery, setCurrentUserQuery] = useState<string>('');
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  // Chat persistence functions
  const CHAT_STORAGE_KEY = `ai-chat-history-${user?.user_id || 'default'}`;
  const CHAT_DATA_STORAGE_KEY = `ai-chat-data-${user?.user_id || 'default'}`;
  
  const saveChatToStorage = (messages: Message[]) => {
    try {
      // Don't save if no messages or only welcome message
      if (messages.length <= 1) return;
      
      // Separate data storage for query results
      const dataStore: Record<string, any> = {};
      
      // Serialize messages and extract data
      const messagesToSave = messages.map(msg => {
        const cleanedMsg = { ...msg };
        
        // Store data separately if it exists
        if (msg.queryId && (msg.queryResult || msg.cachedData || msg.visualizations)) {
          dataStore[msg.queryId] = {
            queryResult: msg.queryResult,
            cachedData: msg.cachedData,
            visualizations: msg.visualizations,
            queryResponse: msg.queryResponse,
            showDataPreview: msg.showDataPreview
          };
          
          // Mark that data exists but store separately
          cleanedMsg.queryResult = msg.queryResult ? 'STORED_SEPARATELY' : undefined;
          cleanedMsg.cachedData = msg.cachedData ? 'STORED_SEPARATELY' : undefined;
          cleanedMsg.visualizations = msg.visualizations ? 'STORED_SEPARATELY' : undefined;
          cleanedMsg.queryResponse = msg.queryResponse ? 'STORED_SEPARATELY' : undefined;
        }
        
        return cleanedMsg;
      });
      
      // Save messages
      localStorage.setItem(CHAT_STORAGE_KEY, JSON.stringify(messagesToSave));
      
      // Save data separately with size check
      const dataString = JSON.stringify(dataStore);
      if (dataString.length < 5 * 1024 * 1024) { // 5MB limit
        localStorage.setItem(CHAT_DATA_STORAGE_KEY, dataString);
      } else {
        // If data is too large, only save the most recent queries
        const recentDataStore: Record<string, any> = {};
        const sortedMessages = [...messages].reverse();
        let currentSize = 0;
        
        for (const msg of sortedMessages) {
          if (msg.queryId && dataStore[msg.queryId]) {
            const entryString = JSON.stringify(dataStore[msg.queryId]);
            if (currentSize + entryString.length < 4 * 1024 * 1024) { // Keep under 4MB
              recentDataStore[msg.queryId] = dataStore[msg.queryId];
              currentSize += entryString.length;
            } else {
              break;
            }
          }
        }
        
        localStorage.setItem(CHAT_DATA_STORAGE_KEY, JSON.stringify(recentDataStore));
      }
    } catch (error) {
      console.error('Failed to save chat history:', error);
      // If storage is full, try to save just messages without data
      try {
        const minimalMessages = messages.map(msg => ({
          id: msg.id,
          type: msg.type,
          content: msg.content,
          timestamp: msg.timestamp,
          status: msg.status,
          queryId: msg.queryId,
          isConversational: msg.isConversational,
          suggestions: msg.suggestions
        }));
        localStorage.setItem(CHAT_STORAGE_KEY, JSON.stringify(minimalMessages));
      } catch (e) {
        console.error('Failed to save even minimal chat history:', e);
      }
    }
  };

  const loadChatFromStorage = (): Message[] => {
    try {
      const saved = localStorage.getItem(CHAT_STORAGE_KEY);
      const savedData = localStorage.getItem(CHAT_DATA_STORAGE_KEY);
      
      if (saved) {
        const parsedMessages = JSON.parse(saved);
        const parsedData = savedData ? JSON.parse(savedData) : {};
        
        // Convert timestamps back to Date objects and restore data
        return parsedMessages.map((msg: any) => {
          const restoredMsg: Message = {
            ...msg,
            timestamp: new Date(msg.timestamp)
          };
          
          // Restore data if it was stored separately
          if (msg.queryId && parsedData[msg.queryId]) {
            const storedData = parsedData[msg.queryId];
            restoredMsg.queryResult = storedData.queryResult;
            restoredMsg.cachedData = storedData.cachedData;
            restoredMsg.visualizations = storedData.visualizations;
            restoredMsg.queryResponse = storedData.queryResponse;
            restoredMsg.showDataPreview = storedData.showDataPreview;
          }
          
          return restoredMsg;
        });
      }
    } catch (error) {
      console.error('Failed to load chat history:', error);
    }
    return [];
  };

  const clearChatHistory = () => {
    localStorage.removeItem(CHAT_STORAGE_KEY);
    localStorage.removeItem(CHAT_DATA_STORAGE_KEY);
    setMessages([
      {
        id: '1',
        type: 'assistant',
        content: t('ai.welcomeMessage').replace('{{name}}', user?.full_name || t('ai.defaultUserName')),
        timestamp: new Date(),
        status: 'sent'
      }
    ]);
  };

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  // Save messages to localStorage whenever they change
  useEffect(() => {
    if (messages.length > 0) {
      saveChatToStorage(messages);
    }
  }, [messages]);

  useEffect(() => {
    // Check if there's a continue conversation context
    const continueData = sessionStorage.getItem('continueConversation');
    const regenerateData = sessionStorage.getItem('regenerateQuery');
    
    if (continueData) {
      const conversationContext = JSON.parse(continueData);
      sessionStorage.removeItem('continueConversation'); // Clear after reading
      
      // Restore the complete conversation history
      setMessages(conversationContext.messages);
      
      // Auto-focus the input for user to continue
      setTimeout(() => {
        inputRef.current?.focus();
      }, 100);
      
    } else if (regenerateData) {
      // Fallback to old regenerate behavior
      const queryContext = JSON.parse(regenerateData);
      sessionStorage.removeItem('regenerateQuery'); // Clear after reading
      
      // Set up messages with context
      const contextMessages: Message[] = [
        {
          id: '1',
          type: 'assistant',
          content: t('ai.continuePreviousQuery'),
          timestamp: new Date(),
          status: 'sent'
        },
        {
          id: '2',
          type: 'user',
          content: queryContext.question,
          timestamp: new Date(),
          status: 'sent'
        }
      ];
      
      if (queryContext.status === 'failed' && queryContext.errorMessage) {
        contextMessages.push({
          id: '3',
          type: 'assistant',
          content: t('ai.previousAttemptFailed').replace('{{error}}', queryContext.errorMessage),
          timestamp: new Date(),
          status: 'sent'
        });
      } else if (queryContext.status === 'completed') {
        contextMessages.push({
          id: '3',
          type: 'assistant',
          content: t('ai.queryCompletedSuccessfully'),
          timestamp: new Date(),
          status: 'sent'
        });
      }
      
      setMessages(contextMessages);
      
      // Auto-focus the input for user to continue
      setTimeout(() => {
        inputRef.current?.focus();
      }, 100);
      
    } else {
      // Try to load saved chat history first
      const savedMessages = loadChatFromStorage();
      
      if (savedMessages.length > 0) {
        // Restore saved chat history
        setMessages(savedMessages);
      } else {
        // Default welcome message
        const defaultUserName = t('ai.defaultUserName');
        const userName = user?.full_name || defaultUserName;
        setMessages([
          {
            id: '1',
            type: 'assistant',
            content: t('ai.welcomeMessage').replace('{{name}}', userName),
            timestamp: new Date(),
            status: 'sent'
          }
        ]);
      }
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user?.full_name, t]);

  const generateHumanResponse = (question: string): string => {
    const questionLower = question.toLowerCase();
    
    if (questionLower.includes('sales') || questionLower.includes('revenue') || questionLower.includes('sell')) {
      return t('ai.analyzingSales');
    } else if (questionLower.includes('customer') || questionLower.includes('client')) {
      return t('ai.analyzingCustomers');
    } else if (questionLower.includes('product') || questionLower.includes('inventory')) {
      return t('ai.analyzingProducts');
    } else if (questionLower.includes('department') || questionLower.includes('employee') || questionLower.includes('staff')) {
      return t('ai.analyzingTeam');
    } else if (questionLower.includes('trend') || questionLower.includes('growth') || questionLower.includes('performance')) {
      return t('ai.analyzingPerformance');
    } else {
      return t('ai.analyzingGeneral');
    }
  };

  const generateProcessingMessage = (question: string, status: string): string => {
    if (status === 'completed') {
      return t('ai.analysisComplete');
    }
    return generateHumanResponse(question);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputValue.trim() || isLoading) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      type: 'user',
      content: inputValue.trim(),
      timestamp: new Date(),
      status: 'sent'
    };

    setMessages(prev => [...prev, userMessage]);
    const currentQuestion = inputValue.trim();
    setCurrentUserQuery(currentQuestion); // Store for dashboard
    setInputValue('');
    setIsLoading(true);

    try {
      // Submit query to backend with intelligent visualization
      const sessionId = `session_${user?.user_id}_${Date.now()}`;
      const queryResponse = await queryService.submitQuery({
        question: currentQuestion,
        tenant_id: user?.tenant_id || '',
        auto_visualize: true,  // Enable intelligent chart generation
        session_id: sessionId  // For conversation context
      });

      // Add assistant message with human-friendly response
      const assistantMessage: Message = {
        id: (Date.now() + 1).toString(),
        type: 'assistant',
        content: generateHumanResponse(currentQuestion),
        timestamp: new Date(),
        status: 'processing',
        queryId: queryResponse.id || queryResponse.query_id,
        queryResponse
      };

      setMessages(prev => [...prev, assistantMessage]);

      // Poll for query status updates
      await queryService.pollQueryStatus(
        queryResponse.id || queryResponse.query_id || '',  // Use 'id' from backend
        async (status) => {
          const queryId = queryResponse.id || queryResponse.query_id;
          
          // Check if this is a schema discovery in progress
          if (status.status === 'discovering_schema' || 
              (status.processing_details && status.processing_details.stage === 'schema_discovery')) {
            // Show schema discovery progress modal
            setShowSchemaDiscovery(true);
            
            // Update the message to indicate schema discovery
            setMessages(prev => prev.map(msg => 
              msg.queryId === queryId 
                ? { 
                    ...msg, 
                    content: t('ai.schemaDiscoveryMessage'),
                    status: 'processing'
                  }
                : msg
            ));
            return; // Continue polling
          }
          
          // Hide schema discovery modal if it was showing
          if (showSchemaDiscovery && status.message !== 'discovering_schema') {
            setShowSchemaDiscovery(false);
          }
          
          // If query completed, use the data from status response (no separate API call needed)
          if (status.status === 'completed') {
            // Check if this is a conversational response first
            if (status.conversational_response && status.conversational_response.conversational) {
              console.log('Received conversational response:', status.conversational_response);
              
              // Update message with conversational response
              setMessages(prev => prev.map(msg => 
                msg.queryId === queryId 
                  ? { 
                      ...msg, 
                      status: status.status,
                      queryResponse: status,
                      content: status.conversational_response.response,
                      showDataPreview: false, // No data preview for conversational responses
                      suggestions: status.conversational_response.suggestions,
                      isConversational: true
                    }
                  : msg
              ));
              return; // Exit early for conversational responses
            }
            
            // The status response already contains all the data we need
            const queryData = status.data || status.result || [];
            
            console.log('Query completed with data:', queryData);
            console.log('Total records:', queryData.length);
            console.log('First record:', queryData[0]);
            console.log('All department names:', queryData.map((d: Record<string, unknown>) => d.name || d.Name));
            
            if (queryData && queryData.length > 0) {
              // Store result in cache
              queryCache.storeResult(queryId!, {
                question: currentQuestion,
                result: queryData,
                generatedSql: status.generated_sql,
                rowCount: status.row_count || queryData.length || 0,
                executionTime: status.execution_time_ms || 0,
                status: 'completed'
              });

              // Update message with data preview and visualizations
              setMessages(prev => prev.map(msg => 
                msg.queryId === queryId 
                  ? { 
                      ...msg, 
                      status: status.status,
                      queryResponse: status,
                      queryResult: queryData,
                      cachedData: queryData,
                      showDataPreview: true,
                      visualizations: status.visualizations,  // Add visualization data
                      content: generateProcessingMessage(currentQuestion, 'completed')
                    }
                  : msg
              ));
            } else {
              // No data returned, show text response
              console.log('No data in query result, showing text response');
              setMessages(prev => prev.map(msg => 
                msg.queryId === queryId 
                  ? { 
                      ...msg, 
                      status: status.status,
                      queryResponse: status,
                      content: formatQueryResponse(status)
                    }
                  : msg
              ));
            }
          } else {
            // For processing/failed states, use regular text response
            setMessages(prev => prev.map(msg => 
              msg.queryId === queryId 
                ? { 
                    ...msg, 
                    status: status.status,
                    queryResponse: status,
                    content: formatQueryResponse(status)
                  }
                : msg
            ));
          }
        }
      );

    } catch (error) {
      console.error('Error submitting query:', error);
      
      // Add error message
      const errorMsg = error instanceof Error ? error.message : 'Unknown error';
      const errorDetail = (error as { response?: { data?: { detail?: string } } })?.response?.data?.detail || errorMsg;
      
      const errorMessage: Message = {
        id: (Date.now() + 2).toString(),
        type: 'assistant',
        content: `Sorry, I encountered an error processing your request: ${errorDetail}`,
        timestamp: new Date(),
        status: 'error'
      };
      
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const formatQueryResponse = (queryResponse: QueryResponse): string => {
    const { status, row_count, error_message, question, processing_details, conversational_response } = queryResponse;
    
    // Check if this is a conversational response
    if (conversational_response && conversational_response.conversational) {
      return conversational_response.response || 'I understand your question. How can I help you with your data?';
    }
    
    // Handle learning status with professional message
    if (status === 'learning' && processing_details) {
      return processing_details.professional_message || 
        'System Intelligence Enhancement in Progress\n\n' +
        (processing_details.substatus || processing_details.message || 
        'Our AI is analyzing your database structure to optimize this query. This one-time learning process will enhance all future queries.');
    }
    
    // Handle retry after learning
    if (status === 'processing' && processing_details?.stage === 'retry_with_learning') {
      return processing_details.professional_message || 
        'Executing Enhanced Query\n\n' +
        (processing_details.substatus || 'AI optimization complete. Processing your request with improved parameters.');
    }
    
    if (status === 'processing') {
      return generateHumanResponse(question || 'your question');
    }
    
    if (status === 'failed') {
      // Check if this is a learning-related failure with professional message
      if (error_message?.includes("continuously improving") || 
          error_message?.includes("enhanced our understanding")) {
        return error_message;
      }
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
    
    return generateHumanResponse(question || 'your question');
  };

  const suggestedQueries = [
    t('ai.suggestedQuery1'),
    t('ai.suggestedQuery2'),
    t('ai.suggestedQuery3'),
    t('ai.suggestedQuery4')
  ];

  return (
    <>
      <style>
        {resolvedTheme !== 'cosmic' && `
          .ai-assistant-dark {
            background-color: #111827 !important;
            color: #f3f4f6 !important;
          }
          .ai-assistant-dark * {
            color: #f3f4f6 !important;
          }
          .ai-header-dark {
            background-color: #1f2937 !important;
            border-color: #374151 !important;
            color: #f3f4f6 !important;
          }
          .ai-header-dark * {
            color: #f3f4f6 !important;
          }
          .ai-message-dark {
            background-color: #1f2937 !important;
            border-color: #374151 !important;
            color: #f3f4f6 !important;
          }
          .ai-message-dark * {
            color: #f3f4f6 !important;
          }
          .ai-input-dark {
            background-color: #1f2937 !important;
            border-color: #374151 !important;
            color: #f3f4f6 !important;
          }
          .ai-input-dark * {
            color: #f3f4f6 !important;
          }
        `}
      </style>
      <div className={`flex-1 flex flex-col ${
        resolvedTheme === 'cosmic'
          ? 'bg-gradient-to-br from-black via-purple-900/20 to-cyan-900/20 relative overflow-hidden'
          : resolvedTheme === 'dark'
          ? 'bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900'
          : 'bg-gradient-to-br from-slate-50 to-blue-50'
      }`}>
        {/* Cosmic Background Effects */}
        {resolvedTheme === 'cosmic' && (
          <>
            <div className="absolute inset-0 overflow-hidden pointer-events-none">
              <div className="absolute -top-40 -right-40 w-80 h-80 bg-purple-500/20 rounded-full blur-3xl animate-pulse"></div>
              <div className="absolute -bottom-40 -left-40 w-80 h-80 bg-cyan-500/20 rounded-full blur-3xl animate-pulse delay-1000"></div>
              <div className="absolute top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2 w-96 h-96 bg-violet-500/10 rounded-full blur-3xl animate-pulse delay-500"></div>
            </div>
          </>
        )}
        
        {/* Schema Discovery Progress Modal */}
        <SchemaDiscoveryProgress 
          isVisible={showSchemaDiscovery}
          onComplete={() => setShowSchemaDiscovery(false)}
        />
        
        {/* Header */}
        <div className={`backdrop-blur-xl border-b shadow-sm px-6 py-4 relative z-10 ${
          resolvedTheme === 'cosmic'
            ? 'bg-black/30 border-cyan-500/30 cosmic-glow'
            : resolvedTheme === 'dark'
            ? 'bg-gray-900/90 border-gray-700 shadow-2xl ai-header-dark'
            : 'bg-white/80 border-gray-200'
        }`}>
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className={`w-10 h-10 rounded-xl flex items-center justify-center shadow-lg ${
                resolvedTheme === 'cosmic'
                  ? 'bg-gradient-to-r from-purple-500 to-violet-600 cosmic-glow'
                  : resolvedTheme === 'dark'
                  ? 'bg-gradient-to-r from-gray-700 to-gray-600'
                  : 'bg-gradient-to-r from-indigo-500 to-purple-600'
              }`}>
                <SparklesIcon className="w-6 h-6 text-white" />
              </div>
              <div>
                <h1 className={`text-2xl font-bold ${
                  resolvedTheme === 'cosmic'
                    ? 'text-cyan-100 cosmic-text-glow'
                    : resolvedTheme === 'dark'
                    ? 'text-gray-100'
                    : 'text-gray-800'
                }`}>{t('ai.title')}</h1>
                <p className={`text-sm ${
                  resolvedTheme === 'cosmic'
                    ? 'text-cyan-300'
                    : resolvedTheme === 'dark'
                    ? 'text-gray-300'
                    : 'text-gray-600'
                }`}>{t('ai.subtitle')}</p>
              </div>
            </div>
            <div className="flex items-center space-x-2">
              <button
                onClick={clearChatHistory}
                className={`p-2 rounded-lg transition-all hover:scale-105 ${
                  resolvedTheme === 'cosmic'
                    ? 'hover:bg-red-900/30 text-red-300 hover:text-red-200'
                    : resolvedTheme === 'dark'
                    ? 'hover:bg-red-900/30 text-red-400 hover:text-red-300'
                    : 'hover:bg-red-100 text-red-600 hover:text-red-700'
                }`}
                title={t('ai.clearHistory') || 'Clear chat history'}
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                </svg>
              </button>
              <div className={`px-3 py-1 rounded-full text-xs font-medium ${
                resolvedTheme === 'cosmic'
                  ? 'bg-green-900/30 text-green-300 border border-green-500/30 cosmic-glow'
                  : resolvedTheme === 'dark'
                  ? 'bg-green-900/30 text-green-300 border border-green-500/30'
                  : 'bg-green-100 text-green-800'
              }`}>
                • {t('ai.online')}
              </div>
            </div>
          </div>
        </div>

      {/* Messages Area */}
      <div className="flex-1 overflow-y-auto px-6 py-4 relative z-10">
        <div className="max-w-4xl mx-auto space-y-6">
          {messages.map((message) => (
            <div
              key={message.id}
              className={`flex ${message.type === 'user' ? 'justify-end' : 'justify-start'}`}
            >
              <div
                className={`max-w-3xl rounded-2xl px-6 py-4 shadow-sm ${
                  message.type === 'user'
                    ? resolvedTheme === 'cosmic'
                      ? 'bg-gradient-to-r from-purple-600 to-violet-600 text-white cosmic-glow'
                      : resolvedTheme === 'dark'
                      ? 'bg-gradient-to-r from-gray-700 to-gray-600 text-white'
                      : 'bg-gradient-to-r from-indigo-600 to-purple-600 text-white'
                    : resolvedTheme === 'cosmic'
                    ? 'bg-black/30 border border-cyan-500/30 cosmic-glow'
                    : resolvedTheme === 'dark'
                    ? 'bg-gray-800/90 border border-gray-700 ai-message-dark'
                    : 'bg-white border border-gray-200'
                }`}
              >
                {message.type === 'assistant' && (
                  <div className="flex items-center space-x-2 mb-3">
                    <div className={`w-6 h-6 rounded-full flex items-center justify-center ${
                      resolvedTheme === 'cosmic'
                        ? 'bg-gradient-to-r from-purple-500 to-violet-600 cosmic-glow'
                        : resolvedTheme === 'dark'
                        ? 'bg-gradient-to-r from-gray-600 to-gray-500'
                        : 'bg-gradient-to-r from-indigo-500 to-purple-600'
                    }`}>
                      <SparklesIcon className="w-4 h-4 text-white" />
                    </div>
                    <span className={`text-sm font-medium ${
                      resolvedTheme === 'cosmic'
                        ? 'text-cyan-200'
                        : resolvedTheme === 'dark'
                        ? 'text-gray-300'
                        : 'text-gray-700'
                    }`}>{t('ai.assistantLabel')}</span>
                  </div>
                )}
                
                <div className="prose prose-sm max-w-none">
                  <p className={`whitespace-pre-wrap leading-relaxed ${
                    message.type === 'user' 
                      ? 'text-white' 
                      : resolvedTheme === 'cosmic'
                      ? 'text-cyan-100'
                      : resolvedTheme === 'dark'
                      ? 'text-gray-100'
                      : 'text-gray-800'
                  }`}>
                    {message.content}
                  </p>
                </div>

                {/* Chat Data Preview - Show mini-charts with real data */}
                {message.type === 'assistant' && message.showDataPreview && message.cachedData && (
                  <div className="mt-4">
                    <ChatDataPreview
                      queryResult={message.cachedData}
                      onViewFullInsights={() => {
                        setCurrentUserQuery(message.queryResponse?.question || '');
                        setShowDashboard(true);
                      }}
                      executionTime={message.queryResponse?.execution_time_ms}
                      rowCount={message.queryResponse?.row_count}
                    />
                  </div>
                )}
                
                {/* Intelligent Visualization - Show when available */}
                {message.type === 'assistant' && message.visualizations && message.visualizations.length > 0 && (
                  <div className="mt-4">
                    <MiniChartRenderer
                      data={message.cachedData || message.queryResponse?.data || []}
                      visualization={message.visualizations[0]}
                      onExpand={() => {
                        // Navigate to query detail page or open full visualization
                        if (message.queryId) {
                          window.location.href = `/query/${message.queryId}`;
                        }
                      }}
                    />
                  </div>
                )}

                {/* Clickable suggestions for conversational responses */}
                {message.type === 'assistant' && message.suggestions && message.suggestions.length > 0 && (
                  <div className="mt-4">
                    <p className={`text-sm mb-2 ${
                      resolvedTheme === 'cosmic'
                        ? 'text-cyan-300'
                        : resolvedTheme === 'dark'
                        ? 'text-gray-400'
                        : 'text-gray-600'
                    }`}>{t('ai.suggestionsLabel')}</p>
                    <div className="flex flex-wrap gap-2">
                      {message.suggestions.map((suggestion, idx) => (
                        <button
                          key={idx}
                          onClick={() => setInputValue(suggestion)}
                          className={`px-3 py-1.5 rounded-lg text-sm transition-colors duration-200 ${
                            resolvedTheme === 'cosmic'
                              ? 'bg-cyan-900/30 hover:bg-cyan-800/40 text-cyan-200 border border-cyan-500/30 cosmic-glow'
                              : resolvedTheme === 'dark'
                              ? 'bg-gray-700 hover:bg-gray-600 text-gray-200 border border-gray-600'
                              : 'bg-indigo-50 hover:bg-indigo-100 text-indigo-700 border border-indigo-200'
                          }`}
                        >
                          {suggestion}
                        </button>
                      ))}
                    </div>
                  </div>
                )}

                {/* Business Dashboard Button - Only show if no ChatDataPreview and not conversational */}
                {message.type === 'assistant' && message.queryId && !message.showDataPreview && !message.isConversational && (
                  <div className="mt-4 space-y-3">
                    {message.status === 'learning' && (
                      <div className={`flex items-center space-x-3 p-3 rounded-lg border ${
                        resolvedTheme === 'cosmic'
                          ? 'bg-gradient-to-r from-purple-900/30 to-violet-900/30 border-purple-500/30 cosmic-glow'
                          : resolvedTheme === 'dark'
                          ? 'bg-gradient-to-r from-gray-800/50 to-gray-700/50 border-gray-600'
                          : 'bg-gradient-to-r from-indigo-50 to-purple-50 border-indigo-200'
                      }`}>
                        <div className="flex-shrink-0">
                          <div className={`w-8 h-8 rounded-full flex items-center justify-center ${
                            resolvedTheme === 'cosmic'
                              ? 'bg-gradient-to-r from-purple-500 to-violet-500 cosmic-glow'
                              : resolvedTheme === 'dark'
                              ? 'bg-gradient-to-r from-gray-600 to-gray-500'
                              : 'bg-gradient-to-r from-indigo-500 to-purple-500'
                          }`}>
                            <SparklesIcon className="w-5 h-5 text-white animate-pulse" />
                          </div>
                        </div>
                        <div className="flex-1">
                          <p className={`text-sm font-medium ${
                            resolvedTheme === 'cosmic'
                              ? 'text-purple-200'
                              : resolvedTheme === 'dark'
                              ? 'text-gray-200'
                              : 'text-indigo-900'
                          }`}>{t('ai.systemIntelligenceEnhancement')}</p>
                          <p className={`text-xs mt-1 ${
                            resolvedTheme === 'cosmic'
                              ? 'text-purple-300'
                              : resolvedTheme === 'dark'
                              ? 'text-gray-300'
                              : 'text-indigo-700'
                          }`}>{t('ai.optimizingQuery')}</p>
                          <div className={`mt-2 w-full rounded-full h-1.5 ${
                            resolvedTheme === 'cosmic'
                              ? 'bg-purple-900/50'
                              : resolvedTheme === 'dark'
                              ? 'bg-gray-700'
                              : 'bg-indigo-100'
                          }`}>
                            <div className={`h-1.5 rounded-full animate-pulse ${
                              resolvedTheme === 'cosmic'
                                ? 'bg-gradient-to-r from-purple-500 to-violet-500'
                                : resolvedTheme === 'dark'
                                ? 'bg-gradient-to-r from-gray-500 to-gray-400'
                                : 'bg-gradient-to-r from-indigo-500 to-purple-500'
                            }`} style={{ width: '60%' }}></div>
                          </div>
                        </div>
                      </div>
                    )}
                    {message.status === 'processing' && (
                      <div className="flex items-center space-x-2">
                        <div className={`w-4 h-4 border-2 border-t-transparent rounded-full animate-spin ${
                          resolvedTheme === 'cosmic'
                            ? 'border-purple-500'
                            : resolvedTheme === 'dark'
                            ? 'border-gray-400'
                            : 'border-indigo-500'
                        }`}></div>
                        <span className={`text-sm ${
                          resolvedTheme === 'cosmic'
                            ? 'text-cyan-300'
                            : resolvedTheme === 'dark'
                            ? 'text-gray-300'
                            : 'text-gray-600'
                        }`}>{t('ai.analyzingYourData')}</span>
                      </div>
                    )}
                    {message.status === 'completed' && (
                      <div className="space-y-3">
                        <div className="flex items-center space-x-2">
                          <CheckCircleIcon className={`w-4 h-4 ${
                            resolvedTheme === 'cosmic'
                              ? 'text-green-400'
                              : resolvedTheme === 'dark'
                              ? 'text-green-400'
                              : 'text-green-500'
                          }`} />
                          <span className={`text-sm ${
                            resolvedTheme === 'cosmic'
                              ? 'text-green-300'
                              : resolvedTheme === 'dark'
                              ? 'text-green-300'
                              : 'text-green-600'
                          }`}>{t('ai.analysisCompleteStatus')}</span>
                        </div>
                        
                        {/* Dashboard Access Button */}
                        <div className={`border rounded-xl p-4 ${
                          resolvedTheme === 'cosmic'
                            ? 'bg-gradient-to-r from-blue-900/30 to-indigo-900/30 border-blue-500/30 cosmic-glow'
                            : resolvedTheme === 'dark'
                            ? 'bg-gradient-to-r from-gray-800/50 to-gray-700/50 border-gray-600'
                            : 'bg-gradient-to-r from-blue-50 to-indigo-50 border-blue-200'
                        }`}>
                          <div className="flex items-center justify-between">
                            <div className="flex items-center space-x-3">
                              <div className={`w-10 h-10 rounded-xl flex items-center justify-center ${
                                resolvedTheme === 'cosmic'
                                  ? 'bg-gradient-to-br from-blue-500 to-indigo-600 cosmic-glow'
                                  : resolvedTheme === 'dark'
                                  ? 'bg-gradient-to-br from-gray-600 to-gray-500'
                                  : 'bg-gradient-to-br from-blue-500 to-indigo-600'
                              }`}>
                                <PresentationChartBarIcon className="w-5 h-5 text-white" />
                              </div>
                              <div>
                                <h4 className={`text-sm font-semibold ${
                                  resolvedTheme === 'cosmic'
                                    ? 'text-cyan-100'
                                    : resolvedTheme === 'dark'
                                    ? 'text-gray-100'
                                    : 'text-gray-800'
                                }`}>{t('ai.dashboardTitle')}</h4>
                                <p className={`text-xs ${
                                  resolvedTheme === 'cosmic'
                                    ? 'text-cyan-300'
                                    : resolvedTheme === 'dark'
                                    ? 'text-gray-300'
                                    : 'text-gray-600'
                                }`}>{t('ai.dashboardDescription')}</p>
                              </div>
                            </div>
                            <button
                              onClick={() => setShowDashboard(true)}
                              className={`px-6 py-2 rounded-lg font-medium text-sm transition-all transform hover:scale-105 shadow-lg hover:shadow-xl ${
                                resolvedTheme === 'cosmic'
                                  ? 'bg-gradient-to-r from-blue-600 to-indigo-600 text-white hover:from-blue-700 hover:to-indigo-700 cosmic-glow'
                                  : resolvedTheme === 'dark'
                                  ? 'bg-gradient-to-r from-gray-600 to-gray-500 text-white hover:from-gray-700 hover:to-gray-600'
                                  : 'bg-gradient-to-r from-blue-600 to-indigo-600 text-white hover:from-blue-700 hover:to-indigo-700'
                              }`}
                            >
                              {t('ai.viewInsights')}
                            </button>
                          </div>
                        </div>
                      </div>
                    )}
                    {message.status === 'failed' && (
                      <div className="flex items-center space-x-2">
                        <ExclamationTriangleIcon className={`w-4 h-4 ${
                          resolvedTheme === 'cosmic'
                            ? 'text-red-400'
                            : resolvedTheme === 'dark'
                            ? 'text-red-400'
                            : 'text-red-500'
                        }`} />
                        <span className={`text-sm ${
                          resolvedTheme === 'cosmic'
                            ? 'text-red-300'
                            : resolvedTheme === 'dark'
                            ? 'text-red-300'
                            : 'text-red-600'
                        }`}>{t('ai.analysisFailed')}</span>
                      </div>
                    )}
                  </div>
                )}

                <div className={`flex items-center space-x-2 mt-3 text-xs ${
                  message.type === 'user' 
                    ? resolvedTheme === 'cosmic'
                      ? 'text-purple-200'
                      : 'text-indigo-100'
                    : resolvedTheme === 'cosmic'
                    ? 'text-cyan-400'
                    : resolvedTheme === 'dark'
                    ? 'text-gray-400'
                    : 'text-gray-500'
                }`}>
                  <ClockIcon className="w-3 h-3" />
                  <span>{message.timestamp.toLocaleTimeString()}</span>
                </div>
              </div>
            </div>
          ))}

          {/* Loading indicator */}
          {isLoading && (
            <div className="flex justify-start">
              <div className={`rounded-2xl px-6 py-4 shadow-sm ${
                resolvedTheme === 'cosmic'
                  ? 'bg-black/30 border border-cyan-500/30 cosmic-glow'
                  : resolvedTheme === 'dark'
                  ? 'bg-gray-800/90 border border-gray-700 ai-message-dark'
                  : 'bg-white border border-gray-200'
              }`}>
                <div className="flex items-center space-x-2 mb-3">
                  <div className={`w-6 h-6 rounded-full flex items-center justify-center ${
                    resolvedTheme === 'cosmic'
                      ? 'bg-gradient-to-r from-purple-500 to-violet-600 cosmic-glow'
                      : resolvedTheme === 'dark'
                      ? 'bg-gradient-to-r from-gray-600 to-gray-500'
                      : 'bg-gradient-to-r from-indigo-500 to-purple-600'
                  }`}>
                    <SparklesIcon className="w-4 h-4 text-white" />
                  </div>
                  <span className={`text-sm font-medium ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-200'
                      : resolvedTheme === 'dark'
                      ? 'text-gray-200'
                      : 'text-gray-700'
                  }`}>AI Assistant</span>
                </div>
                <div className="flex items-center space-x-2">
                  <div className="flex space-x-1">
                    <div className={`w-2 h-2 rounded-full animate-pulse ${
                      resolvedTheme === 'cosmic'
                        ? 'bg-cyan-400'
                        : resolvedTheme === 'dark'
                        ? 'bg-gray-400'
                        : 'bg-gray-400'
                    }`}></div>
                    <div className={`w-2 h-2 rounded-full animate-pulse delay-75 ${
                      resolvedTheme === 'cosmic'
                        ? 'bg-cyan-400'
                        : resolvedTheme === 'dark'
                        ? 'bg-gray-400'
                        : 'bg-gray-400'
                    }`}></div>
                    <div className={`w-2 h-2 rounded-full animate-pulse delay-150 ${
                      resolvedTheme === 'cosmic'
                        ? 'bg-cyan-400'
                        : resolvedTheme === 'dark'
                        ? 'bg-gray-400'
                        : 'bg-gray-400'
                    }`}></div>
                  </div>
                  <span className={`text-sm ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-300'
                      : resolvedTheme === 'dark'
                      ? 'text-gray-300'
                      : 'text-gray-600'
                  }`}>{t('ai.analyzingRequest')}</span>
                </div>
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>
      </div>

      {/* Suggested Queries (show when no messages) */}
      {messages.length <= 1 && (
        <div className="px-6 pb-4 relative z-10">
          <div className="max-w-4xl mx-auto">
            <h3 className={`text-sm font-medium mb-3 ${
              resolvedTheme === 'cosmic'
                ? 'text-cyan-200 cosmic-text-glow'
                : resolvedTheme === 'dark'
                ? 'text-gray-200'
                : 'text-gray-700'
            }`}>{t('ai.tryAsking')}</h3>
            <div className="grid grid-cols-2 gap-3">
              {suggestedQueries.map((query, index) => (
                <button
                  key={index}
                  onClick={() => setInputValue(query)}
                  className={`text-left p-3 rounded-xl text-sm transition-all duration-200 hover:shadow-sm ${
                    resolvedTheme === 'cosmic'
                      ? 'bg-black/30 hover:bg-black/40 border border-cyan-500/30 text-cyan-200 hover:text-cyan-100 cosmic-glow'
                      : resolvedTheme === 'dark'
                      ? 'bg-gray-800/60 hover:bg-gray-700/80 border border-gray-600 text-gray-200 hover:text-gray-100'
                      : 'bg-white/60 hover:bg-white/80 border border-gray-200 text-gray-700 hover:text-gray-900'
                  }`}
                >
                  {query}
                </button>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Input Area */}
      <div className={`backdrop-blur-xl border-t px-6 py-4 relative z-10 ${
        resolvedTheme === 'cosmic'
          ? 'bg-black/30 border-cyan-500/30 cosmic-glow'
          : resolvedTheme === 'dark'
          ? 'bg-gray-900/90 border-gray-700 shadow-2xl ai-input-dark'
          : 'bg-white/80 border-gray-200'
      }`}>
        <div className="max-w-4xl mx-auto">
          <form onSubmit={handleSubmit} className="relative">
            <div className={`flex items-center space-x-4 rounded-2xl shadow-sm ${
              resolvedTheme === 'cosmic'
                ? 'bg-black/30 border border-cyan-500/30 cosmic-glow'
                : resolvedTheme === 'dark'
                ? 'bg-gray-800/90 border border-gray-600 ai-input-dark'
                : 'bg-white border border-gray-200'
            }`}>
              <div className="flex-1 relative">
                <textarea
                  ref={inputRef}
                  value={inputValue}
                  onChange={(e) => {
                    setInputValue(e.target.value);
                    // Auto-resize textarea
                    e.target.style.height = 'auto';
                    e.target.style.height = Math.min(e.target.scrollHeight, 150) + 'px';
                  }}
                  onKeyPress={(e) => {
                    // Send on Enter (without Shift)
                    if (e.key === 'Enter' && !e.shiftKey) {
                      e.preventDefault();
                      handleSubmit(e as any);
                    }
                  }}
                  placeholder={t('ai.inputPlaceholder')}
                  className={`w-full px-6 py-4 bg-transparent border-none outline-none text-lg rounded-2xl resize-none overflow-y-auto ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-100 placeholder-cyan-400'
                      : resolvedTheme === 'dark'
                      ? 'text-gray-100 placeholder-gray-400'
                      : 'text-gray-800 placeholder-gray-500'
                  }`}
                  style={{
                    minHeight: '60px',
                    maxHeight: '150px',
                    lineHeight: '1.5',
                    wordWrap: 'break-word',
                    whiteSpace: 'pre-wrap',
                    overflowWrap: 'break-word'
                  }}
                  rows={2}
                  disabled={isLoading}
                />
              </div>
              
              <div className="flex items-center space-x-2 pr-2">
                <button
                  type="button"
                  className={`p-2 transition-colors duration-200 ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-400 hover:text-cyan-300'
                      : resolvedTheme === 'dark'
                      ? 'text-gray-400 hover:text-gray-300'
                      : 'text-gray-400 hover:text-gray-600'
                  }`}
                  title={t('ai.voiceInput')}
                >
                  <MicrophoneIcon className="w-5 h-5" />
                </button>
                
                <button
                  type="button"
                  className={`p-2 transition-colors duration-200 ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-400 hover:text-cyan-300'
                      : resolvedTheme === 'dark'
                      ? 'text-gray-400 hover:text-gray-300'
                      : 'text-gray-400 hover:text-gray-600'
                  }`}
                  title={t('ai.attachFile')}
                >
                  <DocumentTextIcon className="w-5 h-5" />
                </button>
                
                <button
                  type="submit"
                  disabled={!inputValue.trim() || isLoading}
                  className={`p-2 rounded-xl disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-200 shadow-lg ${
                    resolvedTheme === 'cosmic'
                      ? 'bg-gradient-to-r from-purple-600 to-violet-600 text-white hover:from-purple-700 hover:to-violet-700 cosmic-glow'
                      : resolvedTheme === 'dark'
                      ? 'bg-gradient-to-r from-gray-600 to-gray-500 text-white hover:from-gray-700 hover:to-gray-600'
                      : 'bg-gradient-to-r from-indigo-600 to-purple-600 text-white hover:from-indigo-700 hover:to-purple-700'
                  }`}
                >
                  <PaperAirplaneIcon className="w-5 h-5" />
                </button>
              </div>
            </div>
          </form>
        </div>
      </div>
      
      {/* Dynamic Insights Dashboard */}
      <DynamicInsightsDashboard 
        isOpen={showDashboard} 
        onClose={() => setShowDashboard(false)}
        userQuery={currentUserQuery}
        cachedData={(() => {
          // Get cached data for the most recent completed query
          const latestMessage = messages
            .filter(msg => msg.type === 'assistant' && msg.cachedData && msg.showDataPreview)
            .pop();
          return latestMessage?.cachedData;
        })()}
        queryId={(() => {
          // Get queryId for the most recent completed query
          const latestMessage = messages
            .filter(msg => msg.type === 'assistant' && msg.queryId && msg.showDataPreview)
            .pop();
          return latestMessage?.queryId;
        })()}
        visualizationData={(() => {
          // Get visualization data for the most recent completed query
          const latestMessage = messages
            .filter(msg => msg.type === 'assistant' && msg.visualizations && msg.showDataPreview)
            .pop();
          return latestMessage?.visualizations;
        })()}
      />
      </div>
    </>
  );
};

export default AIAssistant;