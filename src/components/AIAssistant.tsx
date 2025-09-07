import React, { useState, useEffect, useRef } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { queryService, QueryResponse } from '../services/query';
import DynamicInsightsDashboard from './DynamicInsightsDashboard';
import ChatDataPreview from './chat/ChatDataPreview';
import SchemaDiscoveryProgress from './SchemaDiscoveryProgress';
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
}

const AIAssistant: React.FC = () => {
  const { user } = useAuth();
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [showDashboard, setShowDashboard] = useState(false);
  const [showSchemaDiscovery, setShowSchemaDiscovery] = useState(false);
  const [currentUserQuery, setCurrentUserQuery] = useState<string>('');
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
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
          content: `I see you want to continue working with your previous query. Let me help you with that.`,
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
          content: `The previous attempt failed with error: "${queryContext.errorMessage}"\n\nLet me try a different approach. You can also provide more context or modify your question to help me better understand your needs.`,
          timestamp: new Date(),
          status: 'sent'
        });
      } else if (queryContext.status === 'completed') {
        contextMessages.push({
          id: '3',
          type: 'assistant',
          content: `Your previous query was completed successfully. Would you like to:\n• Modify the query\n• Add filters or conditions\n• Create visualizations\n• Export the results\n\nJust let me know how you'd like to proceed!`,
          timestamp: new Date(),
          status: 'sent'
        });
      }
      
      setMessages(contextMessages);
      
      // Auto-focus the input for user to continue
      setTimeout(() => {
        inputRef.current?.focus();
      }, 100);
      
    } else if (messages.length === 0) {
      // Default welcome message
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
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user?.full_name]);

  const generateHumanResponse = (question: string): string => {
    const questionLower = question.toLowerCase();
    
    if (questionLower.includes('sales') || questionLower.includes('revenue') || questionLower.includes('sell')) {
      return `Great question about sales! 📊 I'm diving into your sales data right now to uncover some valuable insights about revenue trends, top-performing products, and customer behavior. This will help you make better business decisions!`;
    } else if (questionLower.includes('customer') || questionLower.includes('client')) {
      return `Excellent! Let me analyze your customer data 👥 I'm looking at customer patterns, satisfaction levels, and engagement metrics to give you a comprehensive view of your customer base and opportunities for growth.`;
    } else if (questionLower.includes('product') || questionLower.includes('inventory')) {
      return `Perfect! I'm analyzing your product performance 📦 Looking at sales trends, inventory levels, and which products are driving the most value for your business. This will help optimize your product strategy.`;
    } else if (questionLower.includes('department') || questionLower.includes('employee') || questionLower.includes('staff')) {
      return `Great question about your team! 👨‍💼 I'm analyzing department performance, employee metrics, and operational efficiency to give you insights that can help improve productivity and team management.`;
    } else if (questionLower.includes('trend') || questionLower.includes('growth') || questionLower.includes('performance')) {
      return `Fantastic! I'm conducting a comprehensive performance analysis 📈 Looking at trends, growth patterns, and key performance indicators to provide you with actionable business insights.`;
    } else {
      return `Interesting question! 🤔 I'm analyzing your data from multiple angles to provide you with comprehensive business insights and actionable recommendations. Let me crunch the numbers for you!`;
    }
  };

  const generateProcessingMessage = (question: string, status: string): string => {
    if (status === 'completed') {
      return `✅ Analysis complete! Here's what I found in your data:`;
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
      // Submit query to backend
      const queryResponse = await queryService.submitQuery({
        question: currentQuestion,
        tenant_id: user?.tenant_id || ''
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
                    content: "First-time database setup in progress. This one-time process ensures accurate query results...",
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

              // Update message with data preview instead of generic text
              setMessages(prev => prev.map(msg => 
                msg.queryId === queryId 
                  ? { 
                      ...msg, 
                      status: status.status,
                      queryResponse: status,
                      queryResult: queryData,
                      cachedData: queryData,
                      showDataPreview: true,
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
    "Show me sales data for this month",
    "What are the top performing products?",
    "Analyze customer behavior trends",
    "Create a dashboard for KPIs"
  ];

  return (
    <div className="flex-1 flex flex-col bg-gradient-to-br from-slate-50 to-blue-50">
      {/* Schema Discovery Progress Modal */}
      <SchemaDiscoveryProgress 
        isVisible={showSchemaDiscovery}
        onComplete={() => setShowSchemaDiscovery(false)}
      />
      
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

                {/* Clickable suggestions for conversational responses */}
                {message.type === 'assistant' && message.suggestions && message.suggestions.length > 0 && (
                  <div className="mt-4">
                    <p className="text-sm text-gray-600 mb-2">💡 You might also want to know:</p>
                    <div className="flex flex-wrap gap-2">
                      {message.suggestions.map((suggestion, idx) => (
                        <button
                          key={idx}
                          onClick={() => setInputValue(suggestion)}
                          className="px-3 py-1.5 bg-indigo-50 hover:bg-indigo-100 text-indigo-700 rounded-lg text-sm transition-colors duration-200 border border-indigo-200"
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
                      <div className="flex items-center space-x-3 p-3 bg-gradient-to-r from-indigo-50 to-purple-50 rounded-lg border border-indigo-200">
                        <div className="flex-shrink-0">
                          <div className="w-8 h-8 bg-gradient-to-r from-indigo-500 to-purple-500 rounded-full flex items-center justify-center">
                            <SparklesIcon className="w-5 h-5 text-white animate-pulse" />
                          </div>
                        </div>
                        <div className="flex-1">
                          <p className="text-sm font-medium text-indigo-900">System Intelligence Enhancement</p>
                          <p className="text-xs text-indigo-700 mt-1">Optimizing query with AI learning... (15-30 seconds)</p>
                          <div className="mt-2 w-full bg-indigo-100 rounded-full h-1.5">
                            <div className="bg-gradient-to-r from-indigo-500 to-purple-500 h-1.5 rounded-full animate-pulse" style={{ width: '60%' }}></div>
                          </div>
                        </div>
                      </div>
                    )}
                    {message.status === 'processing' && (
                      <div className="flex items-center space-x-2">
                        <div className="w-4 h-4 border-2 border-indigo-500 border-t-transparent rounded-full animate-spin"></div>
                        <span className="text-sm text-gray-600">Analyzing your data...</span>
                      </div>
                    )}
                    {message.status === 'completed' && (
                      <div className="space-y-3">
                        <div className="flex items-center space-x-2">
                          <CheckCircleIcon className="w-4 h-4 text-green-500" />
                          <span className="text-sm text-green-600">✅ Analysis Complete!</span>
                        </div>
                        
                        {/* Dashboard Access Button */}
                        <div className="bg-gradient-to-r from-blue-50 to-indigo-50 border border-blue-200 rounded-xl p-4">
                          <div className="flex items-center justify-between">
                            <div className="flex items-center space-x-3">
                              <div className="w-10 h-10 bg-gradient-to-br from-blue-500 to-indigo-600 rounded-xl flex items-center justify-center">
                                <PresentationChartBarIcon className="w-5 h-5 text-white" />
                              </div>
                              <div>
                                <h4 className="text-sm font-semibold text-gray-800">Business Intelligence Dashboard</h4>
                                <p className="text-xs text-gray-600">Interactive charts, metrics, and AI-powered insights</p>
                              </div>
                            </div>
                            <button
                              onClick={() => setShowDashboard(true)}
                              className="bg-gradient-to-r from-blue-600 to-indigo-600 text-white px-6 py-2 rounded-lg font-medium text-sm hover:from-blue-700 hover:to-indigo-700 transition-all transform hover:scale-105 shadow-lg hover:shadow-xl"
                            >
                              View Insights 🚀
                            </button>
                          </div>
                        </div>
                      </div>
                    )}
                    {message.status === 'failed' && (
                      <>
                        <ExclamationTriangleIcon className="w-4 h-4 text-red-500" />
                        <span className="text-sm text-red-600">Analysis failed - please try again</span>
                      </>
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
                  placeholder="Ask me anything about your data..."
                  className="w-full px-6 py-4 bg-transparent border-none outline-none text-gray-800 placeholder-gray-500 text-lg rounded-2xl resize-none overflow-y-auto"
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
      />
    </div>
  );
};

export default AIAssistant;