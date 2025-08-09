import React, { useState } from 'react';
import { Calendar, Search, Filter, MessageSquare, BarChart3, FileText, Clock } from 'lucide-react';

interface HistoryMessage {
  id: string;
  query: string;
  summary: string;
  timestamp: Date;
  type: 'analysis' | 'report' | 'query';
  insights: number;
}

const MessageHistory = () => {
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedFilter, setSelectedFilter] = useState('all');

  const historyMessages: HistoryMessage[] = [
    {
      id: '1',
      query: 'Show me our Q4 revenue breakdown by product category',
      summary: 'Generated detailed revenue analysis showing 23% growth in premium products, with mobile accessories leading at $1.2M',
      timestamp: new Date(2024, 11, 15, 14, 30),
      type: 'analysis',
      insights: 5
    },
    {
      id: '2',
      query: 'What\'s our customer retention rate this month?',
      summary: 'Customer retention analysis revealed 84.2% retention rate, 3% improvement from last month',
      timestamp: new Date(2024, 11, 15, 11, 15),
      type: 'report',
      insights: 3
    },
    {
      id: '3',
      query: 'Analyze our top performing sales channels',
      summary: 'Sales channel analysis: Online (45%), Retail (32%), B2B partnerships (23%). Online showing strongest growth',
      timestamp: new Date(2024, 11, 14, 16, 45),
      type: 'analysis',
      insights: 4
    },
    {
      id: '4',
      query: 'Generate monthly performance dashboard',
      summary: 'Comprehensive dashboard created covering revenue, customers, conversion rates, and key performance indicators',
      timestamp: new Date(2024, 11, 14, 9, 20),
      type: 'report',
      insights: 8
    },
    {
      id: '5',
      query: 'Customer acquisition costs by marketing channel',
      summary: 'CAC analysis: Social media ($45), Google Ads ($62), Email marketing ($23), Content marketing ($31)',
      timestamp: new Date(2024, 11, 13, 13, 10),
      type: 'query',
      insights: 2
    }
  ];

  const filteredMessages = historyMessages.filter(message => {
    const matchesSearch = message.query.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         message.summary.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesFilter = selectedFilter === 'all' || message.type === selectedFilter;
    return matchesSearch && matchesFilter;
  });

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
    <div className="flex-1 p-8 bg-gradient-to-br from-slate-50 to-blue-50">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 mb-2">Message History</h1>
        <p className="text-gray-600">Review your previous queries and insights</p>
      </div>

      {/* Search and Filter */}
      <div className="bg-white/80 backdrop-blur-sm rounded-xl p-6 shadow-lg border border-gray-200 mb-8">
        <div className="flex flex-col md:flex-row space-y-4 md:space-y-0 md:space-x-4">
          <div className="flex-1 relative">
            <Search className="absolute left-3 top-3 w-5 h-5 text-gray-400" />
            <input
              type="text"
              placeholder="Search queries and insights..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full pl-10 pr-4 py-3 border border-gray-300 rounded-lg focus:outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-200"
            />
          </div>
          <div className="flex items-center space-x-3">
            <Filter className="w-5 h-5 text-gray-400" />
            <select
              value={selectedFilter}
              onChange={(e) => setSelectedFilter(e.target.value)}
              className="px-4 py-3 border border-gray-300 rounded-lg focus:outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-200"
            >
              <option value="all">All Types</option>
              <option value="analysis">Analysis</option>
              <option value="report">Reports</option>
              <option value="query">Queries</option>
            </select>
          </div>
        </div>
      </div>

      {/* Message List */}
      <div className="space-y-4">
        {filteredMessages.map((message) => (
          <div key={message.id} className="bg-white/80 backdrop-blur-sm rounded-xl p-6 shadow-lg border border-gray-200 hover:shadow-xl transition-all duration-300">
            <div className="flex items-start justify-between mb-4">
              <div className="flex items-center space-x-3">
                <div className={`w-8 h-8 rounded-lg ${getTypeColor(message.type)} flex items-center justify-center`}>
                  {getTypeIcon(message.type)}
                </div>
                <div>
                  <span className={`px-2 py-1 rounded-full text-xs font-medium ${getTypeColor(message.type)}`}>
                    {message.type.charAt(0).toUpperCase() + message.type.slice(1)}
                  </span>
                </div>
              </div>
              <div className="flex items-center space-x-4 text-sm text-gray-500">
                <div className="flex items-center space-x-1">
                  <BarChart3 className="w-4 h-4" />
                  <span>{message.insights} insights</span>
                </div>
                <div className="flex items-center space-x-1">
                  <Clock className="w-4 h-4" />
                  <span>{message.timestamp.toLocaleDateString()}</span>
                </div>
              </div>
            </div>
            
            <h3 className="text-lg font-semibold text-gray-900 mb-2">{message.query}</h3>
            <p className="text-gray-600 mb-4">{message.summary}</p>
            
            <div className="flex items-center justify-between pt-4 border-t border-gray-200">
              <span className="text-sm text-gray-500">
                {message.timestamp.toLocaleString()}
              </span>
              <div className="flex space-x-2">
                <button className="px-4 py-2 text-sm text-blue-600 hover:bg-blue-50 rounded-lg transition-colors duration-200">
                  View Details
                </button>
                <button className="px-4 py-2 text-sm text-gray-600 hover:bg-gray-50 rounded-lg transition-colors duration-200">
                  Regenerate
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>

      {filteredMessages.length === 0 && (
        <div className="text-center py-12">
          <MessageSquare className="w-12 h-12 text-gray-400 mx-auto mb-4" />
          <h3 className="text-xl font-semibold text-gray-600 mb-2">No messages found</h3>
          <p className="text-gray-500">Try adjusting your search terms or filters</p>
        </div>
      )}
    </div>
  );
};

export default MessageHistory;