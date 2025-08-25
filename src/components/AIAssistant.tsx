import React, { useState, useEffect, useRef } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { queryService, QueryResponse } from '../services/query';
import { 
  PaperAirplaneIcon, 
  MicrophoneIcon, 
  DocumentTextIcon, 
  ChartBarIcon,
  DatabaseIcon,
  SparklesIcon,
  ClockIcon,
  XMarkIcon,
  CheckCircleIcon,
  ExclamationTriangleIcon
} from '@heroicons/react/24/outline';
import { ChartBarIcon as ChartBarSolidIcon } from '@heroicons/react/24/solid';

interface Message {
  id: string;
  type: 'user' | 'assistant';
  content: string;
  timestamp: Date;
  status?: 'sending' | 'sent' | 'error' | 'processing' | 'completed' | 'failed';
  queryId?: string;
  queryResponse?: QueryResponse;
  queryResult?: any;
}

const AIAssistant: React.FC = () => {
  const { user } = useAuth();
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  useEffect(() => {
    // Add welcome message on component mount
    if (messages.length === 0) {
      setMessages([
        {
          id: '1',
          type: 'assistant',
          content: `Welcome back, ${user?.full_name || 'User'}! I'm your AI Data Analyst assistant. I can help you analyze your data, create visualizations, and answer questions about your databases. What would you like to explore today?`,
          timestamp: new Date(),
          status: 'sent'
        }
      ]);
    }
  }, [user?.full_name, messages.length]);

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
    setInputValue('');
    setIsLoading(true);

    try {
      // Submit query to backend
      const queryResponse = await queryService.submitQuery({
        question: currentQuestion,
        tenant_id: user?.tenant_id || ''
      });

      // Add assistant message with query processing status
      const assistantMessage: Message = {
        id: (Date.now() + 1).toString(),
        type: 'assistant',
        content: `I'm processing your question: "${currentQuestion}"\n\nGenerating SQL query and analyzing your data...`,
        timestamp: new Date(),
        status: 'processing',
        queryId: queryResponse.query_id,
        queryResponse
      };

      setMessages(prev => [...prev, assistantMessage]);

      // Poll for query status updates
      await queryService.pollQueryStatus(
        queryResponse.query_id,
        (status) => {
          setMessages(prev => prev.map(msg => 
            msg.queryId === queryResponse.query_id 
              ? { 
                  ...msg, 
                  status: status.status,
                  queryResponse: status,
                  content: formatQueryResponse(status)
                }
              : msg
          ));
        }
      );

    } catch (error: any) {
      console.error('Error submitting query:', error);
      
      // Add error message
      const errorMessage: Message = {
        id: (Date.now() + 2).toString(),
        type: 'assistant',
        content: `Sorry, I encountered an error processing your request: ${error.response?.data?.detail || error.message || 'Unknown error'}`,
        timestamp: new Date(),
        status: 'error'
      };
      
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const formatQueryResponse = (queryResponse: QueryResponse): string => {
    const { status, generated_sql, row_count, execution_time_ms, error_message, result_preview } = queryResponse;
    
    if (status === 'processing') {
      return `Processing your question: "${queryResponse.question}"\n\nGenerating SQL query and analyzing your data...`;
    }
    
    if (status === 'failed') {
      return `I encountered an issue processing your request:\n\n❌ Error: ${error_message || 'Unknown error'}\n\nPlease try rephrasing your question or check your data connections.`;
    }
    
    if (status === 'completed') {
      let response = `✅ Analysis Complete!\n\n`;
      
      if (generated_sql) {
        response += `**Generated SQL:**\n\`\`\`sql\n${generated_sql}\n\`\`\`\n\n`;
      }
      
      if (row_count !== undefined) {
        response += `📊 **Results:** ${row_count} rows found\n`;
      }
      
      if (execution_time_ms) {
        response += `⚡ **Execution Time:** ${execution_time_ms}ms\n\n`;
      }
      
      if (result_preview && result_preview.length > 0) {
        response += `**Preview Data:**\n`;
        response += JSON.stringify(result_preview.slice(0, 3), null, 2);
        if (result_preview.length > 3) {
          response += `\n... and ${result_preview.length - 3} more rows`;
        }
      }
      
      return response;
    }
    
    return queryResponse.question;
  };

  const suggestedQueries = [
    "Show me sales data for this month",
    "What are the top performing products?",
    "Analyze customer behavior trends",
    "Create a dashboard for KPIs"
  ];

  return (
    <div className="flex-1 flex flex-col bg-gradient-to-br from-slate-50 to-blue-50">
      {/* Header */}
      <div className="bg-white/80 backdrop-blur-xl border-b border-gray-200 shadow-sm px-6 py-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 bg-gradient-to-r from-indigo-500 to-purple-600 rounded-xl flex items-center justify-center shadow-lg">
              <SparklesIcon className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-gray-800">AI Data Analyst</h1>
              <p className="text-sm text-gray-600">Your intelligent data companion</p>
            </div>
          </div>
          <div className="flex items-center space-x-2">
            <div className="px-3 py-1 bg-green-100 text-green-800 rounded-full text-xs font-medium">
              • Online
            </div>
          </div>
        </div>
      </div>

      {/* Messages Area */}
      <div className="flex-1 overflow-y-auto px-6 py-4">
        <div className="max-w-4xl mx-auto space-y-6">
          {messages.map((message) => (
            <div
              key={message.id}
              className={`flex ${message.type === 'user' ? 'justify-end' : 'justify-start'}`}
            >
              <div
                className={`max-w-3xl rounded-2xl px-6 py-4 shadow-sm ${
                  message.type === 'user'
                    ? 'bg-gradient-to-r from-indigo-600 to-purple-600 text-white'
                    : 'bg-white border border-gray-200'
                }`}
              >
                {message.type === 'assistant' && (
                  <div className="flex items-center space-x-2 mb-3">
                    <div className="w-6 h-6 bg-gradient-to-r from-indigo-500 to-purple-600 rounded-full flex items-center justify-center">
                      <SparklesIcon className="w-4 h-4 text-white" />
                    </div>
                    <span className="text-sm font-medium text-gray-700">AI Assistant</span>
                  </div>
                )}
                
                <div className="prose prose-sm max-w-none">
                  <p className={`whitespace-pre-wrap leading-relaxed ${
                    message.type === 'user' ? 'text-white' : 'text-gray-800'
                  }`}>
                    {message.content}
                  </p>
                </div>

                {/* Query Status Indicators */}
                {message.type === 'assistant' && message.queryId && (
                  <div className="mt-3 flex items-center space-x-2">
                    {message.status === 'processing' && (
                      <>
                        <div className="w-4 h-4 border-2 border-indigo-500 border-t-transparent rounded-full animate-spin"></div>
                        <span className="text-sm text-gray-600">Processing query...</span>
                      </>
                    )}
                    {message.status === 'completed' && (
                      <>
                        <CheckCircleIcon className="w-4 h-4 text-green-500" />
                        <span className="text-sm text-green-600">Query completed</span>
                      </>
                    )}
                    {message.status === 'failed' && (
                      <>
                        <ExclamationTriangleIcon className="w-4 h-4 text-red-500" />
                        <span className="text-sm text-red-600">Query failed</span>
                      </>
                    )}
                    {message.queryResponse && (
                      <span className="text-xs text-gray-500 ml-2">
                        ID: {message.queryResponse.query_id}
                      </span>
                    )}
                  </div>
                )}

                <div className={`flex items-center space-x-2 mt-3 text-xs ${
                  message.type === 'user' ? 'text-indigo-100' : 'text-gray-500'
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
              <div className="bg-white border border-gray-200 rounded-2xl px-6 py-4 shadow-sm">
                <div className="flex items-center space-x-2 mb-3">
                  <div className="w-6 h-6 bg-gradient-to-r from-indigo-500 to-purple-600 rounded-full flex items-center justify-center">
                    <SparklesIcon className="w-4 h-4 text-white" />
                  </div>
                  <span className="text-sm font-medium text-gray-700">AI Assistant</span>
                </div>
                <div className="flex items-center space-x-2">
                  <div className="flex space-x-1">
                    <div className="w-2 h-2 bg-gray-400 rounded-full animate-pulse"></div>
                    <div className="w-2 h-2 bg-gray-400 rounded-full animate-pulse delay-75"></div>
                    <div className="w-2 h-2 bg-gray-400 rounded-full animate-pulse delay-150"></div>
                  </div>
                  <span className="text-gray-600 text-sm">Analyzing your request...</span>
                </div>
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>
      </div>

      {/* Suggested Queries (show when no messages) */}
      {messages.length <= 1 && (
        <div className="px-6 pb-4">
          <div className="max-w-4xl mx-auto">
            <h3 className="text-sm font-medium text-gray-700 mb-3">Try asking:</h3>
            <div className="grid grid-cols-2 gap-3">
              {suggestedQueries.map((query, index) => (
                <button
                  key={index}
                  onClick={() => setInputValue(query)}
                  className="text-left p-3 bg-white/60 hover:bg-white/80 border border-gray-200 rounded-xl text-sm text-gray-700 hover:text-gray-900 transition-all duration-200 hover:shadow-sm"
                >
                  {query}
                </button>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Input Area */}
      <div className="bg-white/80 backdrop-blur-xl border-t border-gray-200 px-6 py-4">
        <div className="max-w-4xl mx-auto">
          <form onSubmit={handleSubmit} className="relative">
            <div className="flex items-center space-x-4 bg-white border border-gray-200 rounded-2xl shadow-sm">
              <div className="flex-1 relative">
                <input
                  ref={inputRef}
                  type="text"
                  value={inputValue}
                  onChange={(e) => setInputValue(e.target.value)}
                  placeholder="Ask me anything about your data..."
                  className="w-full px-6 py-4 bg-transparent border-none outline-none text-gray-800 placeholder-gray-500 text-lg rounded-2xl"
                  disabled={isLoading}
                />
              </div>
              
              <div className="flex items-center space-x-2 pr-2">
                <button
                  type="button"
                  className="p-2 text-gray-400 hover:text-gray-600 transition-colors duration-200"
                  title="Voice input"
                >
                  <MicrophoneIcon className="w-5 h-5" />
                </button>
                
                <button
                  type="button"
                  className="p-2 text-gray-400 hover:text-gray-600 transition-colors duration-200"
                  title="Attach file"
                >
                  <DocumentTextIcon className="w-5 h-5" />
                </button>
                
                <button
                  type="submit"
                  disabled={!inputValue.trim() || isLoading}
                  className="p-2 bg-gradient-to-r from-indigo-600 to-purple-600 text-white rounded-xl hover:from-indigo-700 hover:to-purple-700 disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-200 shadow-lg"
                >
                  <PaperAirplaneIcon className="w-5 h-5" />
                </button>
              </div>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
};

export default AIAssistant;