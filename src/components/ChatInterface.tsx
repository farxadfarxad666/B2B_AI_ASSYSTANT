import React, { useState, useRef, useEffect } from 'react';
import { Send, Bot, User, Loader2, BarChart3, Save, Plus, AlertCircle } from 'lucide-react';
import api from '../services/api';
import '../styles/ChatInterface.css';

interface VizSpec {
  type: string;
  title: string;
  description: string;
  datasource_id: string;
  sql: string;
  params: Record<string, any>;
  encoding?: any;
  formatting?: any;
  cache_ttl_seconds?: number;
}

interface PreviewData {
  columns: string[];
  rows: any[][];
}

interface Message {
  id: string;
  type: 'user' | 'bot';
  content: string;
  timestamp: Date;
  vizSpec?: VizSpec;
  previewData?: PreviewData;
  actions?: string[];
  explanation?: string;
}

const ChatInterface = () => {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: '1',
      type: 'bot',
      content: "Hello! I'm your AI Data Analyst. I can help you analyze your company data, generate reports, and answer questions about your business metrics. What would you like to explore today?",
      timestamp: new Date(),
    }
  ]);
  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [connectionId] = useState<string>('');
  const [showDashboardModal, setShowDashboardModal] = useState(false);
  const [selectedVizSpec, setSelectedVizSpec] = useState<VizSpec | null>(null);
  const [dashboards, setDashboards] = useState<Array<{ id: string; name: string; description?: string }>>([]);
  const [newDashboardName, setNewDashboardName] = useState('');
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSend = async () => {
    if (!inputValue.trim() || !connectionId) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      type: 'user',
      content: inputValue,
      timestamp: new Date(),
    };

    setMessages(prev => [...prev, userMessage]);
    const currentInput = inputValue;
    setInputValue('');
    setIsLoading(true);

    try {
      const response = await api.post('/chat/message', {
        message: currentInput,
        connection_id: connectionId
      });

      const botResponse: Message = {
        id: (Date.now() + 1).toString(),
        type: 'bot',
        content: response.data.explanation || 'Analysis complete!',
        timestamp: new Date(),
        vizSpec: response.data.viz_spec,
        previewData: response.data.preview_data,
        actions: response.data.actions || [],
      };

      setMessages(prev => [...prev, botResponse]);
    } catch (error) {
      console.error('Chat error:', error);
      const errorResponse: Message = {
        id: (Date.now() + 1).toString(),
        type: 'bot',
        content: 'Sorry, I encountered an error processing your request. Please try again.',
        timestamp: new Date(),
      };
      setMessages(prev => [...prev, errorResponse]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleSaveAsCard = async (vizSpec: VizSpec) => {
    try {
      await api.post('/chat/save-as-card', vizSpec);
      alert('Chart saved as card successfully!');
    } catch (error) {
      console.error('Save as card error:', error);
      alert('Failed to save as card. Please try again.');
    }
  };

  const handleAddToDashboard = async (vizSpec: VizSpec) => {
    setSelectedVizSpec(vizSpec);
    
    try {
      // Get user's personal collection
      const collectionResponse = await api.post('/collections/ensure-personal');
      const collectionId = collectionResponse.data.collection_id;
      
      // Get dashboards in personal collection
      const dashboardsResponse = await api.get(`/dashboards?collection_id=${collectionId}`);
      setDashboards(dashboardsResponse.data);
      
      setShowDashboardModal(true);
    } catch (error) {
      console.error('Error loading dashboards:', error);
      alert('Failed to load dashboards. Please try again.');
    }
  };

  const handleDashboardSelection = async (dashboardId?: number) => {
    if (!selectedVizSpec) return;

    try {
      if (dashboardId) {
        // Add to existing dashboard
        await api.post('/chat/add-to-dashboard', {
          ...selectedVizSpec,
          dashboard_id: dashboardId
        });
      } else if (newDashboardName.trim()) {
        // Create new dashboard
        await api.post('/chat/add-to-dashboard', {
          ...selectedVizSpec,
          dashboard_name: newDashboardName
        });
      } else {
        alert('Please select a dashboard or enter a name for a new dashboard.');
        return;
      }

      alert('Chart added to dashboard successfully!');
      setShowDashboardModal(false);
      setSelectedVizSpec(null);
      setNewDashboardName('');
    } catch (error) {
      console.error('Add to dashboard error:', error);
      alert('Failed to add to dashboard. Please try again.');
    }
  };

  const suggestedQueries = [
    "Show me our Q4 revenue breakdown by product category",
    "What's our customer retention rate this month?",
    "Analyze our top performing sales channels",
    "Generate a report on user engagement metrics"
  ];

  return (
    <div className="flex-1 flex flex-col bg-gradient-to-br from-blue-50 to-indigo-50">
      {/* Chat Header */}
      <div className="bg-white/80 backdrop-blur-sm border-b border-gray-200 p-6 shadow-sm">
        <div className="flex items-center space-x-3">
          <div className="w-10 h-10 bg-gradient-to-r from-blue-600 to-purple-600 rounded-full flex items-center justify-center">
            <Bot className="w-6 h-6 text-white" />
          </div>
          <div>
            <h1 className="text-xl font-semibold text-gray-900">AI Data Analyst</h1>
            <p className="text-sm text-gray-600">Connected to your company database</p>
          </div>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-6 space-y-6">
        {messages.map((message) => (
          <div key={message.id} className={`flex ${message.type === 'user' ? 'justify-end' : 'justify-start'}`}>
            <div className={`max-w-3xl flex space-x-3 ${message.type === 'user' ? 'flex-row-reverse space-x-reverse' : 'flex-row'}`}>
              <div className={`w-8 h-8 rounded-full flex items-center justify-center ${
                message.type === 'user' 
                  ? 'bg-gradient-to-r from-green-400 to-blue-500' 
                  : 'bg-gradient-to-r from-blue-600 to-purple-600'
              }`}>
                {message.type === 'user' ? (
                  <User className="w-4 h-4 text-white" />
                ) : (
                  <Bot className="w-4 h-4 text-white" />
                )}
              </div>
              <div className={`rounded-xl p-4 shadow-sm ${
                message.type === 'user' 
                  ? 'bg-gradient-to-r from-blue-600 to-blue-700 text-white' 
                  : 'bg-white/80 backdrop-blur-sm border border-gray-200 text-gray-800'
              }`}>
                <p className="leading-relaxed">{message.content}</p>
                
                {/* Show visualization preview */}
                {message.previewData && message.vizSpec && (
                  <div className="mt-4 p-3 bg-gray-50 rounded-lg">
                    <div className="flex items-center space-x-2 mb-2">
                      <BarChart3 className="w-4 h-4 text-blue-600" />
                      <span className="text-sm font-medium text-gray-700">{message.vizSpec.title}</span>
                    </div>
                    <div className="text-sm text-gray-600 mb-3">{message.vizSpec.description}</div>
                    
                    {/* Simple table preview */}
                    <div className="max-h-32 overflow-y-auto border rounded">
                      <table className="min-w-full text-xs">
                        <thead className="bg-gray-100">
                          <tr>
                            {message.previewData.columns.map((col, idx) => (
                              <th key={idx} className="px-2 py-1 text-left">{col}</th>
                            ))}
                          </tr>
                        </thead>
                        <tbody>
                          {message.previewData.rows.slice(0, 5).map((row, idx) => (
                            <tr key={idx} className="border-t">
                              {row.map((cell, cellIdx) => (
                                <td key={cellIdx} className="px-2 py-1">{String(cell)}</td>
                              ))}
                            </tr>
                          ))}
                        </tbody>
                      </table>
                      {message.previewData.rows.length > 5 && (
                        <div className="text-xs text-gray-500 p-2 bg-gray-50">
                          ... and {message.previewData.rows.length - 5} more rows
                        </div>
                      )}
                    </div>
                  </div>
                )}

                {/* Action buttons */}
                {message.actions && message.actions.length > 0 && message.vizSpec && (
                  <div className="mt-4 flex flex-wrap gap-2">
                    {message.actions.includes('save_as_card') && (
                      <button
                        onClick={() => handleSaveAsCard(message.vizSpec!)}
                        className="px-3 py-1 bg-blue-100 text-blue-700 rounded-lg hover:bg-blue-200 transition-colors text-sm flex items-center space-x-1"
                      >
                        <Save className="w-3 h-3" />
                        <span>Save as Card</span>
                      </button>
                    )}
                    {message.actions.includes('add_to_dashboard') && (
                      <button
                        onClick={() => handleAddToDashboard(message.vizSpec!)}
                        className="px-3 py-1 bg-green-100 text-green-700 rounded-lg hover:bg-green-200 transition-colors text-sm flex items-center space-x-1"
                      >
                        <Plus className="w-3 h-3" />
                        <span>Add to Dashboard</span>
                      </button>
                    )}
                  </div>
                )}

                <p className="text-xs mt-2 opacity-70">
                  {message.timestamp.toLocaleTimeString()}
                </p>
              </div>
            </div>
          </div>
        ))}

        {isLoading && (
          <div className="flex justify-start">
            <div className="flex space-x-3">
              <div className="w-8 h-8 bg-gradient-to-r from-blue-600 to-purple-600 rounded-full flex items-center justify-center">
                <Bot className="w-4 h-4 text-white" />
              </div>
              <div className="bg-white/80 backdrop-blur-sm border border-gray-200 rounded-xl p-4 shadow-sm">
                <div className="flex items-center space-x-2">
                  <Loader2 className="w-4 h-4 animate-spin text-blue-600" />
                  <span className="text-gray-600">Analyzing data...</span>
                </div>
              </div>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Suggested Queries */}
      {messages.length === 1 && (
        <div className="px-6 pb-4">
          <p className="text-sm text-gray-600 mb-3">Try asking:</p>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
            {suggestedQueries.map((query, index) => (
              <button
                key={index}
                onClick={() => setInputValue(query)}
                className="text-left p-3 rounded-lg bg-white/60 hover:bg-white/80 text-sm text-gray-700 transition-all duration-200 border border-gray-200 hover:border-blue-300"
              >
                {query}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Input */}
      <div className="p-6 bg-white/80 backdrop-blur-sm border-t border-gray-200">
        <div className="flex space-x-4">
          {!connectionId && (
            <div className="flex-1 p-4 bg-yellow-50 border border-yellow-300 rounded-xl">
              <div className="flex items-center space-x-2">
                <AlertCircle className="w-4 h-4 text-yellow-600" />
                <span className="text-sm text-yellow-700">Please select a connection first to start analyzing data.</span>
              </div>
            </div>
          )}
          {connectionId && (
            <>
              <textarea
                ref={textareaRef}
                value={inputValue}
                onChange={(e) => {
                  setInputValue(e.target.value);
                  // Auto-resize textarea
                  e.target.style.height = 'auto';
                  e.target.style.height = Math.min(e.target.scrollHeight, 200) + 'px';
                }}
                onKeyPress={handleKeyPress}
                placeholder="Ask me anything about your business data..."
                className="flex-1 p-4 border border-gray-300 rounded-xl focus:outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-200 bg-white/90 overflow-y-auto"
                rows={4}
                style={{ 
                  minHeight: '100px',
                  maxHeight: '250px',
                  lineHeight: '1.6',
                  wordWrap: 'break-word',
                  whiteSpace: 'pre-wrap',
                  overflowWrap: 'break-word',
                  resize: 'vertical'
                }}
              />
              <button
                onClick={handleSend}
                disabled={!inputValue.trim() || isLoading}
                className="px-6 py-4 bg-gradient-to-r from-blue-600 to-purple-600 text-white rounded-xl hover:from-blue-700 hover:to-purple-700 focus:outline-none focus:ring-2 focus:ring-blue-300 transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed flex items-center space-x-2"
              >
                <Send className="w-4 h-4" />
                <span className="hidden sm:inline">Send</span>
              </button>
            </>
          )}
        </div>
      </div>

      {/* Dashboard Modal */}
      {showDashboardModal && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="bg-white rounded-xl p-6 max-w-md w-full mx-4">
            <h3 className="text-lg font-semibold mb-4">Add to Dashboard</h3>
            
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Select existing dashboard:
                </label>
                <div className="space-y-2 max-h-32 overflow-y-auto">
                  {dashboards.map((dashboard) => (
                    <button
                      key={dashboard.id}
                      onClick={() => handleDashboardSelection(Number(dashboard.id))}
                      className="w-full text-left p-2 border rounded-lg hover:bg-gray-50"
                    >
                      {dashboard.name}
                    </button>
                  ))}
                </div>
              </div>
              
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Or create new dashboard:
                </label>
                <div className="flex space-x-2">
                  <input
                    type="text"
                    value={newDashboardName}
                    onChange={(e) => setNewDashboardName(e.target.value)}
                    placeholder="New dashboard name"
                    className="flex-1 p-2 border rounded-lg focus:outline-none focus:border-blue-500"
                  />
                  <button
                    onClick={() => handleDashboardSelection()}
                    disabled={!newDashboardName.trim()}
                    className="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-50"
                  >
                    Create
                  </button>
                </div>
              </div>
            </div>
            
            <div className="flex justify-end space-x-2 mt-6">
              <button
                onClick={() => {
                  setShowDashboardModal(false);
                  setSelectedVizSpec(null);
                  setNewDashboardName('');
                }}
                className="px-4 py-2 text-gray-600 hover:text-gray-800"
              >
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default ChatInterface;